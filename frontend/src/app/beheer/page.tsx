import { BackupsView } from "@/components/backups-view";
import { DecisionProfileCard } from "@/components/decision-profile";
import { PromptsCard } from "@/components/prompts-card";

export default function AdminPage() {
  return (
    <main className="container">
      <BackupsView />
      <DecisionProfileCard />
      <PromptsCard />
    </main>
  );
}
