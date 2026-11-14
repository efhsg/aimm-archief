"use client";

import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";

type LockState = {
  // Vergrendeld: na een 401 of na Vergrendelen, tot een geslaagd ontgrendelen.
  locked: boolean;
  lockOut: () => void;
  unlocked: () => void;
};

const LockContext = createContext<LockState | null>(null);

// Eén vergrendelstand voor kop en pagina. Een pagina meldt een 401 met `lockOut` en toont
// zelf het ontgrendelscherm; de kop verbergt dan het menu. De stand staat in de layout,
// zodat hij een paginawissel overleeft en de pagina gekoppeld blijft.
export function LockProvider({ children }: { children: ReactNode }) {
  const [locked, setLocked] = useState(false);
  const lockOut = useCallback(() => setLocked(true), []);
  const unlocked = useCallback(() => setLocked(false), []);
  const value = useMemo(() => ({ locked, lockOut, unlocked }), [locked, lockOut, unlocked]);
  return <LockContext value={value}>{children}</LockContext>;
}

export function useLock(): LockState {
  const value = useContext(LockContext);
  if (!value) throw new Error("useLock buiten LockProvider");
  return value;
}
