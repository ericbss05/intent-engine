"use client";

import { useAuth } from "@clerk/nextjs";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";

import { DeleteAccountButton } from "@/components/delete-account-button";
import { ErrorState } from "@/components/error-state";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Icon } from "@/components/ui/icon";
import { Illustration } from "@/components/ui/illustration";
import { Stepper } from "@/components/ui/stepper";
import { confirmAdult } from "@/lib/account-api";
import { getConsentTexts, setConsent, type ConsentTexts } from "@/lib/preferences-api";

type Step = "info" | "adult" | "ai";

// Ordre et libellés de l'indicateur d'étapes (galets).
const STEPS: { id: Step; label: string }[] = [
  { id: "info", label: "Information" },
  { id: "adult", label: "Âge" },
  { id: "ai", label: "Analyse IA" },
];

// Texte courant : justifié, avec césure automatique (hyphens-auto, nécessite lang="fr" sur <html>)
// pour éviter les grands espaces entre les mots. Les titres restent centrés, non justifiés.
const BODY_TEXT = "w-full text-justify hyphens-auto";

// Zone de texte défilante. Appelle onReachedEnd une seule fois, dès que le bas du texte a été
// atteint (ou tout de suite si le texte tient sans défiler). Tolérance de 8 px pour les arrondis
// et le zoom du navigateur. Focusable au clavier pour que tout le monde puisse faire défiler.
function ScrollToRead({
  children,
  label,
  onReachedEnd,
}: {
  children: ReactNode;
  label: string;
  onReachedEnd: () => void;
}) {
  const boxRef = useRef<HTMLDivElement>(null);
  const reported = useRef(false);

  useEffect(() => {
    const box = boxRef.current;
    if (!box) return;
    const check = () => {
      if (reported.current) return;
      if (box.scrollTop + box.clientHeight >= box.scrollHeight - 8) {
        reported.current = true;
        onReachedEnd();
      }
    };
    check();
    box.addEventListener("scroll", check, { passive: true });
    // Le contenu peut changer de hauteur (chargement de la police, redimensionnement).
    // ResizeObserver absent de certains environnements (jsdom des tests) : on s'en passe alors.
    const observer = typeof ResizeObserver !== "undefined" ? new ResizeObserver(check) : undefined;
    observer?.observe(box);
    if (box.firstElementChild) observer?.observe(box.firstElementChild);
    return () => {
      box.removeEventListener("scroll", check);
      observer?.disconnect();
    };
  }, [onReachedEnd]);

  return (
    <div
      ref={boxRef}
      role="region"
      aria-label={label}
      tabIndex={0}
      className="max-h-64 w-full overflow-y-auto overscroll-contain pr-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ink focus-visible:ring-offset-2"
    >
      <div>{children}</div>
    </div>
  );
}

