import Link from "next/link";
import { SecurityCreate } from "@/components/security-create";

export default function NewSecurityPage() {
  return <main><Link href="/">Aandelen</Link><h1>Aandeel aanmaken</h1><SecurityCreate /></main>;
}
