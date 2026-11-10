import Link from "next/link";
import { SecurityDossier } from "@/components/security-dossier";

type Search = Record<string, string | string[] | undefined>;

// `?document=<id>&positie=<n>` opent de leesweergave op die pagina of passage.
function opened(search: Search): { documentId: string; position: number } | null {
  const { document, positie } = search;
  const position = Number(positie);
  if (typeof document !== "string" || !Number.isInteger(position) || position < 1) return null;
  return { documentId: document, position };
}

export default async function DossierPage({ params, searchParams }: {
  params: Promise<{ id: string }>; searchParams: Promise<Search>;
}) {
  const { id } = await params;
  return <main><Link href="/">Aandelen</Link><h1>Aandelendossier</h1>
    <SecurityDossier key={id} id={id} open={opened(await searchParams)} /></main>;
}
