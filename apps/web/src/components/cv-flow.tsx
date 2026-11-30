"use client";

import { useAuth } from "@clerk/nextjs";
import Link from "next/link";
import { useEffect, useRef, useState, type ReactNode } from "react";

import { ErrorState } from "@/components/error-state";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/empty-state";
import { Input } from "@/components/ui/input";
import { FieldError, Hint, Label } from "@/components/ui/label";
import { Loading } from "@/components/ui/loading";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import {
  checkFile,
  cvErrorMessage,
  getCvProfile,
  parseCv,
  saveCvProfile,
  type SavedProfile,
} from "@/lib/cv-api";
import {
  CV_LIMITS,
  EMPTY_CV,
  LANGUAGE_OPTIONS,
  LEVEL_OPTIONS,
  foundVia,
  fromProfile,
  validationMessages,
  warningMessage,
  type CvFormValues,
} from "@/lib/cv-schema";

type Stage = "loading" | "home" | "uploading" | "edit" | "saving" | "error";

function Section({ title, hint, children }: { title: string; hint?: string; children: ReactNode }) {
  return (
    <section className="flex flex-col gap-4">
      <h2>{title}</h2>
      {hint ? <Hint>{hint}</Hint> : null}
      {children}
    </section>
  );
}

// Remplace l'élément `index` d'une liste (sans modifier l'original).
const replaceAt = <T,>(list: T[], index: number, value: T): T[] =>
  list.map((item, i) => (i === index ? value : item));
const removeAt = <T,>(list: T[], index: number): T[] => list.filter((_, i) => i !== index);

