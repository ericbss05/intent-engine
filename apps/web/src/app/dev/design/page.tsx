import { notFound } from "next/navigation";

import { DesignDemo } from "@/components/dev/design-demo";

// Page de démonstration du design v5 : disponible UNIQUEMENT en développement.
// En production (NODE_ENV === "production"), la route répond 404 comme si elle n'existait pas.
export default function DesignDemoPage() {
  if (process.env.NODE_ENV === "production") notFound();
  return <DesignDemo />;
}
