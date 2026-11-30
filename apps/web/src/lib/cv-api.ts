import { z } from "zod";

import { callParsed, type ApiResult, type Fetch } from "@/lib/http";
import { CV_LIMITS, toProfilePayload, type CvFormValues } from "@/lib/cv-schema";

const skill = z.object({ id: z.string().nullable(), label: z.string() });
const profileSchema = z.object({
  skills: z.array(skill),
  languages: z.array(z.object({ lang: z.string(), level: z.string().nullable() })),
  certifications: z.array(z.string()),
  education: z.array(
    z.object({
      degree: z.string(),
      school: z.string().nullable(),
      start: z.string().nullable(),
      end: z.string().nullable(),
    }),
  ),
  experiences: z.array(
    z.object({
      title: z.string(),
      company: z.string().nullable(),
      start: z.string().nullable(),
      end: z.string().nullable(),
      summary: z.string(),
    }),
  ),
});

const parseResultSchema = z.object({
  profile_draft: profileSchema,
  evidence: z.record(z.string(), z.string()),
  warnings: z.array(z.string()),
});
const savedProfileSchema = z.object({
  version: z.number().int(),
  dictionary_version: z.string(),
  created_at: z.string(),
  profile: profileSchema,
});
export type ParseResult = z.infer<typeof parseResultSchema>;
export type SavedProfile = z.infer<typeof savedProfileSchema>;

// Contrôle rapide AVANT l'envoi (confort) ; le serveur vérifie tout de nouveau (taille, signature).
export function checkFile(file: { name: string; type: string; size: number }): string | null {
  const isPdf = file.type === "application/pdf" || file.name.toLowerCase().endsWith(".pdf");
  if (!isPdf) return "cv_not_pdf";
  if (file.size > CV_LIMITS.fileBytes) return "cv_too_large";
  return null;
}

// Le PDF part en CORPS BRUT (pas de FormData) : le backend ne l'écrit sur aucun disque (ADR 0013).
export const parseCv = (token: string, file: Blob, fetchImpl?: Fetch) =>
  callParsed(
    parseResultSchema,
    "/cv/parse",
    token,
    { method: "POST", headers: { "Content-Type": "application/pdf" }, body: file },
    fetchImpl,
  );

export const getCvProfile = (token: string, fetchImpl?: Fetch) =>
  callParsed(savedProfileSchema, "/cv/profile", token, {}, fetchImpl);

export const saveCvProfile = (
  token: string,
  values: CvFormValues,
  fetchImpl?: Fetch,
): Promise<ApiResult<SavedProfile>> =>
  callParsed(
    savedProfileSchema,
    "/cv/profile",
    token,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(toProfilePayload(values)),
    },
    fetchImpl,
  );

// Messages d'erreur en français, par code technique. Jamais de détail issu du CV.
const MESSAGES: Record<string, string> = {
  cv_not_pdf: "Ce fichier n'est pas un PDF. Exportez votre CV en PDF, puis réessayez.",
  cv_too_large: "Ce fichier dépasse 4 Mo. Allégez-le (images, polices) puis réessayez.",
  cv_too_many_pages: "Ce CV compte trop de pages (5 maximum). Gardez l'essentiel.",
  cv_no_text:
    "Nous ne trouvons aucun texte dans ce PDF : c'est probablement un scan ou une photo. Exportez votre CV depuis Word, Pages ou Google Docs (« Télécharger en PDF »), ou saisissez votre profil à la main.",
  cv_unreadable:
    "Ce PDF est illisible (fichier abîmé ou protégé par mot de passe). Réexportez-le, ou saisissez votre profil à la main.",
  cv_timeout: "L'analyse a pris trop de temps. Réessayez avec un PDF plus simple.",
  feature_disabled: "Cette fonction n'est pas disponible pour le moment.",
  rate_limited: "Trop d'aperçus à la suite. Réessayez dans une minute.",
  anonymization_too_long: "Le texte de ce CV est trop long pour être masqué.",
  anonymization_timeout: "Le masquage a pris trop de temps. Réessayez avec un PDF plus simple.",
  anonymization_failed: "Le masquage a échoué. Rien n'a été envoyé nulle part.",
  cv_busy: "Beaucoup d'analyses en cours. Réessayez dans quelques secondes.",
  onboarding_required:
    "Terminez d'abord votre inscription (âge, notice de confidentialité, questionnaire).",
  adult_confirmation_required: "Confirmez d'abord que vous avez 18 ans ou plus.",
  network_error: "Impossible de joindre le service. Vérifiez votre connexion et réessayez.",
  validation_error: "Certaines informations sont invalides. Vérifiez les champs.",
  unknown_skill_id: "Une compétence n'est pas reconnue. Retirez-la puis ajoutez-la à la main.",
  cv_profile_conflict: "Deux enregistrements se sont croisés. Réessayez.",
};
export const cvErrorMessage = (code: string): string =>
  MESSAGES[code] ?? "Une erreur est survenue. Réessayez dans un instant.";

// --- Aperçu de l'anonymisation (partie 4). Fonction désactivée par défaut côté serveur et front.
const anonymizedSchema = z.object({
  text: z.string(),
  counts: z.record(z.string(), z.number().int()),
});
export type AnonymizedPreview = z.infer<typeof anonymizedSchema>;

// Même envoi qu'à l'analyse : PDF en corps brut. La réponse n'est JAMAIS stockée par le front
// (ni localStorage, ni URL) : elle ne vit que dans l'état du composant.
export const previewAnonymization = (token: string, file: Blob, fetchImpl?: Fetch) =>
  callParsed(
    anonymizedSchema,
    "/cv/anonymize-preview",
    token,
    {
      method: "POST",
      headers: { "Content-Type": "application/pdf" },
      body: file,
      cache: "no-store",
    },
    fetchImpl,
  );
