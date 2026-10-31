import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";

export default defineConfig([
  ...nextVitals,
  ...nextTs,
  // src/generated/ komt uit scripts/api-types.sh en wordt niet met de hand bewerkt.
  globalIgnores([".next/**", "next-env.d.ts", "src/generated/**"]),
]);
