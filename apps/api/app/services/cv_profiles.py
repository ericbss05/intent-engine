"""Profils CV validés (toujours filtrés par `user_id`, R3). Aucun PDF, aucun texte brut (R1)."""

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.adapters.cv.skills import SkillMatcher
from app.core.errors import ApiError
from app.domain.cv import CvProfile, SkillItem
from app.domain.models import CvProfileRecord
from app.services.user_data import ensure_profile

MAX_VERSIONS = 3
MAX_ATTEMPTS = 3


def get_latest(db: Session, user_id: str) -> CvProfileRecord | None:
    return db.scalars(
        select(CvProfileRecord)
        .where(CvProfileRecord.user_id == user_id)
        .order_by(CvProfileRecord.version.desc())
        .limit(1)
    ).first()


def normalize_skills(profile: CvProfile, matcher: SkillMatcher) -> list[SkillItem]:
    """Le serveur, pas le client, décide du lien avec le dictionnaire :
    - un `id` doit exister, et son libellé est celui du dictionnaire (pas un texte libre déguisé) ;
    - un ajout libre dont le libellé EST un terme du dictionnaire reçoit son `id`
      (sinon le scoring de la partie 7 ne le retrouverait pas) ;
    - doublons supprimés."""
    result: dict[str, SkillItem] = {}
    for item in profile.skills:
        if item.id is not None:
            skill_id: str | None = item.id
            label = matcher.label_of(item.id)
            if label is None:
                raise ApiError(422, "unknown_skill_id", "Unknown skill id")
        else:
            skill_id = matcher.lookup(item.label)
            label = (matcher.label_of(skill_id) if skill_id else None) or item.label
        key = skill_id or "free:" + label.casefold()
        result.setdefault(key, SkillItem(id=skill_id, label=label))
    return list(result.values())


def save_profile(
    db: Session, user_id: str, profile: CvProfile, matcher: SkillMatcher
) -> CvProfileRecord:
    """Enregistre une nouvelle version (max + 1) et purge au-delà de 3, dans UNE transaction.

    Deux enregistrements simultanés calculent la même « max + 1 » : la contrainte
    UNIQUE (user_id, version) en laisse passer un seul ; l'autre est REJOUÉ (le max a changé).
    Après quelques essais on renvoie 409, jamais une erreur 500.
    """
    ensure_profile(db, user_id)
    skills = [s.model_dump() for s in normalize_skills(profile, matcher)]
    data = profile.model_dump()
    for _ in range(MAX_ATTEMPTS):
        version = _next_version(db, user_id)
        row = CvProfileRecord(
            user_id=user_id,
            version=version,
            dictionary_version=matcher.version[:32],
            skills=skills,
            languages=data["languages"],
            certifications=data["certifications"],
            education=data["education"],
            experiences=data["experiences"],
        )
        try:
            with db.begin_nested():  # point de sauvegarde : l'échec n'abîme pas la transaction
                db.add(row)
                db.flush()
        except IntegrityError:
            continue
        db.execute(
            delete(CvProfileRecord).where(
                CvProfileRecord.user_id == user_id,
                CvProfileRecord.version <= version - MAX_VERSIONS,
            )
        )
        db.flush()
        return row
    raise ApiError(409, "cv_profile_conflict", "Concurrent save, please retry")


def _next_version(db: Session, user_id: str) -> int:
    current = db.scalar(
        select(func.max(CvProfileRecord.version)).where(CvProfileRecord.user_id == user_id)
    )
    return (current or 0) + 1
