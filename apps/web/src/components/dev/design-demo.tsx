"use client";

import { useState } from "react";

import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Chip, Chips } from "@/components/ui/chip";
import { Illustration } from "@/components/ui/illustration";
import { Input } from "@/components/ui/input";
import { Hint, FieldError, Label } from "@/components/ui/label";
import { Score } from "@/components/ui/score";
import { Segmented } from "@/components/ui/segmented";
import { Select } from "@/components/ui/select";
import { Stepper } from "@/components/ui/stepper";
import { Sun } from "@/components/ui/sun";
import { Switch } from "@/components/ui/switch";
import { Textarea } from "@/components/ui/textarea";
import { Tile, Tiles } from "@/components/ui/tile";
import { Timeline } from "@/components/ui/timeline";
import { Toast } from "@/components/ui/toast";

// Reprend les sections de docs/design/v5/preview.html avec NOS composants React (données fictives).
const SWATCHES = [
  ["paper", "--paper"],
  ["tile", "--tile"],
  ["orange-500", "--orange-500"],
  ["orange-400", "--orange-400"],
  ["orange-300", "--orange-300"],
  ["ink", "--ink"],
  ["ink-soft", "--ink-soft"],
  ["mist", "--mist"],
] as const;

const STEPS = [
  ["Votre recherche", "Stage ou alternance, et dans quelle ville ?"],
  ["Vos secteurs", "Choisissez ceux qui vous parlent. Vous pourrez changer."],
  ["Votre CV", "Il est lu ici, anonymisé, puis supprimé."],
] as const;

function Section({
  title,
  hint,
  children,
}: {
  title: string;
  hint?: string;
  children: React.ReactNode;
}) {
  return (
    <section className="grid gap-8 py-16">
      <div className="grid gap-2">
        <h2>{title}</h2>
        {hint && <p className="text-sm text-ink-soft">{hint}</p>}
      </div>
      {children}
    </section>
  );
}

