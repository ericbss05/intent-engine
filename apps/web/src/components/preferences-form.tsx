"use client";

import { useAuth } from "@clerk/nextjs";
import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { useForm, type FieldErrors } from "react-hook-form";

import { ErrorState } from "@/components/error-state";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Radio } from "@/components/ui/checkbox";
import { Icon } from "@/components/ui/icon";
import { Illustration } from "@/components/ui/illustration";
import { Input } from "@/components/ui/input";
import { FieldError, Hint, Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Stepper } from "@/components/ui/stepper";
import { Textarea } from "@/components/ui/textarea";
import {
  getPreferences,
  getSectors,
  savePreferences,
  type Sector,
} from "@/lib/preferences-api";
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

const MAX_SECTORS = 10; // même limite que le texte « 10 maximum » et que la validation du schéma

// Les 4 étapes. `fields` = champs validés avant de passer à l'étape suivante.
const STEPS: {
  id: string;
  label: string;
  description: string;
  fields: (keyof PreferencesFormValues)[];
}[] = [
  {
    id: "poste",
    label: "Le poste",
    description: "Le type de contrat et le métier que vous visez.",
    fields: ["contract_type", "duration_months", "target_role"],
  },
  {
    id: "secteurs",
    label: "Secteurs",
    description: `Choisissez jusqu'à ${MAX_SECTORS} secteurs.`,
    fields: ["sectors"],
  },
  {
    id: "zone",
    label: "Zone de recherche",
    description: "Où vous souhaitez travailler, et jusqu'où vous pouvez aller.",
    fields: ["zone_location", "zone_radius_km"],
  },
  {
    id: "entreprises",
    label: "Entreprises",
    description:
      "Le type d'entreprise qui vous convient, et celles à ne pas revoir.",
    fields: ["company_size", "priorities", "excluded_sirens_text"],
  },
];

// Une étape = un panneau. Les panneaux inactifs restent dans la page (masqués) : les valeurs
// saisies et la validation ne sont donc jamais perdues quand on change d'étape.
function Panel({
  index,
  current,
  children,
}: {
  index: number;
  current: number;
  children: ReactNode;
}) {
  const step = STEPS[index];
  const active = index === current;
  return (
    <section
      aria-labelledby={`step-${step.id}`}
      className={active ? "flex flex-col gap-8" : "hidden"}
    >
      <div className="flex flex-col gap-1.5">
        <p className="text-sm text-ink-soft">
          Étape {index + 1} sur {STEPS.length}
        </p>
        <h2
          id={`step-${step.id}`}
          tabIndex={-1}
          className="text-2xl font-semibold tracking-tight outline-none"
        >
          {step.label}
        </h2>
        <p className="text-sm text-ink-soft">{step.description}</p>
      </div>
      {children}
    </section>
  );
}

// Pastille à cocher (choix multiples). La case native est masquée mais reste focusable au clavier :
// l'état coché se voit au contour noir, au fond orange très clair et au petit point orange.
function Chip({ input, children }: { input: ReactNode; children: ReactNode }) {
  return (
    <label className="group/opt inline-flex cursor-pointer items-center gap-2 rounded-full border border-line px-4 py-2 text-sm transition-colors hover:bg-[var(--bg-subtle)] has-[:checked]:border-[var(--ink)] has-[:checked]:bg-[var(--orange-50)] has-[:disabled]:cursor-not-allowed has-[:disabled]:opacity-40 has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-[var(--ink)]">
      {input}
      <span
        aria-hidden="true"
        className="size-1.5 rounded-full bg-transparent group-has-[:checked]/opt:bg-[var(--orange-500)]"
      />
      {children}
    </label>
  );
}

// Une ligne du récapitulatif.
function SummaryRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex flex-col gap-1 border-b border-line py-3.5 last:border-b-0">
      <dt className="text-xs text-ink-soft">{label}</dt>
      <dd className={value ? "text-sm font-medium" : "text-sm text-ink-soft"}>
        {value || "À compléter"}
      </dd>
    </div>
  );
}

