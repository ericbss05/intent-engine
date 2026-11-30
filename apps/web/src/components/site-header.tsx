import { Show, UserButton } from "@clerk/nextjs";
import Image from "next/image";
import Link from "next/link";

import { NavLink } from "@/components/nav-link";

// En-tête unique, posé dans le layout racine : marque à gauche, liens à droite, menu du compte
// tout à droite. Le style (.nav : point orange sous le lien survolé ou courant) vient de components.css.
export function SiteHeader() {
  return (
    <header className="mx-auto w-full max-w-5xl px-6">
      <div className="nav">
        <Link href="/" className="brand" aria-label="Piste, accueil">
          <Image src="/brand/logo/piste-lockup.svg" alt="" width={112} height={28} priority />
        </Link>
        <nav aria-label="Principale" className="flex items-center gap-5 sm:gap-8">
          <Show when="signed-in">
            <NavLink href="/cv">Mon CV</NavLink>
            <NavLink href="/account">Mon compte</NavLink>
            {/* Le menu du bouton contient « Se déconnecter ». */}
            <UserButton />
          </Show>
          <Show when="signed-out">
            <NavLink href="/sign-in">Se connecter</NavLink>
            <NavLink href="/sign-up">Créer un compte</NavLink>
          </Show>
        </nav>
      </div>
    </header>
  );
}
