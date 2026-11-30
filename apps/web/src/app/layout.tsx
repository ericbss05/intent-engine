import { ClerkProvider } from "@clerk/nextjs";
import { frFR } from "@clerk/localizations";
import type { Metadata } from "next";
import { Suspense } from "react";
import { Cormorant } from "next/font/google";
import { SiteHeader } from "@/components/site-header";
import "./globals.css";

// Cormorant (titres) : next/font la télécharge au build et la sert depuis notre propre domaine.
// Aucune requête vers Google au runtime (RGPD : l'adresse IP du visiteur ne leur est pas transmise).
// Le texte courant utilise la pile système Helvetica Neue (tokens.css), donc rien à charger.
// Variable nommée --font-cormorant : tokens.css l'insère dans --font-serif avec ses polices de repli.
const cormorant = Cormorant({
  subsets: ["latin"],
  weight: ["300", "400", "500", "600"],
  variable: "--font-cormorant",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Piste",
  description: "Aide à la recherche de stage et d'alternance",
};

// Apparence des composants Clerk (connexion, inscription, menu du compte) alignée sur la charte v5.
// Les couleurs sont des références aux tokens (var(--…)) : aucune valeur hexadécimale ici, et un
// changement dans tokens.css se répercute sur Clerk. Encre pour l'action principale, bouton pilule,
// champs à 20 px de rayon, aucune ombre ni dégradé sur les éléments Clerk.
const clerkAppearance = {
  variables: {
    colorPrimary: "var(--ink)",
    colorPrimaryForeground: "var(--white)",
    colorForeground: "var(--ink)",
    colorMutedForeground: "var(--ink-soft)",
    colorBackground: "var(--surface)",
    colorInput: "var(--surface)",
    colorInputForeground: "var(--ink)",
    colorBorder: "var(--border-input)",
    colorDanger: "var(--danger)",
    colorSuccess: "var(--success)",
    colorRing: "var(--ink)",
    colorShadow: "transparent",
    borderRadius: "1.25rem",
    fontFamily: "inherit",
  },
  elements: {
    cardBox: { boxShadow: "none", border: "none" },
    card: { boxShadow: "none", border: "none", backgroundImage: "none" },
    // Clerk met par défaut un dégradé et une ombre sur ses boutons et champs.
    formButtonPrimary: {
      backgroundImage: "none !important",
      boxShadow: "none !important",
      borderRadius: "999px !important",
      "&::after": { display: "none" },
    },
    socialButtonsBlockButton: {
      boxShadow: "none !important",
      borderRadius: "999px !important",
      border: "1px solid var(--border-input) !important",
    },
    formFieldInput: {
      boxShadow: "none !important",
      border: "1px solid var(--border-input) !important",
    },
    footer: { background: "transparent", backgroundImage: "none" },
    footerAction: { background: "transparent" },
  },
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <ClerkProvider
      localization={frFR}
      appearance={clerkAppearance}
      signInUrl="/sign-in"
      signUpUrl="/sign-up"
      signInFallbackRedirectUrl="/account"
    >
      <html lang="fr" className={`${cormorant.variable} h-full antialiased`}>
        <body className="min-h-full flex flex-col">
          {/* Suspense : la zone « connecté / déconnecté » de Clerk est dynamique. La réserve de
              5 rem évite que la page saute quand l'en-tête apparaît. */}
          <Suspense fallback={<div className="h-20" />}>
            <SiteHeader />
          </Suspense>
          {children}
        </body>
      </html>
    </ClerkProvider>
  );
}
