"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { Logo } from "@/components/ui";

const MENU = [
  { href: "/", label: "Aandelen" },
  { href: "/aandelen/nieuw", label: "Nieuw aandeel" },
  { href: "/beheer", label: "Beheer" },
] as const;

export function SiteHeader() {
  const pathname = usePathname();
  return (
    <header className="site-header">
      <div className="container">
        <Link href="/" className="brand-mark">
          <Logo />
          <span>
            <strong>AIMM</strong>
            <span>Aandelendossier en analyse</span>
          </span>
        </Link>
        <nav className="main-nav" aria-label="Hoofdmenu">
          <ul>
            {MENU.map((item) => (
              <li key={item.href}>
                <Link href={item.href} aria-current={pathname === item.href ? "page" : undefined}>
                  {item.label}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
      </div>
    </header>
  );
}
