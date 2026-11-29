import { BackendStatus } from "@/components/backend-status";
import { PageMain } from "@/components/page";
import { Illustration } from "@/components/ui/illustration";

export default function Home() {
  return (
    <PageMain className="justify-center py-16">
      <Illustration name="bienvenue" className="max-w-sm" />
      <h1 className="text-[2.75rem] leading-[1.1] tracking-[-0.035em] sm:text-6xl">
        Trouve ta piste de <span className="marker">stage</span>.
      </h1>
      <p className="text-ink-soft">
        Aide à la recherche de stage et d&apos;alternance. Le service est en cours de construction.
      </p>
      <BackendStatus />
    </PageMain>
  );
}
