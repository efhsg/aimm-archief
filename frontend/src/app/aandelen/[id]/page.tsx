import Link from "next/link";
import { SecurityDossier } from "@/components/security-dossier";

export default async function DossierPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <main><Link href="/">Aandelen</Link><h1>Aandelendossier</h1><SecurityDossier key={id} id={id} /></main>;
}
