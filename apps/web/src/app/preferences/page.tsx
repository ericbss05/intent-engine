import { PageMain, PageTitle } from "@/components/page";
import { PreferencesForm } from "@/components/preferences-form";

export default function PreferencesPage() {
  return (
    <PageMain wide>
      <PageTitle>Ma recherche</PageTitle>
      <PreferencesForm />
    </PageMain>
  );
}
