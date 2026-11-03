import { SecuritiesView } from "@/components/securities-view";

export default function HomePage() {
  return (
    <main>
      <h1>AIMM</h1>
      <p className="muted">Aandelen en hun identiteit.</p>
      <SecuritiesView />
    </main>
  );
}
