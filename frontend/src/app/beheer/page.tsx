import Link from "next/link";

import { BackupsView } from "@/components/backups-view";

export default function AdminPage() {
  return (
    <main>
      <h1>Beheer</h1>
      <p>
        <Link href="/">Naar de aandelen</Link>
      </p>
      <BackupsView />
    </main>
  );
}
