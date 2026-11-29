import { ClerkProvider } from "@clerk/nextjs";
import { frFR } from "@clerk/localizations";
import type { Metadata } from "next";
import { Suspense } from "react";
import { Inter } from "next/font/google";
import { SiteHeader } from "@/components/site-header";
import "./globals.css";

// Inter est la seule police de la charte (DESIGN.md §4). L'axe « opsz » (optical size) adapte
// le dessin des lettres à leur taille : plus fin pour les grands titres, plus ouvert pour le texte.
// Variable nommée --font-inter (et non --font-sans) pour ne pas entrer en conflit avec le nom
// --font-sans de Tailwind, qui contient la pile complète (voir globals.css).
const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
  axes: ["opsz"],
});

export const metadata: Metadata = {
  title: "Piste",
  description: "Aide à la recherche de stage et d'alternance",
};

// Apparence des composants Clerk (connexion, inscription, menu du compte) alignée sur la charte :
// encre pour l'action principale, contour de champ #8F8981, aucune ombre, rayon de 8 px.
const clerkAppearance = {
  variables: {
    colorPrimary: "#141414",
    colorPrimaryForeground: "#ffffff",
    colorForeground: "#141414",
    colorMutedForeground: "#6b665f",
    colorBackground: "#ffffff",
    colorInput: "#ffffff",
    colorInputForeground: "#141414",
    colorBorder: "#8f8981",
    colorDanger: "#b3261e",
    colorSuccess: "#1f7a4d",
    colorRing: "#141414",
    colorShadow: "transparent",
    borderRadius: "0.5rem",
    fontFamily: "inherit",
  },
  elements: {
    cardBox: { boxShadow: "none", border: "none" },
    card: { boxShadow: "none", border: "none", backgroundImage: "none" },
    // Clerk met par défaut un dégradé et une ombre sur ses boutons et champs : la charte les interdit.
    formButtonPrimary: {
      backgroundImage: "none !important",
      boxShadow: "none !important",
      "&::after": { display: "none" },
    },
    socialButtonsBlockButton: {
      boxShadow: "none !important",
      border: "1px solid #8f8981 !important",
    },
    formFieldInput: { boxShadow: "none !important", border: "1px solid #8f8981 !important" },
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
      <html lang="fr" className={`${inter.variable} h-full antialiased`}>
        <body className="min-h-full flex flex-col">
          {/* L'en-tête lit la session (donnée dynamique) : avec cacheComponents, elle doit être
              dans un Suspense, sinon Next.js ne peut pas pré-rendre le reste de la page. */}
          <Suspense fallback={<div className="h-16" />}>
            <SiteHeader />
          </Suspense>
          {children}
        </body>
      </html>
    </ClerkProvider>
  );
}