// Parcours : 1) information RGPD → 2) 18 ans minimum → 3) choix IA (décoché par défaut).
// Rien n'est envoyé au serveur avant la dernière étape ; si la case 18+ n'est pas cochée,
// rien n'est jamais enregistré (on ne consigne pas qu'une personne est mineure).
export function OnboardingFlow() {
  const { getToken } = useAuth();
  const router = useRouter();
  const [texts, setTexts] = useState<ConsentTexts | null>(null);
  const [loadError, setLoadError] = useState(false);
  const [step, setStep] = useState<Step>("info");
  const [adult, setAdult] = useState(false);
  const [aiChoice, setAiChoice] = useState(false); // décoché par défaut (R12)
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hasReadAll, setHasReadAll] = useState(false); // texte d'information lu jusqu'en bas
  const markRead = useCallback(() => setHasReadAll(true), []);

  useEffect(() => {
    let cancelled = false;
    getConsentTexts().then((result) => {
      if (cancelled) return;
      if (result.ok) setTexts(result.data);
      else setLoadError(true);
    });
    return () => {
      cancelled = true;
    };
  }, []);

  async function onFinish() {
    if (!texts || !adult) return;
    setBusy(true);
    setError(null);
    const token = await getToken();
    if (!token) {
      setError("Session expirée. Reconnectez-vous puis réessayez.");
      setBusy(false);
      return;
    }
    // Chaque appel est idempotent : en cas d'échec au milieu, on peut simplement réessayer.
    const adultResult = await confirmAdult(token);
    const noticeResult = adultResult.ok
      ? await setConsent(token, "privacy_notice", true, texts.privacy_notice.version)
      : null;
    const aiResult =
      noticeResult?.ok && aiChoice
        ? await setConsent(token, "ai_assist", true, texts.ai_assist.version)
        : noticeResult;
    if (aiResult?.ok) {
      router.push("/preferences");
      return;
    }
    setError("Impossible d'enregistrer vos choix. Réessayez.");
    setBusy(false);
  }

  if (loadError) {
    return (
      <div className="text-center">
        <ErrorState>Impossible de charger les informations. Réessayez dans un instant.</ErrorState>
      </div>
    );
  }
  if (!texts)
    return (
      <p role="status" className="text-center text-ink-soft">
        Chargement…
      </p>
    );

  return (
    <div className="flex flex-col items-center gap-8 text-center">
      <div className="flex w-full justify-center">
        <Stepper
          label="Étapes"
          steps={STEPS.map((s) => s.label)}
          current={STEPS.findIndex((s) => s.id === step)}
        />
      </div>

      {step === "info" && (
        <section
          className="flex w-full flex-col items-center gap-4"
          aria-label="Information sur vos données"
        >
          <Illustration name="confidentialite" className="mx-auto max-w-[260px]" />
          <h2 className="text-2xl">{texts.privacy_notice.title}</h2>
          <ScrollToRead label="Texte d'information sur vos données" onReachedEnd={markRead}>
            <p className={`${BODY_TEXT} whitespace-pre-line text-sm`}>
              {texts.privacy_notice.text}
            </p>
          </ScrollToRead>
          {!hasReadAll && (
            <p id="read-hint" className="text-xs text-ink-soft">
              Faites défiler jusqu&apos;en bas du texte pour continuer.
            </p>
          )}
          <Button
            disabled={!hasReadAll}
            aria-describedby={hasReadAll ? undefined : "read-hint"}
            onClick={() => setStep("adult")}
          >
            J&apos;ai lu cette information
            <Icon name="arrow-right" className="size-4" />
          </Button>
        </section>
      )}

      {step === "adult" && (
        // min-h : la section occupe plus de place ; mt-auto pousse le bloc de suppression en bas.
        <section
          className="flex min-h-[30rem] w-full flex-col items-center gap-6"
          aria-label="Majorité"
        >
          <h2 className="text-2xl">Avez-vous 18 ans ou plus ?</h2>
          <p className={`${BODY_TEXT} text-ink-soft`}>
            Ce service est réservé aux personnes majeures (18 ans ou plus).
          </p>
          <label className="flex w-full items-center justify-center gap-3 rounded-lg border border-line p-5 text-left text-base leading-normal">
            <Checkbox checked={adult} onChange={(e) => setAdult(e.target.checked)} />
            <span>Je confirme avoir 18 ans ou plus.</span>
          </label>
          <Button disabled={!adult} onClick={() => setStep("ai")}>
            Continuer
          </Button>
          <div className="mt-auto flex w-full flex-col items-center gap-2 border-t border-line pt-6">
            <p className={`${BODY_TEXT} text-sm text-ink-soft`}>
              Vous avez moins de 18 ans, ou vous ne souhaitez pas continuer ? Vous pouvez supprimer
              votre compte.
            </p>
            <DeleteAccountButton label="Quitter et supprimer mon compte" />
          </div>
        </section>
      )}

      {step === "ai" && (
        <section
          className="flex w-full flex-col items-center gap-4"
          aria-label="Choix de l'analyse du CV"
        >
          <h2 className="text-2xl">{texts.ai_assist.title}</h2>
          <p className={`${BODY_TEXT} whitespace-pre-line text-sm`}>{texts.ai_assist.text}</p>
          <label className="flex items-start justify-center gap-2.5 text-left text-sm leading-normal">
            <Checkbox checked={aiChoice} onChange={(e) => setAiChoice(e.target.checked)} />
            <span>J&apos;accepte l&apos;analyse de mon CV assistée par IA (facultatif).</span>
          </label>
          <Button disabled={busy} onClick={onFinish}>
            Terminer
          </Button>
          {error && (
            <div className="w-full text-left">
              <Alert variant="danger" role="alert">
                {error}
              </Alert>
            </div>
          )}
        </section>
      )}
    </div>
  );
}
