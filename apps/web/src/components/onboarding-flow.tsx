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
import { Loading } from "@/components/ui/loading";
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

// Texte courant : aligné à gauche (plus lisible que justifié), lignes limitées à 56 caractères par p.
const BODY_TEXT = "w-full";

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
      className="card max-h-72 w-full overflow-y-auto overscroll-contain p-6 sm:p-8"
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
      <ErrorState>Impossible de charger les informations. Réessayez dans un instant.</ErrorState>
    );
  }
  if (!texts) return <Loading />;

  return (
    <div className="flex flex-col gap-10">
      <div>
        <Stepper
          label="Étapes"
          steps={STEPS.map((s) => s.label)}
          current={STEPS.findIndex((s) => s.id === step)}
        />
      </div>

      {step === "info" && (
        <section
          className="flex w-full flex-col items-start gap-6"
          aria-label="Information sur vos données"
        >
          <Illustration name="confidentialite" className="max-w-[260px]" />
          <h2>{texts.privacy_notice.title}</h2>
          <ScrollToRead label="Texte d'information sur vos données" onReachedEnd={markRead}>
            <p className={`${BODY_TEXT} whitespace-pre-line text-sm`}>
              {texts.privacy_notice.text}
            </p>
          </ScrollToRead>
          {!hasReadAll && (
            <p id="read-hint" className="text-sm text-ink-soft">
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
          className="flex min-h-[30rem] w-full flex-col items-start gap-6"
          aria-label="Majorité"
        >
          <h2>Avez-vous 18 ans ou plus ?</h2>
          <p className={`${BODY_TEXT} text-ink-soft`}>
            Ce service est réservé aux personnes majeures (18 ans ou plus).
          </p>
          <Checkbox checked={adult} onChange={(e) => setAdult(e.target.checked)}>
            Je confirme avoir 18 ans ou plus.
          </Checkbox>
          <Button disabled={!adult} onClick={() => setStep("ai")}>
            Continuer
          </Button>
          <div className="card card-tile mt-auto flex w-full flex-col items-start gap-3">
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
          className="flex w-full flex-col items-start gap-6"
          aria-label="Choix de l'analyse du CV"
        >
          <h2>{texts.ai_assist.title}</h2>
          <p className={`${BODY_TEXT} whitespace-pre-line text-sm`}>{texts.ai_assist.text}</p>
          <Checkbox checked={aiChoice} onChange={(e) => setAiChoice(e.target.checked)}>
            J&apos;accepte l&apos;analyse de mon CV assistée par IA (facultatif).
          </Checkbox>
          <Button disabled={busy} onClick={onFinish}>
            Terminer
          </Button>
          {error && (
            <div className="w-full">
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
