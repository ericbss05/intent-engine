"use client";

import { useAuth } from "@clerk/nextjs";
import { useEffect, useState } from "react";

import { Alert } from "@/components/ui/alert";
import { getAdminStatus } from "@/lib/account-api";

type State = "loading" | "allowed" | "denied" | "error";

// Ce composant n'a AUCUN pouvoir : il affiche ce que le backend décide (200 ou 403).
export function AdminPanel() {
  const { getToken } = useAuth();
  const [state, setState] = useState<State>("loading");

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const token = await getToken();
      const result = token ? await getAdminStatus(token) : null;
      if (cancelled) return;
      if (result?.ok) setState("allowed");
      else if (result && result.status === 403) setState("denied");
      else setState("error");
    })();
    return () => {
      cancelled = true;
    };
  }, [getToken]);

  if (state === "loading")
    return (
      <p role="status" className="text-ink-soft">
        Chargement…
      </p>
    );
  if (state === "denied")
    return (
      <Alert variant="warning" role="alert">
        Accès refusé : espace réservé aux administrateurs.
      </Alert>
    );
  if (state === "error")
    return (
      <Alert variant="danger" role="alert">
        Service indisponible.
      </Alert>
    );
  return <p>Espace d&apos;administration (vide pour l&apos;instant).</p>;
}
