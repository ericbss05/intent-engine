"use client";

import { useAuth } from "@clerk/nextjs";
import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";

import { ErrorState } from "@/components/error-state";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Checkbox, Radio } from "@/components/ui/checkbox";
import { Illustration } from "@/components/ui/illustration";
import { Input } from "@/components/ui/input";
import { FieldError, Hint, Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { getPreferences, getSectors, savePreferences, type Sector } from "@/lib/preferences-api";
import {
  COMPANY_SIZES,
  CONTRACT_TYPES,
  DEFAULT_FORM_VALUES,
  PRIORITIES,
  RADIUS_OPTIONS,
  fromPayload,
  preferencesFormSchema,
  toPayload,
  type PreferencesFormValues,
} from "@/lib/preferences-schema";

type Load = "loading" | "ready" | "error";
type Save = "idle" | "saving" | "saved" | "error";

export function PreferencesForm() {
  const { getToken } = useAuth();
  const [load, setLoad] = useState<Load>("loading");
  const [save, setSave] = useState<Save>("idle");
  const [sectors, setSectors] = useState<Sector[]>([]);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<PreferencesFormValues>({
    resolver: zodResolver(preferencesFormSchema),
    defaultValues: DEFAULT_FORM_VALUES,
  });

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const token = await getToken();
      const [sectorsResult, prefsResult] = await Promise.all([
        getSectors(),
        token ? getPreferences(token) : Promise.resolve(null),
      ]);
      if (cancelled) return;
      if (!sectorsResult.ok) return setLoad("error");
      setSectors(sectorsResult.data);
      if (prefsResult?.ok) {
        reset(fromPayload(prefsResult.data));
        setLoad("ready");
      } else if (prefsResult && prefsResult.status === 404) {
        setLoad("ready"); // première fois : formulaire vide
      } else {
        setLoad("error");
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [getToken, reset]);

  async function onSubmit(values: PreferencesFormValues) {
    setSave("saving");
    const token = await getToken();
    const result = token ? await savePreferences(token, toPayload(values)) : null;
    setSave(result?.ok ? "saved" : "error");
  }

  if (load === "loading")
    return (
      <p role="status" className="text-ink-soft">
        Chargement…
      </p>
    );
  if (load === "error") {
    return <ErrorState>Impossible de charger le questionnaire pour le moment.</ErrorState>;
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-8" noValidate>
      <fieldset className="flex flex-col gap-2">
        <legend className="text-sm font-medium">Type de contrat</legend>
        <div className="flex gap-6">
          {CONTRACT_TYPES.map((c) => (
            <label key={c.value} className="flex items-center gap-2.5 text-sm">
              <Radio value={c.value} className="mt-0" {...register("contract_type")} />
              {c.label}
            </label>
          ))}
        </div>
        <FieldError message={errors.contract_type?.message} />
      </fieldset>

      <div className="flex flex-col gap-1">
        <Label htmlFor="duration">Durée (en mois)</Label>
        <Input id="duration" inputMode="numeric" {...register("duration_months")} />
        <FieldError message={errors.duration_months?.message} />
      </div>

      <div className="flex flex-col gap-1">
        <Label htmlFor="role">Métier visé</Label>
        <Input id="role" placeholder="Ex. analyste financier" {...register("target_role")} />
        <FieldError message={errors.target_role?.message} />
      </div>

      <fieldset className="flex flex-col gap-2">
        <legend className="text-sm font-medium">Secteurs (10 maximum)</legend>
        <div className="grid gap-1 sm:grid-cols-2">
          {sectors.map((s) => (
            <label key={s.id} className="flex items-start gap-2.5 text-sm">
              <Checkbox value={s.id} {...register("sectors")} />
              {s.label}
            </label>
          ))}
        </div>
        <FieldError message={errors.sectors?.message} />
      </fieldset>

      <fieldset className="flex flex-col gap-2">
        <legend className="text-sm font-medium">Zone de recherche</legend>
        <div className="flex flex-wrap items-end gap-4">
          <div className="flex flex-col gap-1">
            <Label htmlFor="location" className="font-normal">
              Code postal ou département
            </Label>
            <Input id="location" placeholder="75011 ou 75" {...register("zone_location")} />
          </div>
          <div className="flex flex-col gap-1">
            <Label htmlFor="radius" className="font-normal">
              Rayon
            </Label>
            <Select id="radius" {...register("zone_radius_km")}>
              {RADIUS_OPTIONS.map((r) => (
                <option key={r} value={r}>
                  {r === 0 ? "Cette zone seulement" : `${r} km`}
                </option>
              ))}
            </Select>
          </div>
        </div>
        <FieldError message={errors.zone_location?.message ?? errors.zone_radius_km?.message} />
      </fieldset>

      <fieldset className="flex flex-col gap-2">
        <legend className="text-sm font-medium">Taille d&apos;entreprise</legend>
        {COMPANY_SIZES.map((c) => (
          <label key={c.value} className="flex items-start gap-2.5 text-sm">
            <Checkbox value={c.value} {...register("company_size")} />
            {c.label}
          </label>
        ))}
        <FieldError message={errors.company_size?.message} />
      </fieldset>

      <fieldset className="flex flex-col gap-2">
        <legend className="text-sm font-medium">Ce qui compte le plus (facultatif)</legend>
        {PRIORITIES.map((p) => (
          <label key={p.value} className="flex items-start gap-2.5 text-sm">
            <Checkbox value={p.value} {...register("priorities")} />
            {p.label}
          </label>
        ))}
        <FieldError message={errors.priorities?.message} />
      </fieldset>

      <div className="flex flex-col gap-1">
        <Label htmlFor="excluded">Entreprises déjà contactées (facultatif)</Label>
        <Hint>
          Un numéro SIREN (9 chiffres) par ligne : ces entreprises ne vous seront pas proposées.
        </Hint>
        <Textarea id="excluded" rows={3} {...register("excluded_sirens_text")} />
        <FieldError message={errors.excluded_sirens_text?.message} />
      </div>

      <div className="flex items-center gap-4">
        <Button type="submit" disabled={save === "saving"}>
          Enregistrer
        </Button>
        <Link
          href="/account"
          className="text-sm underline decoration-orange-500 decoration-2 underline-offset-4"
        >
          Retour à mon compte
        </Link>
      </div>
      {save === "saved" && (
        <div className="flex flex-col items-start gap-3">
          <Illustration name="succes" className="max-w-[200px]" />
          <Alert variant="success" role="status">
            Préférences enregistrées.
          </Alert>
        </div>
      )}
      {save === "error" && (
        <Alert variant="danger" role="alert">
          L&apos;enregistrement a échoué. Vérifiez le formulaire puis réessayez.
        </Alert>
      )}
    </form>
  );
}
