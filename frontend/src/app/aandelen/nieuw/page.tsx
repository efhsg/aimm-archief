import Link from "next/link";
import { SecurityCreate } from "@/components/security-create";

export default function NewSecurityPage() {
  return <main className="container narrow">
    <nav aria-label="Kruimelpad" className="breadcrumb"><ol><li><Link href="/">Aandelen</Link></li>
      <li aria-current="page">Aandeel aanmaken</li></ol></nav>
    <div className="page-head"><h1>Aandeel aanmaken</h1></div>
    <SecurityCreate />
  </main>;
}
