import { PageMain, PageTitle } from "@/components/page";
import { OnboardingFlow } from "@/components/onboarding-flow";

export default function OnboardingPage() {
  return (
    <PageMain>
      <PageTitle>Avant de commencer</PageTitle>
      <OnboardingFlow />
    </PageMain>
  );
}