export function DesignDemo() {
  const [step, setStep] = useState(0);
  const [contract, setContract] = useState("alternance");
  const [mode, setMode] = useState("stage");
  const [why, setWhy] = useState(false);
  const [toast, setToast] = useState(false);
  const [loading, setLoading] = useState(false);

  return (
    <main className="mx-auto w-full max-w-[1120px] px-6">
      <header className="relative grid gap-8 overflow-x-clip pt-12">
        <h1 className="text-[clamp(3.25rem,10vw,6.5rem)] leading-[0.95]">
          <span className="sans block">Trouvez</span>
          <span className="serif block">votre place</span>
        </h1>
        <p className="max-w-[36ch] text-sm leading-7 text-ink-soft">
          Page de démonstration du design v5 « Hinode » (développement uniquement).
        </p>
        <Sun />
      </header>

      <Section title="Couleur" hint="L'orange est l'accent ; l'encre fait le travail.">
        <div className="grid grid-cols-[repeat(auto-fit,minmax(130px,1fr))] gap-4">
          {SWATCHES.map(([name, token]) => (
            <div
              key={name}
              className="grid min-h-28 content-end rounded-[var(--r-tile)] px-4 pt-8 pb-4 text-xs ring-1 ring-line ring-inset"
              style={{ background: `var(${token})` }}
            >
              <b className={name === "ink" || name === "ink-soft" ? "text-white" : "text-ink"}>
                {name}
              </b>
            </div>
          ))}
        </div>
      </Section>

      <Section
        title="Tuiles et panneau"
        hint="Un mot en bas, une précision en haut. Choisissez-en une."
      >
        <div className="grid gap-8 md:grid-cols-[2fr_1fr]">
          <Tiles role="radiogroup" aria-label="Type de contrat">
            {[
              ["stage", "Pour quelques mois", "Stage"],
              ["alternance", "Rythme école/entreprise", "Alternance"],
              ["cdd", "Court terme", "CDD"],
              ["autre", "À préciser", "Autre"],
            ].map(([value, hint, title]) => (
              <Tile
                key={value}
                name="contract"
                value={value}
                hint={hint}
                title={title}
                checked={contract === value}
                onChange={() => setContract(value)}
              />
            ))}
          </Tiles>
          <div className="panel-orange">
            <small>Votre recherche</small>
            <span className="big">12 entreprises</span>
            <small>Classées avec une explication. Vous décidez.</small>
            <button type="button" className="btn btn-sm">
              Voir la liste
            </button>
          </div>
        </div>
      </Section>

      <Section title="Boutons et liens" hint="Un seul bouton plein (encre) par zone.">
        <div className="flex flex-wrap items-center gap-3">
          <Button>Enregistrer</Button>
          <Button variant="secondary">Annuler</Button>
          <Button variant="ghost">Plus tard</Button>
          <Button variant="danger">Supprimer</Button>
          <Button size="sm">Petit</Button>
          <Button size="lg">Grand</Button>
          <Button disabled>Désactivé</Button>
          <Button
            loading={loading}
            onClick={() => {
              setLoading(true);
              setTimeout(() => setLoading(false), 1800);
            }}
          >
            {loading ? "Enregistrement" : "Simuler l'attente"}
          </Button>
          <a className="link" href="#fin">
            Un lien souligné
          </a>
        </div>
      </Section>

      <Section title="Champs et choix" hint="Le focus : contour encre et halo orange.">
        <div className="grid gap-8 md:grid-cols-2">
          <div className="grid content-start gap-6">
            <div className="field">
              <Label htmlFor="d-ville">Ville</Label>
              <Input id="d-ville" placeholder="Ex. Lyon" />
              <Hint>Une ville ou une région.</Hint>
            </div>
            <div className="field">
              <Label htmlFor="d-err">Durée (en mois)</Label>
              <Input
                id="d-err"
                aria-invalid="true"
                defaultValue="abc"
                aria-describedby="d-err-msg"
              />
              <div id="d-err-msg">
                <FieldError message="Entrez un nombre entre 1 et 24." />
              </div>
            </div>
            <div className="field">
              <Label htmlFor="d-sel">Niveau d&apos;études</Label>
              <Select id="d-sel" defaultValue="m1">
                <option value="l3">Licence 3</option>
                <option value="m1">Master 1</option>
                <option value="m2">Master 2</option>
              </Select>
            </div>
            <div className="field">
              <Label htmlFor="d-txt">Message</Label>
              <Textarea id="d-txt" placeholder="Quelques mots" />
            </div>
          </div>
          <div className="grid content-start gap-6">
            <Chips role="group" aria-label="Secteurs">
              <Chip defaultChecked>Conseil</Chip>
              <Chip>Finance</Chip>
              <Chip defaultChecked>Industrie</Chip>
              <Chip disabled>Indisponible</Chip>
            </Chips>
            <Segmented
              label="Type de recherche"
              value={mode}
              onChange={setMode}
              options={[
                { value: "stage", label: "Stage" },
                { value: "alternance", label: "Alternance" },
              ]}
            />
            <Checkbox defaultChecked>Je confirme avoir 18 ans ou plus.</Checkbox>
            <div className="flex items-center gap-4">
              <Switch id="d-sw" defaultChecked />
              <Label htmlFor="d-sw">Recevoir un résumé chaque semaine</Label>
            </div>
          </div>
        </div>
      </Section>

      <Section title="Frise" hint="La ligne se trace quand elle entre à l'écran.">
        <Timeline
          items={[
            { when: "12 mars", title: "Candidature envoyée", text: "Atelier Nord, Lyon" },
            {
              when: "19 mars",
              title: "Relance par e-mail",
              text: "Message prêt à relire, rien n'est envoyé sans vous.",
            },
            { when: "2 avril", title: "Entretien", text: "Visioconférence, 30 minutes." },
          ]}
        />
      </Section>

      <Section title="Parcours" hint="Les points deviennent une pilule.">
        <div className="grid gap-6">
          <Stepper label="Étapes de démonstration" steps={STEPS.map((s) => s[0])} current={step} />
          <div key={step} className="panel-in grid min-h-32 content-start gap-2">
            <h3>{STEPS[step][0]}</h3>
            <p>{STEPS[step][1]}</p>
          </div>
          <div className="flex gap-3">
            <Button variant="secondary" disabled={step === 0} onClick={() => setStep(step - 1)}>
              Retour
            </Button>
            <Button onClick={() => setStep((step + 1) % STEPS.length)}>
              {step === STEPS.length - 1 ? "Recommencer" : "Continuer"}
            </Button>
          </div>
        </div>
      </Section>

      <Section title="Résultats" hint="Pas de cadre. Le score a toujours un mot.">
        <div className="rows">
          {[
            ["Atelier Nord", "Lyon · 42 salariés", 5],
            ["Maison Delta", "Paris · 120 salariés", 3],
          ].map(([name, meta, value], i) => (
            <div key={name as string} className="row">
              <div className="flex items-center gap-6">
                <span className="orb" aria-hidden="true">
                  {(name as string)[0]}
                </span>
                <div>
                  <div className="row-title">{name}</div>
                  <div className="row-meta">
                    <span>{meta}</span>
                  </div>
                </div>
              </div>
              <div className="row-side">
                <Score value={value as 3 | 5} />
                {i === 0 && (
                  <Button
                    variant="ghost"
                    size="sm"
                    aria-expanded={why}
                    onClick={() => setWhy(!why)}
                  >
                    {why ? "Masquer" : "Pourquoi ?"}
                  </Button>
                )}
              </div>
              {i === 0 && (
                <div className="why" data-open={why}>
                  <div>
                    <p>Secteur et ville correspondent à vos préférences.</p>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      </Section>

      <Section title="Retours" hint="Bandeaux plats, notification, attente qui respire.">
        <div className="grid gap-3">
          <Alert>Votre CV est lu ici puis supprimé.</Alert>
          <Alert variant="success" role="status">
            Préférences enregistrées.
          </Alert>
          <Alert variant="warning">Ce contact date de plus de 6 mois.</Alert>
          <Alert variant="danger" role="alert">
            L&apos;enregistrement a échoué. Réessayez.
          </Alert>
        </div>
        <div className="flex flex-wrap items-center gap-6">
          <Badge variant="new">Nouveau</Badge>
          <Badge>Neutre</Badge>
          <Badge variant="success">Vérifié</Badge>
          <Badge variant="danger">Introuvable</Badge>
          <span className="loader" role="status" aria-label="Chargement" />
          <span className="skeleton w-40" aria-hidden="true" />
          <Button variant="secondary" onClick={() => setToast(true)}>
            Afficher une notification
          </Button>
        </div>
        <div className="card card-tile flex items-center gap-6">
          <svg className="done-mark" viewBox="0 0 72 72" aria-hidden="true">
            <circle cx="36" cy="36" r="30" />
            <path d="M24 37l8 8 16-18" />
          </svg>
          <div>
            <h3>Candidature enregistrée</h3>
            <p>Retrouvez-la dans votre liste.</p>
          </div>
        </div>
        {toast && <Toast onClose={() => setToast(false)}>Préférences enregistrées</Toast>}
      </Section>

      <Section title="Illustration d'onboarding" hint="La seule conservée.">
        <Illustration name="confidentialite" />
      </Section>

      <footer id="fin" className="pb-32 text-sm text-ink-soft">
        Avec « mouvement réduit », tout s&apos;affiche directement, sans animation.
      </footer>
    </main>
  );
}