type Option = { value: unknown; label: string };
const list = (x: unknown): string[] => (Array.isArray(x) ? x.map(String) : []);
const labelOf = (options: readonly Option[], v: string) =>
  options.find((o) => String(o.value) === v)?.label ?? v;

export function PreferencesForm() {
  const { getToken } = useAuth();
  const [load, setLoad] = useState<Load>("loading");
  const [save, setSave] = useState<Save>("idle");
  const [sectors, setSectors] = useState<Sector[]>([]);
  const [step, setStep] = useState(0);
  const isLast = step === STEPS.length - 1;

  const {
    register,
    handleSubmit,
    reset,
    watch,
    trigger,
    formState: { errors },
  } = useForm<PreferencesFormValues>({
    resolver: zodResolver(preferencesFormSchema),
    defaultValues: DEFAULT_FORM_VALUES,
  });

  // Valeurs en direct : alimentent le compteur de secteurs et le récapitulatif.
  const live = watch() as Record<string, unknown>;
  const selectedSectors = list(live.sectors);
  const atLimit = selectedSectors.length >= MAX_SECTORS;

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

  // À chaque changement d'étape, le titre reçoit le focus (lecteurs d'écran, clavier).
  const firstRun = useRef(true);
  useEffect(() => {
    if (firstRun.current) {
      firstRun.current = false;
      return;
    }
    document.getElementById(`step-${STEPS[step].id}`)?.focus();
  }, [step]);

  // « Continuer » : on valide uniquement les champs de l'étape en cours.
  async function next() {
    const ok = await trigger(STEPS[step].fields);
    if (ok) setStep(step + 1);
  }

  // Si l'enregistrement final trouve une erreur dans une autre étape, on y retourne.
  function onInvalid(errs: FieldErrors<PreferencesFormValues>) {
    const index = STEPS.findIndex((s) => s.fields.some((f) => errs[f]));
    if (index >= 0) setStep(index);
  }

  async function onSubmit(values: PreferencesFormValues) {
    setSave("saving");
    const token = await getToken();
    const result = token
      ? await savePreferences(token, toPayload(values))
      : null;
    setSave(result?.ok ? "saved" : "error");
  }

  if (load === "loading")
    return (
      <p role="status" className="text-ink-soft">
        Chargement…
      </p>
    );
  if (load === "error") {
    return (
      <ErrorState>
        Impossible de charger le questionnaire pour le moment.
      </ErrorState>
    );
  }

  // Récapitulatif (colonne de droite)
  const duration = String(live.duration_months ?? "").trim();
  const zone = String(live.zone_location ?? "").trim();
  const radius = String(live.zone_radius_km ?? "");
  const radiusText =
    radius === ""
      ? ""
      : Number(radius) === 0
        ? "Cette zone seulement"
        : `${Number(radius)} km`;
  const summary = [
    {
      label: "Contrat",
      value: [
        labelOf(CONTRACT_TYPES, String(live.contract_type ?? "")),
        duration ? `${duration} mois` : "",
      ]
        .filter(Boolean)
        .join(" · "),
    },
    { label: "Métier", value: String(live.target_role ?? "").trim() },
    {
      label: "Secteurs",
      value: selectedSectors
        .map((id) => sectors.find((s) => String(s.id) === id)?.label ?? id)
        .join(", "),
    },
    {
      label: "Zone",
      value: zone ? [zone, radiusText].filter(Boolean).join(" · ") : "",
    },
    {
      label: "Taille",
      value: list(live.company_size)
        .map((v) => labelOf(COMPANY_SIZES, v))
        .join(", "),
    },
    {
      label: "Priorités",
      value: list(live.priorities)
        .map((v) => labelOf(PRIORITIES, v))
        .join(", "),
    },
  ];

  return (
    // @container : la mise en page suit la largeur disponible dans la page. Moins de 56rem
    // (896 px) : une seule colonne, sans récapitulatif. Au-delà : formulaire + récapitulatif.
    <div className="@container">
      <div className="grid gap-12 @4xl:grid-cols-[minmax(0,1fr)_21rem]">
        <form
          onSubmit={(e) => {
            // La touche Entrée ne doit pas envoyer le formulaire avant la dernière étape.
            if (!isLast) {
              e.preventDefault();
              void next();
              return;
            }
            return handleSubmit(onSubmit, onInvalid)(e);
          }}
          className="flex flex-col gap-10"
          noValidate
        >
          <Stepper
            label="Étapes du questionnaire"
            steps={STEPS.map((s) => s.label)}
            current={step}
          />

          <div className="min-h-[22rem]">
            <Panel index={0} current={step}>
              <fieldset className="flex flex-col gap-3">
                <legend className="mb-3 text-sm font-medium">
                  Type de contrat
                </legend>
                <div className="grid grid-cols-2 gap-3">
                  {CONTRACT_TYPES.map((c) => (
                    <label
                      key={c.value}
                      className="flex h-14 min-w-0 cursor-pointer items-center gap-3 rounded-lg border border-line px-4 text-[0.9375rem] transition-colors hover:bg-[var(--bg-subtle)] has-[:checked]:border-[var(--ink)] has-[:checked]:bg-[var(--orange-50)]"
                    >
                      <Radio
                        value={c.value}
                        className="mt-0"
                        {...register("contract_type")}
                      />
                      {c.label}
                    </label>
                  ))}
                </div>
                <FieldError message={errors.contract_type?.message} />
              </fieldset>

              <div className="flex flex-col gap-2">
                <Label htmlFor="duration">Durée (en mois)</Label>
                <Input
                  id="duration"
                  inputMode="numeric"
                  className="max-w-40"
                  {...register("duration_months")}
                />
                <FieldError message={errors.duration_months?.message} />
              </div>

              <div className="flex flex-col gap-2">
                <Label htmlFor="role">Métier visé</Label>
                <Input
                  id="role"
                  placeholder="Ex. analyste financier"
                  {...register("target_role")}
                />
                <FieldError message={errors.target_role?.message} />
              </div>
            </Panel>

            <Panel index={1} current={step}>
              <fieldset className="flex flex-col gap-4">
                <legend className="sr-only">
                  Secteurs ({MAX_SECTORS} maximum)
                </legend>
                <p
                  aria-live="polite"
                  className="flex items-center gap-2 text-sm text-ink-soft"
                >
                  <span
                    aria-hidden="true"
                    className="size-1.5 rounded-full bg-[var(--orange-500)]"
                  />
                  {selectedSectors.length} sur {MAX_SECTORS}
                </p>
                <div className="flex flex-wrap gap-2">
                  {sectors.map((s) => (
                    <Chip
                      key={s.id}
                      input={
                        <input
                          type="checkbox"
                          value={s.id}
                          className="sr-only"
                          disabled={
                            atLimit && !selectedSectors.includes(String(s.id))
                          }
                          {...register("sectors")}
                        />
                      }
                    >
                      {s.label}
                    </Chip>
                  ))}
                </div>
                <FieldError message={errors.sectors?.message} />
              </fieldset>
            </Panel>

            <Panel index={2} current={step}>
              <fieldset className="flex flex-col gap-2">
                <legend className="sr-only">Zone de recherche</legend>
                <div className="grid gap-6 sm:grid-cols-2">
                  <div className="flex flex-col gap-2">
                    <Label htmlFor="location">Code postal ou département</Label>
                    <Input
                      id="location"
                      placeholder="75011 ou 75"
                      {...register("zone_location")}
                    />
                  </div>
                  <div className="flex flex-col gap-2">
                    <Label htmlFor="radius">Rayon</Label>
                    <Select id="radius" {...register("zone_radius_km")}>
                      {RADIUS_OPTIONS.map((r) => (
                        <option key={r} value={r}>
                          {r === 0 ? "Cette zone seulement" : `${r} km`}
                        </option>
                      ))}
                    </Select>
                  </div>
                </div>
                <FieldError
                  message={
                    errors.zone_location?.message ??
                    errors.zone_radius_km?.message
                  }
                />
              </fieldset>
            </Panel>

            <Panel index={3} current={step}>
              <fieldset className="flex flex-col gap-3">
                <legend className="mb-3 text-sm font-medium">
                  Taille d&apos;entreprise
                </legend>
                <div className="flex flex-wrap gap-2">
                  {COMPANY_SIZES.map((c) => (
                    <Chip
                      key={c.value}
                      input={
                        <input
                          type="checkbox"
                          value={c.value}
                          className="sr-only"
                          {...register("company_size")}
                        />
                      }
                    >
                      {c.label}
                    </Chip>
                  ))}
                </div>
                <FieldError message={errors.company_size?.message} />
              </fieldset>

              <fieldset className="flex flex-col gap-3">
                <legend className="mb-3 text-sm font-medium">
                  Ce qui compte le plus{" "}
                  <span className="font-normal text-ink-soft">
                    (facultatif)
                  </span>
                </legend>
                <div className="flex flex-wrap gap-2">
                  {PRIORITIES.map((p) => (
                    <Chip
                      key={p.value}
                      input={
                        <input
                          type="checkbox"
                          value={p.value}
                          className="sr-only"
                          {...register("priorities")}
                        />
                      }
                    >
                      {p.label}
                    </Chip>
                  ))}
                </div>
                <FieldError message={errors.priorities?.message} />
              </fieldset>

              <div className="flex flex-col gap-2">
                <Label htmlFor="excluded">
                  Entreprises déjà contactées{" "}
                  <span className="font-normal text-ink-soft">
                    (facultatif)
                  </span>
                </Label>
                <Hint>
                  Un numéro SIREN (9 chiffres) par ligne : ces entreprises ne
                  vous seront pas proposées.
                </Hint>
                <Textarea
                  id="excluded"
                  rows={3}
                  {...register("excluded_sirens_text")}
                />
                <FieldError message={errors.excluded_sirens_text?.message} />
              </div>
            </Panel>
          </div>

          {save === "saved" && (
            <div className="flex items-center gap-4">
              <Illustration name="succes" className="w-28 shrink-0" />
              <Alert variant="success" role="status">
                Préférences enregistrées.
              </Alert>
            </div>
          )}
          {save === "error" && (
            <Alert variant="danger" role="alert">
              L&apos;enregistrement a échoué. Vérifiez le formulaire puis
              réessayez.
            </Alert>
          )}

          <div className="flex items-center justify-between gap-4 border-t border-line pt-6">
            {step === 0 ? (
              <Link
                href="/account"
                className="whitespace-nowrap text-sm text-ink-soft underline decoration-orange-500 decoration-2 underline-offset-4 hover:text-[var(--ink)]"
              >
                Retour à mon compte
              </Link>
            ) : (
              <Button
                type="button"
                variant="ghost"
                className="-ml-3"
                onClick={() => setStep(step - 1)}
              >
                <Icon name="arrow-right" className="size-4 rotate-180" />
                Retour
              </Button>
            )}
            {isLast ? (
              <Button type="submit" disabled={save === "saving"}>
                {save === "saving" ? "Enregistrement…" : "Enregistrer"}
              </Button>
            ) : (
              <Button type="button" onClick={next}>
                Continuer
                <Icon name="arrow-right" className="size-4" />
              </Button>
            )}
          </div>
        </form>

        {/* Récapitulatif en direct (masqué sur petit écran) */}
        <aside className="hidden h-fit rounded-xl bg-[var(--bg-subtle)] p-6 @4xl:sticky @4xl:top-8 @4xl:block">
          <h2 className="flex items-center gap-2 text-base font-semibold tracking-tight">
            <span
              aria-hidden="true"
              className="size-1.5 rounded-full bg-[var(--orange-500)]"
            />
            Ma recherche en bref
          </h2>
          <p className="mt-1 text-sm text-ink-soft">
            Mis à jour pendant que vous répondez.
          </p>
          <dl className="mt-4">
            {summary.map((r) => (
              <SummaryRow key={r.label} label={r.label} value={r.value} />
            ))}
          </dl>
        </aside>
      </div>
    </div>
  );
}