from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.errors import ApiError
from app.core.security import CurrentUser, get_current_user
from app.interfaces.identity import IdentityProvider
from app.services import consents as consents_service
from app.services import preferences as preferences_service
from app.services import user_data


def require_adult(
    user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)
) -> CurrentUser:
    """Bloque les fonctions du service tant que « 18 ans ou plus » n'est pas confirmé (R13).

    À utiliser sur toutes les routes métier des parties suivantes. Les droits (export,
    suppression) n'en dépendent pas : on ne retient jamais quelqu'un de supprimer ses données.
    """
    if not user_data.is_adult_confirmed(db, user.user_id):
        raise ApiError(403, "adult_confirmation_required", "Age confirmation required")
    return user


def require_onboarded(
    user: CurrentUser = Depends(require_adult), db: Session = Depends(get_db)
) -> CurrentUser:
    """Onboarding terminé = 18 ans confirmé (require_adult) + notice de confidentialité acceptée
    + questionnaire enregistré. Le consentement IA n'en fait PAS partie : il est facultatif et
    décoché par défaut (R12)."""
    notice = consents_service.latest_consent(db, user.user_id, "privacy_notice")
    if notice is None or not notice.granted:
        raise ApiError(403, "onboarding_required", "Acknowledge the privacy notice first")
    if preferences_service.get_preferences(db, user.user_id) is None:
        raise ApiError(403, "onboarding_required", "Complete the questionnaire first")
    return user


def get_identity_provider(request: Request) -> IdentityProvider:
    provider: IdentityProvider | None = getattr(request.app.state, "identity_provider", None)
    if provider is None:
        raise ApiError(503, "identity_unavailable", "Identity provider is not configured")
    return provider
