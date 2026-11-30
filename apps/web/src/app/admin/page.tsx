import { PageMain, PageTitle } from "@/components/page";
import { AdminPanel } from "@/components/admin-panel";

export default function AdminPage() {
  return (
    <PageMain>
      <PageTitle>Administration</PageTitle>
      <AdminPanel />
    </PageMain>
  );
}
