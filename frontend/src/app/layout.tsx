import type { Metadata } from "next";
import type { ReactNode } from "react";

import "@fontsource/inter/latin-400.css";
import "@fontsource/inter/latin-500.css";
import "@fontsource/inter/latin-600.css";
import "@fontsource/inter/latin-700.css";
import "@fontsource/ibm-plex-mono/latin-400.css";
import "@fontsource/ibm-plex-mono/latin-500.css";
import "./globals.css";

import { LockProvider } from "@/components/lock-state";
import { SiteHeader } from "@/components/site-header";

export const metadata: Metadata = {
  title: "AIMM",
};

// Het kader: kop met logo, hoofdmenu en Vergrendelen; elke pagina levert zelf haar <main>.
// De vergrendelstand geldt voor kop en pagina samen.
export default function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <html lang="nl">
      <body>
        <LockProvider>
          <SiteHeader />
          {children}
        </LockProvider>
      </body>
    </html>
  );
}
