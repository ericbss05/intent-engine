"use client";

import { useAuth, useClerk } from "@clerk/nextjs";
import { useState } from "react";

import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Icon } from "@/components/ui/icon";
import { deleteMyAccount } from "@/lib/account-api";

// Deux clics volontaires : la suppression est définitive.
export function DeleteAccountButton({ label = "Supprimer mon compte" }: { label?: string }) {
  const { getToken } = useAuth();
  const { signOut } = useClerk();
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onConfirm() {
    setBusy(true);
    setError(null);
    const token = await getToken();
    if (!token) {
      setError("Session expirée. Reconnectez-vous puis réessayez.");
      setBusy(false);
      return;
    }
    const result = await deleteMyAccount(token);
    if (result.ok) {
      await signOut({ redirectUrl: "/" });
      return;
    }
    // 502 : nos données sont déjà effacées mais la suppression du compte doit être relancée.
    setError(
      result.code === "identity_deletion_failed"
        ? "Vos données sont supprimées, mais la fermeture du compte a échoué. Réessayez."
        : "La suppression a échoué. Réessayez dans un instant.",
    );
    setBusy(false);
  }

  if (!confirming) {
    return (
      <Button variant="destructive" className="self-start" onClick={() => setConfirming(true)}>
        <Icon name="trash" className="size-4" />
        {label}
      </Button>
    );
  }
  return (
    <div className="flex flex-col gap-3" role="alertdialog" aria-label="Confirmer la suppression">
      <p className="text-sm">
        Cette action supprime définitivement votre compte et toutes vos données. Elle est
        irréversible.
      </p>
      <div className="flex gap-2">
        <Button variant="destructive" disabled={busy} onClick={onConfirm}>
          Oui, tout supprimer
        </Button>
        <Button variant="secondary" disabled={busy} onClick={() => setConfirming(false)}>
          Annuler
        </Button>
      </div>
      {error && (
        <Alert variant="danger" role="alert">
          {error}
        </Alert>
      )}
    </div>
  );
}
