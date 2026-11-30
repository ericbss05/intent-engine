import { z } from "zod";

// Mêmes bornes que le backend (apps/api/app/domain/cv.py) : le serveur reste l'autorité,
// ces règles servent à dire quoi corriger AVANT l'envoi.
export const CV_LIMITS = {
  skills: 100,
  languages: 15,
  certifications: 30,
  education: 15,
  experiences: 20,
  text: 120,
  summary: 300,
  fileBytes: 4 * 1024 * 1024,
} as const;

export const LANGUAGE_OPTIONS = [
  ["fr", "Français"],
  ["en", "Anglais"],
  ["es", "Espagnol"],
  ["de", "Allemand"],
  ["it", "Italien"],
  ["pt", "Portugais"],
  ["zh", "Chinois"],
  ["ar", "Arabe"],
  ["ru", "Russe"],
  ["ja", "Japonais"],
  ["nl", "Néerlandais"],
] as const;
export const LEVEL_OPTIONS = ["A1", "A2", "B1", "B2", "C1", "C2", "natif"] as const;

const FORBIDDEN_CHARS = /[<>\u0000-\u0008\u000b-\u001f]/;
const text = (label: string) =>
  z
    .string()
    .trim()
    .min(1, `${label} : à compléter.`)
    .max(CV_LIMITS.text, `${label} : ${CV_LIMITS.text} caractères maximum.`)
    .refine((v) => !FORBIDDEN_CHARS.test(v), `${label} : caractères non autorisés (< >).`);
const optionalText = (label: string) =>
  z
    .string()
    .trim()
    .max(CV_LIMITS.text, `${label} : ${CV_LIMITS.text} caractères maximum.`)
    .refine((v) => !FORBIDDEN_CHARS.test(v), `${label} : caractères non autorisés (< >).`);

// Expérience : mois obligatoire (AAAA-MM). Formation : l'année seule est acceptée.
const monthDate = z
  .string()
  .regex(/^(\d{4}-(0[1-9]|1[0-2]))?$/, "Date : écrire AAAA-MM (2024-06).");
const yearOrMonthDate = z
  .string()
  .regex(/^(\d{4}(-(0[1-9]|1[0-2]))?)?$/, "Date : écrire AAAA ou AAAA-MM.");

// Valeurs du formulaire : les dates vides sont "" (converties en null à l'envoi).
export const cvFormSchema = z.object({
  skills: z
    .array(z.object({ id: z.string().nullable(), label: text("Compétence") }))
    .max(CV_LIMITS.skills, `${CV_LIMITS.skills} compétences maximum.`),
  languages: z
    .array(
      z.object({
        lang: z.string().regex(/^[a-z]{2}$/, "Langue : à choisir."),
        level: z.union([z.literal(""), z.enum(LEVEL_OPTIONS)]),
      }),
    )
    .max(CV_LIMITS.languages),
  certifications: z.array(text("Certification")).max(CV_LIMITS.certifications),
  education: z
    .array(
      z.object({
        degree: text("Diplôme"),
        school: optionalText("École"),
        start: yearOrMonthDate,
        end: yearOrMonthDate,
      }),
    )
    .max(CV_LIMITS.education),
  experiences: z
    .array(
      z.object({
        title: text("Intitulé"),
        company: optionalText("Entreprise"),
        start: monthDate,
        end: monthDate,
        summary: z
          .string()
          .trim()
          .max(CV_LIMITS.summary, `Résumé : ${CV_LIMITS.summary} caractères maximum.`)
          .refine((v) => !FORBIDDEN_CHARS.test(v), "Résumé : caractères non autorisés (< >)."),
      }),
    )
    .max(CV_LIMITS.experiences),
});
export type CvFormValues = z.infer<typeof cvFormSchema>;

export const EMPTY_CV: CvFormValues = {
  skills: [],
  languages: [],
  certifications: [],
  education: [],
  experiences: [],
};

const nullable = (v: string) => (v.trim() === "" ? null : v.trim());

// Formulaire -> corps de POST /cv/profile. Rien d'autre que ces champs n'est envoyé.
export function toProfilePayload(values: CvFormValues) {
  return {
    skills: values.skills.map((s) => ({ id: s.id, label: s.label.trim() })),
    languages: values.languages.map((l) => ({ lang: l.lang, level: nullable(l.level) })),
    certifications: values.certifications.map((c) => c.trim()),
    education: values.education.map((e) => ({
      degree: e.degree.trim(),
      school: nullable(e.school),
      start: nullable(e.start),
      end: nullable(e.end),
    })),
    experiences: values.experiences.map((e) => ({
      title: e.title.trim(),
      company: nullable(e.company),
      start: nullable(e.start),
      end: nullable(e.end),
      summary: e.summary.trim(),
    })),
  };
}

// Réponse de l'API (valeurs nulles) -> valeurs du formulaire.
export function fromProfile(profile: ReturnType<typeof toProfilePayload>): CvFormValues {
  return {
    skills: profile.skills.map((s) => ({ id: s.id, label: s.label })),
    languages: profile.languages.map((l) => ({ lang: l.lang, level: (l.level ?? "") as never })),
    certifications: profile.certifications,
    education: profile.education.map((e) => ({
      degree: e.degree,
      school: e.school ?? "",
      start: e.start ?? "",
      end: e.end ?? "",
    })),
    experiences: profile.experiences.map((e) => ({
      title: e.title,
      company: e.company ?? "",
      start: e.start ?? "",
      end: e.end ?? "",
      summary: e.summary,
    })),
  };
}

// Messages (français) pour les avertissements du parseur.
export function warningMessage(code: string): string | null {
  if (code === "no_section_titles")
    return "Nous n'avons reconnu aucun titre de rubrique (Compétences, Formation…). Vérifiez chaque liste avec attention.";
  if (code.startsWith("sections_removed:"))
    return "Nous avons ignoré les rubriques loisirs, vie associative et informations personnelles : elles ne sont pas utiles à la recherche.";
  return null;
}

// Le terme trouvé dans le CV, s'il diffère du libellé (ex. « SQL, trouvé via PostgreSQL »).
export function foundVia(label: string, evidence: Record<string, string>): string | null {
  const term = evidence[label];
  return term && term.trim().toLowerCase() !== label.trim().toLowerCase() ? term : null;
}

// Premier message d'erreur de chaque champ, lisible par l'étudiant.
export function validationMessages(values: unknown): string[] {
  const result = cvFormSchema.safeParse(values);
  if (result.success) return [];
  return [...new Set(result.error.issues.map((i) => i.message))];
}
