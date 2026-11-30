"use client";

import { useAuth } from "@clerk/nextjs";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import Link from "next/link";

import { AiConsentPanel } from "@/components/ai-consent-panel";
import { DeleteAccountButton } from "@/components/delete-account-button";
import { ErrorState } from "@/components/error-state";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Icon } from "@/components/ui/icon";
import { exportMyData, getMe, type Me } from "@/lib/account-api";

type State = { kind: "loading" } | { kind: "error" } | { kind: "ready"; me: Me };

export function AccountPanel() {
  const { getToken } = useAuth();
  const router = useRouter();
  const [state, setState] = useState<State>({ kind: "loading" });
  const [exportError, setExportError] = useState(false);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const token = await getToken();
      const result = token ? await getMe(token) : null;
      if (cancelled) return;
      if (result?.ok && result.data.adult_confirmed) {
        setState({ kind: "ready", me: result.data });
      } else if (result?.ok || (result && result.status === 404)) {
        // Profil absent ou case 18+ pas encore cochée : on passe par l'étape d'inscription.
        router.replace("/onboarding");
      } else {
        setState({ kind: "error" });
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [getToken, router]);

  async function onExport() {
    setExportError(false);
    const token = await getToken();
    const result = token ? await exportMyData(token) : null;
    if (!result?.ok) {
      setExportError(true);
      return;
    }
    // Téléchargement côté navigateur : le fichier n'est jamais stocké ailleurs.
    const url = URL.createObjectURL(result.data);
    const link = document.createElement("a");
    link.href = url;
    link.download = "mes-donnees.json";
    link.click();
    URL.revokeObjectURL(url);
  }

  if (state.kind === "loading")
    return (
      <p role="status" className="text-ink-soft">
        Chargement…
      </p>
    );
  if (state.kind === "error") {
    return <ErrorState>Impossible de charger votre compte pour le moment.</ErrorState>;
  }
  return (
    <div className="flex flex-col gap-12">
      <p>
        Compte actif.{" "}
        <Link
          href="/preferences"
          className="underline decoration-orange-500 decoration-2 underline-offset-4"
        >
          Modifier ma recherche
        </Link>
      </p>
      <AiConsentPanel />
      <section className="flex flex-col gap-3 border-t border-line pt-8">
        <h2 className="text-2xl">Mes données</h2>
        <p className="text-sm text-ink-soft">
          Téléchargez toutes les données que nous conservons sur vous (format JSON).
        </p>
        <Button variant="secondary" onClick={onExport} className="self-start">
          <Icon name="download" className="size-4" />
          Exporter mes données
        </Button>
        {exportError && (
          <Alert variant="danger" role="alert">
            L&apos;export a échoué. Réessayez.
          </Alert>
        )}
      </section>
      <section className="flex flex-col gap-3 border-t border-line pt-8">
        <h2 className="text-2xl">Supprimer mon compte</h2>
        <DeleteAccountButton />
      </section>
    </div>
  );
}
