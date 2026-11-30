import { PageMain, PageTitle } from "@/components/page";
import { PreferencesForm } from "@/components/preferences-form";

export default function PreferencesPage() {
  return (
    <PageMain>
      <PageTitle>Ma recherche</PageTitle>
      <PreferencesForm />
    </PageMain>
  );
}
