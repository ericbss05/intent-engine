"use client";

import { useAuth } from "@clerk/nextjs";
import { useRef, useState } from "react";

import { Alert } from "@/components/ui/alert";
import { Input } from "@/components/ui/input";
import { Loading } from "@/components/ui/loading";
import { Hint, Label } from "@/components/ui/label";
import {
  checkFile,
  cvErrorMessage,
  previewAnonymization,
  type AnonymizedPreview,
} from "@/lib/cv-api";

const KIND_LABELS: Record<string, string> = {
  names: "noms",
  emails: "e-mails",
  phones: "téléphones",
  urls: "liens",
  addresses: "adresses",
  birth_dates: "dates de naissance",
  nir: "numéros de sécurité sociale",
  iban: "IBAN",
};

// Les masques sont écrits [NOM], [EMAIL]… par le serveur : on les met en évidence.
// Le texte n'est affiché que dans cet état React : ni localStorage, ni URL, ni cookie.
function MaskedText({ text }: { text: string }) {
  const parts = text.split(/(\[[A-Z_]+\])/g);
  return (
    <pre
      aria-label="Texte du CV tel qu'il serait envoyé, informations personnelles masquées"
      className="max-h-96 overflow-auto whitespace-pre-wrap rounded-[var(--r-md)] bg-mist p-5 text-sm leading-relaxed"
    >
      {parts.map((part, i) =>
        /^\[[A-Z_]+\]$/.test(part) ? (
          <mark key={i} className="bg-transparent font-medium text-orange-text underline">
            {part}
          </mark>
        ) : (
          <span key={i}>{part}</span>
        ),
      )}
    </pre>
  );
}

export function AnonymizationPreview() {
  const { getToken } = useAuth();
  const fileInput = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [preview, setPreview] = useState<AnonymizedPreview | null>(null);

  async function onFile(file: File | undefined) {
    if (!file) return;
    setPreview(null);
    const refused = checkFile(file);
    if (refused) return setError(cvErrorMessage(refused));
    setError(null);
    setBusy(true);
    const token = await getToken();
    const result = token ? await previewAnonymization(token, file) : null;
    if (fileInput.current) fileInput.current.value = ""; // le fichier n'est pas conservé
    setBusy(false);
    if (!result || !result.ok)
      return setError(cvErrorMessage(result ? result.code : "network_error"));
    setPreview(result.data);
  }

  const found = preview ? Object.entries(preview.counts).filter(([, n]) => n > 0) : [];

  return (
    <section className="card flex flex-col gap-4">
      <h2>Voici ce qui serait envoyé à une IA</h2>
      <Hint>
        Aperçu seulement : rien n&apos;est envoyé, rien n&apos;est enregistré. Le masquage réduit le
        risque mais ne le supprime pas : relisez, des informations peuvent rester (par exemple un
        nom de tiers ou une ville peu courante).
      </Hint>
      <Label htmlFor="anon-file">Un CV (PDF)</Label>
      <Input
        id="anon-file"
        ref={fileInput}
        type="file"
        accept="application/pdf,.pdf"
        disabled={busy}
        className="h-auto py-3 file:mr-4 file:rounded-full file:border-0 file:bg-mist file:px-4 file:py-2 file:text-sm file:font-medium file:text-ink"
        onChange={(e) => void onFile(e.target.files?.[0])}
      />
      {busy ? <Loading className="text-ink">Masquage en cours…</Loading> : null}
      {error ? (
        <Alert variant="danger" role="alert">
          {error}
        </Alert>
      ) : null}
      {preview ? (
        <>
          <Alert variant="info" role="status">
            {found.length
              ? "Masqué : " + found.map(([k, n]) => `${n} ${KIND_LABELS[k] ?? k}`).join(", ") + "."
              : "Aucune information personnelle détectée : relisez attentivement."}
          </Alert>
          <MaskedText text={preview.text} />
        </>
      ) : null}
    </section>
  );
}
