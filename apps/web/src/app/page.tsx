import { BackendStatus } from "@/components/backend-status";
import { Sun } from "@/components/ui/sun";

// Accueil : l'unique entrée animée de l'application (titre ligne par ligne, puis lever du soleil).
// Les lignes du titre sont des <span> animés par .hero5-title ; --d règle le décalage de chacune.
export default function Home() {
  return (
    <main className="mx-auto w-full max-w-5xl flex-1 px-6">
      <div className="hero5">
        <h1 className="hero5-title">
          <span className="sans" style={{ "--d": 1 } as React.CSSProperties}>
            Trouvez
          </span>
          <span className="serif" style={{ "--d": 2 } as React.CSSProperties}>
            votre place
          </span>
        </h1>
        <div className="hero5-copy grid gap-4" style={{ "--d": 4 } as React.CSSProperties}>
          <p>
            Piste vous aide à préparer votre recherche de stage ou d&apos;alternance. Le service est
            en cours de construction : vous pouvez déjà créer votre compte, indiquer votre recherche
            et préparer votre profil à partir de votre CV.
          </p>
          <BackendStatus />
        </div>
        <div className="hero5-vert vertical" style={{ "--d": 5 } as React.CSSProperties}>
          Stage · alternance
        </div>
        <Sun />
      </div>
    </main>
  );
}
