"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";

import { useLock } from "@/components/lock-state";
import { Logo } from "@/components/ui";
import { errorMessage, isUnauthorized, lock } from "@/lib/api-client";

// Aandelen omvat elke pagina onder /aandelen/: het dossier en Nieuw aandeel.
const MENU = [
  { href: "/", label: "Aandelen", active: (path: string) => path === "/" || path.startsWith("/aandelen/") },
  { href: "/beheer", label: "Beheer", active: (path: string) => path === "/beheer" },
] as const;

function LockIcon() {
  return (
    <svg className="lock-icon" viewBox="0 0 24 24" width={20} height={20} aria-hidden="true" focusable="false">
      <rect x="5" y="11" width="14" height="10" rx="2" />
      <path d="M8 11V7a4 4 0 0 1 8 0v4" />
    </svg>
  );
}

// Vóór het ontgrendelen toont de kop alleen het logo.
export function SiteHeader() {
  const pathname = usePathname();
  const { locked, lockOut } = useLock();
  const [failure, setFailure] = useState<string | null>(null);

  function lockNow() {
    setFailure(null);
    lock(new AbortController().signal).then(lockOut, (error: unknown) => {
      if (isUnauthorized(error)) lockOut();
      else setFailure(errorMessage(error));
    });
  }

  return (
    <>
      <header className="site-header">
        <div className="container">
          <Link href="/" className="brand-mark">
            <Logo />
            <strong>AIMM</strong>
          </Link>
          {!locked && <>
            <nav className="main-nav" aria-label="Hoofdmenu">
              <ul>
                {MENU.map((item) => (
                  <li key={item.href}>
                    <Link href={item.href} aria-current={item.active(pathname) ? "page" : undefined}>
                      {item.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </nav>
            <button type="button" className="lock-button" onClick={lockNow}>
              <LockIcon />
              <span className="lock-label">Vergrendelen</span>
            </button>
          </>}
        </div>
      </header>
      {failure && !locked && (
        <div className="container header-alert">
          <p role="alert">Vergrendelen mislukt: {failure}</p>
        </div>
      )}
    </>
  );
}
