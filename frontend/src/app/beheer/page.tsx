import { BackupsView } from "@/components/backups-view";
import { DecisionProfileCard } from "@/components/decision-profile";

export default function AdminPage() {
  return (
    <main className="container">
      <BackupsView />
      <DecisionProfileCard />
    </main>
  );
}
