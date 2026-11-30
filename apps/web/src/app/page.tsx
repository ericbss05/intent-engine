import { Suspense } from "react";

import { BackendStatus } from "@/components/backend-status";
import { PageMain } from "@/components/page";
import { SiteHeader } from "@/components/site-header";
import { Illustration } from "@/components/ui/illustration";

export default function Home() {
  return (
    <>
      <Suspense fallback={<div className="h-16" />}>
        <SiteHeader />
      </Suspense>

      <PageMain className="min-h-[calc(100dvh-4rem)] items-center justify-center gap-6 py-16 text-center sm:py-24">
        <Illustration name="bienvenue" className="mx-auto w-full max-w-sm" />
        <h1 className="text-balance text-[2.75rem] leading-[1.1] tracking-[-0.035em] sm:text-6xl">
          Trouve ta piste de <span className="marker">stage</span>.
        </h1>
        <p className="max-w-prose text-balance text-ink-soft">
          Aide à la recherche de stage et d&apos;alternance. Le service est en cours de
          construction.
        </p>
        <BackendStatus />
      </PageMain>
    </>
  );
}
