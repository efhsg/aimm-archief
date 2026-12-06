import { SecurityDossier } from "@/components/security-dossier";

type Search = Record<string, string | string[] | undefined>;

// `?document=<id>&positie=<n>` opent de leesweergave op die pagina of passage.
function opened(search: Search): { documentId: string; position: number; snapshotId?: string } | null {
  const { document, positie, snapshot } = search;
  const position = Number(positie);
  if (typeof document !== "string" || !Number.isInteger(position) || position < 1) return null;
  return { documentId: document, position, snapshotId: typeof snapshot === "string" ? snapshot : undefined };
}

export default async function DossierPage({ params, searchParams }: {
  params: Promise<{ id: string }>; searchParams: Promise<Search>;
}) {
  const { id } = await params;
  const search = await searchParams;
  return <main className="container">
    <SecurityDossier key={id} id={id} open={opened(search)} startSetup={search.inrichten === "start"} /></main>;
}
