import { SecuritiesView } from "@/components/securities-view";

type Search = Record<string, string | string[] | undefined>;

// `?verwijderd=<naam>`: het dossier is net verwijderd; de lijst toont dat als statusregel.
export default async function HomePage({ searchParams }: { searchParams: Promise<Search> }) {
  const { verwijderd } = await searchParams;
  return (
    <main className="container">
      <SecuritiesView deleted={typeof verwijderd === "string" ? verwijderd : null} />
    </main>
  );
}
