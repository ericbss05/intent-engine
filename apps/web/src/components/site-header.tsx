import { Show, UserButton } from "@clerk/nextjs";
import Image from "next/image";
import Link from "next/link";

import { NavLink } from "@/components/nav-link";

export function SiteHeader() {
  return (
    <header className="border-b border-line">
      <div className="mx-auto flex h-16 w-full max-w-2xl items-center justify-between px-6">
        <Link href="/" aria-label="Piste, accueil">
          <Image src="/brand/logo/piste-lockup.svg" alt="" width={112} height={28} priority />
        </Link>
        <nav className="flex items-center gap-5 sm:gap-8">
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