export function CvFlow() {
  const { getToken } = useAuth();
  const [stage, setStage] = useState<Stage>("loading");
  const [saved, setSaved] = useState<SavedProfile | null>(null);
  const [values, setValues] = useState<CvFormValues>(EMPTY_CV);
  const [evidence, setEvidence] = useState<Record<string, string>>({});
  const [warnings, setWarnings] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [problems, setProblems] = useState<string[]>([]);
  const [newSkill, setNewSkill] = useState("");
  const fileInput = useRef<HTMLInputElement>(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const token = await getToken();
      const result = token ? await getCvProfile(token) : null;
      if (cancelled) return;
      if (result?.ok) setSaved(result.data);
      else if (!result || result.status !== 404) {
        setError(cvErrorMessage(result ? result.code : "network_error"));
        return setStage("error");
      }
      setStage("home");
    })();
    return () => {
      cancelled = true;
    };
  }, [getToken]);

  const startEdit = (v: CvFormValues, ev: Record<string, string>, w: string[]) => {
    setValues(v);
    setEvidence(ev);
    setWarnings(w);
    setProblems([]);
    setError(null);
    setStage("edit");
  };

  async function onFile(file: File | undefined) {
    if (!file) return;
    const refused = checkFile(file);
    if (refused) return setError(cvErrorMessage(refused));
    setError(null);
    setStage("uploading");
    const token = await getToken();
    const result = token ? await parseCv(token, file) : null;
    if (fileInput.current) fileInput.current.value = ""; // le fichier n'est pas conservé
    if (!result || !result.ok) {
      setError(cvErrorMessage(result ? result.code : "network_error"));
      return setStage("home");
    }
    const messages = result.data.warnings.map(warningMessage).filter((m): m is string => !!m);
    startEdit(fromProfile(result.data.profile_draft), result.data.evidence, messages);
  }

  async function onSave() {
    const found = validationMessages(values);
    setProblems(found);
    if (found.length) return;
    setStage("saving");
    const token = await getToken();
    const result = token ? await saveCvProfile(token, values) : null;
    if (!result || !result.ok) {
      setError(cvErrorMessage(result ? result.code : "network_error"));
      return setStage("edit");
    }
    setSaved(result.data);
    setError(null);
    setStage("home");
  }

  function addSkill() {
    const label = newSkill.trim();
    if (!label || values.skills.some((s) => s.label.toLowerCase() === label.toLowerCase())) return;
    setValues({ ...values, skills: [...values.skills, { id: null, label }] });
    setNewSkill("");
  }

  if (stage === "loading") return <Loading />;
  if (stage === "error")
    return <ErrorState>{error ?? "Impossible de charger votre profil."}</ErrorState>;

  if (stage === "home" || stage === "uploading") {
    const busy = stage === "uploading";
    return (
      <div className="flex flex-col gap-6">
        <p className="text-ink-soft">
          Votre CV est lu dans la mémoire du serveur puis effacé : il n&apos;est ni stocké ni
          conservé. Seul le profil que vous validez est enregistré.
        </p>
        {error ? (
          <Alert variant="danger" role="alert">
            {error}
            {error.includes("inscription") ? (
              <>
                {" "}
                <Link href="/onboarding" className="link">
                  Reprendre l&apos;inscription
                </Link>
              </>
            ) : null}
          </Alert>
        ) : null}
        {saved ? (
          <Alert variant="success" role="status">
            Profil enregistré (version {saved.version}) : {saved.profile.skills.length}{" "}
            compétence(s), {saved.profile.languages.length} langue(s),{" "}
            {saved.profile.experiences.length} expérience(s).
          </Alert>
        ) : null}
        <div className="field">
          <Label htmlFor="cv-file">{saved ? "Mettre à jour avec un nouveau CV" : "Votre CV"}</Label>
          <Input
            id="cv-file"
            ref={fileInput}
            type="file"
            accept="application/pdf,.pdf"
            disabled={busy}
            className="h-auto py-3 file:mr-4 file:rounded-full file:border-0 file:bg-mist file:px-4 file:py-2 file:text-sm file:font-medium file:text-ink"
            onChange={(e) => void onFile(e.target.files?.[0])}
          />
          <Hint>PDF avec du texte (pas un scan), 4 Mo et 5 pages maximum.</Hint>
          {busy ? <Loading className="text-ink">Analyse du CV en cours…</Loading> : null}
        </div>
        <div className="flex flex-wrap gap-3">
          {saved ? (
            <Button
              variant="secondary"
              onClick={() => startEdit(fromProfile(saved.profile), {}, [])}
              disabled={busy}
            >
              Modifier mon profil
            </Button>
          ) : null}
          <Button variant="ghost" onClick={() => startEdit(EMPTY_CV, {}, [])} disabled={busy}>
            Saisir mon profil à la main
          </Button>
        </div>
      </div>
    );
  }

  // --- Écran de validation : tout est modifiable, rien n'est enregistré avant « Enregistrer ».
  const saving = stage === "saving";
  return (
    <form
      className="flex flex-col gap-12"
      onSubmit={(e) => {
        e.preventDefault();
        void onSave();
      }}
    >
      <p className="text-ink-soft">
        Voici ce que nous avons compris de votre CV. Corrigez, ajoutez ou retirez : c&apos;est vous
        qui décidez de ce qui est enregistré.
      </p>
      {warnings.map((w) => (
        <Alert key={w} variant="warning" role="status">
          {w}
        </Alert>
      ))}
      {error ? (
        <Alert variant="danger" role="alert">
          {error}
        </Alert>
      ) : null}

      <Section title="Compétences" hint={`${CV_LIMITS.skills} maximum.`}>
        <ul className="rows">
          {values.skills.map((s, i) => {
            const via = foundVia(s.label, evidence);
            return (
              <li key={`${s.label}-${i}`} className="row grid-cols-[minmax(0,1fr)_auto] py-3">
                <span>
                  {s.label}
                  {via ? (
                    <span className="text-sm text-ink-soft"> — trouvé via « {via} »</span>
                  ) : null}
                </span>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  aria-label={`Retirer ${s.label}`}
                  onClick={() => setValues({ ...values, skills: removeAt(values.skills, i) })}
                >
                  Retirer
                </Button>
              </li>
            );
          })}
        </ul>
        {values.skills.length === 0 ? <EmptyState>Aucune compétence détectée.</EmptyState> : null}
        <div className="flex gap-3">
          <Input
            aria-label="Nouvelle compétence"
            placeholder="Ajouter une compétence"
            value={newSkill}
            maxLength={CV_LIMITS.text}
            onChange={(e) => setNewSkill(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") {
                e.preventDefault();
                addSkill();
              }
            }}
          />
          <Button type="button" variant="secondary" onClick={addSkill}>
            Ajouter
          </Button>
        </div>
      </Section>

      <Section title="Langues" hint="Le niveau est une proposition : corrigez-le si besoin.">
        {values.languages.map((l, i) => (
          <div key={i} className="flex flex-wrap items-center gap-3">
            <Select
              aria-label="Langue"
              className="w-40"
              value={l.lang}
              onChange={(e) =>
                setValues({
                  ...values,
                  languages: replaceAt(values.languages, i, { ...l, lang: e.target.value }),
                })
              }
            >
              {LANGUAGE_OPTIONS.map(([code, name]) => (
                <option key={code} value={code}>
                  {name}
                </option>
              ))}
            </Select>
            <Select
              aria-label="Niveau"
              className="w-40"
              value={l.level}
              onChange={(e) =>
                setValues({
                  ...values,
                  languages: replaceAt(values.languages, i, {
                    ...l,
                    level: e.target.value as (typeof LEVEL_OPTIONS)[number],
                  }),
                })
              }
            >
              <option value="">Niveau inconnu</option>
              {LEVEL_OPTIONS.map((lvl) => (
                <option key={lvl} value={lvl}>
                  {lvl === "natif" ? "Natif" : lvl}
                </option>
              ))}
            </Select>
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={() => setValues({ ...values, languages: removeAt(values.languages, i) })}
            >
              Retirer
            </Button>
          </div>
        ))}
        <div>
          <Button
            type="button"
            variant="secondary"
            onClick={() =>
              setValues({ ...values, languages: [...values.languages, { lang: "en", level: "" }] })
            }
          >
            Ajouter une langue
          </Button>
        </div>
      </Section>

      <Section title="Certifications">
        {values.certifications.map((c, i) => (
          <div key={i} className="flex gap-3">
            <Input
              aria-label={`Certification ${i + 1}`}
              value={c}
              maxLength={CV_LIMITS.text}
              onChange={(e) =>
                setValues({
                  ...values,
                  certifications: replaceAt(values.certifications, i, e.target.value),
                })
              }
            />
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={() =>
                setValues({ ...values, certifications: removeAt(values.certifications, i) })
              }
            >
              Retirer
            </Button>
          </div>
        ))}
        <div>
          <Button
            type="button"
            variant="secondary"
            onClick={() => setValues({ ...values, certifications: [...values.certifications, ""] })}
          >
            Ajouter une certification
          </Button>
        </div>
      </Section>

      <Section title="Formation" hint="Dates : AAAA ou AAAA-MM.">
        {values.education.map((e, i) => (
          <div key={i} className="card flex flex-col gap-3 p-5 sm:p-6">
            <Input
              aria-label={`Diplôme ${i + 1}`}
              placeholder="Diplôme"
              value={e.degree}
              maxLength={CV_LIMITS.text}
              onChange={(ev) =>
                setValues({
                  ...values,
                  education: replaceAt(values.education, i, { ...e, degree: ev.target.value }),
                })
              }
            />
            <Input
              aria-label={`École ${i + 1}`}
              placeholder="École"
              value={e.school}
              maxLength={CV_LIMITS.text}
              onChange={(ev) =>
                setValues({
                  ...values,
                  education: replaceAt(values.education, i, { ...e, school: ev.target.value }),
                })
              }
            />
            <div className="flex gap-3">
              <Input
                aria-label={`Début de la formation ${i + 1}`}
                placeholder="Début (2023)"
                value={e.start}
                onChange={(ev) =>
                  setValues({
                    ...values,
                    education: replaceAt(values.education, i, { ...e, start: ev.target.value }),
                  })
                }
              />
              <Input
                aria-label={`Fin de la formation ${i + 1}`}
                placeholder="Fin (2025)"
                value={e.end}
                onChange={(ev) =>
                  setValues({
                    ...values,
                    education: replaceAt(values.education, i, { ...e, end: ev.target.value }),
                  })
                }
              />
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={() => setValues({ ...values, education: removeAt(values.education, i) })}
              >
                Retirer
              </Button>
            </div>
          </div>
        ))}
        <div>
          <Button
            type="button"
            variant="secondary"
            onClick={() =>
              setValues({
                ...values,
                education: [...values.education, { degree: "", school: "", start: "", end: "" }],
              })
            }
          >
            Ajouter une formation
          </Button>
        </div>
      </Section>

      <Section
        title="Expériences"
        hint="Dates : AAAA-MM. Laissez la fin vide si l'expérience est en cours."
      >
        <Alert variant="info" role="note">
          N&apos;incluez pas de noms de personnes (collègues, tuteurs, clients) dans les résumés.
        </Alert>
        {values.experiences.map((x, i) => (
          <div key={i} className="card flex flex-col gap-3 p-5 sm:p-6">
            <Input
              aria-label={`Intitulé ${i + 1}`}
              placeholder="Intitulé du poste"
              value={x.title}
              maxLength={CV_LIMITS.text}
              onChange={(ev) =>
                setValues({
                  ...values,
                  experiences: replaceAt(values.experiences, i, { ...x, title: ev.target.value }),
                })
              }
            />
            <Input
              aria-label={`Entreprise ${i + 1}`}
              placeholder="Entreprise"
              value={x.company}
              maxLength={CV_LIMITS.text}
              onChange={(ev) =>
                setValues({
                  ...values,
                  experiences: replaceAt(values.experiences, i, { ...x, company: ev.target.value }),
                })
              }
            />
            <div className="flex gap-3">
              <Input
                aria-label={`Début de l'expérience ${i + 1}`}
                placeholder="Début (2024-06)"
                value={x.start}
                onChange={(ev) =>
                  setValues({
                    ...values,
                    experiences: replaceAt(values.experiences, i, { ...x, start: ev.target.value }),
                  })
                }
              />
              <Input
                aria-label={`Fin de l'expérience ${i + 1}`}
                placeholder="Fin (2024-08)"
                value={x.end}
                onChange={(ev) =>
                  setValues({
                    ...values,
                    experiences: replaceAt(values.experiences, i, { ...x, end: ev.target.value }),
                  })
                }
              />
            </div>
            <Textarea
              aria-label={`Résumé de l'expérience ${i + 1}`}
              rows={3}
              value={x.summary}
              onChange={(ev) =>
                setValues({
                  ...values,
                  experiences: replaceAt(values.experiences, i, {
                    ...x,
                    summary: ev.target.value,
                  }),
                })
              }
            />
            <div className="flex items-center justify-between">
              <Hint>
                {x.summary.length}/{CV_LIMITS.summary} caractères
              </Hint>
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={() =>
                  setValues({ ...values, experiences: removeAt(values.experiences, i) })
                }
              >
                Retirer cette expérience
              </Button>
            </div>
            <FieldError
              message={
                x.summary.length > CV_LIMITS.summary
                  ? `Résumé trop long (${CV_LIMITS.summary} caractères maximum).`
                  : undefined
              }
            />
          </div>
        ))}
        <div>
          <Button
            type="button"
            variant="secondary"
            onClick={() =>
              setValues({
                ...values,
                experiences: [
                  ...values.experiences,
                  { title: "", company: "", start: "", end: "", summary: "" },
                ],
              })
            }
          >
            Ajouter une expérience
          </Button>
        </div>
      </Section>

      {problems.length ? (
        <Alert variant="danger" role="alert">
          <p>À corriger avant d&apos;enregistrer :</p>
          <ul className="list-disc pl-5">
            {problems.map((p) => (
              <li key={p}>{p}</li>
            ))}
          </ul>
        </Alert>
      ) : null}

      <div className="flex flex-wrap gap-3 pt-4">
        <Button type="submit" disabled={saving}>
          {saving ? "Enregistrement…" : "Enregistrer mon profil"}
        </Button>
        <Button type="button" variant="ghost" disabled={saving} onClick={() => setStage("home")}>
          Annuler
        </Button>
      </div>
    </form>
  );
}
