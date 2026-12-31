import { existsSync, readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { load } from "js-yaml";

const moduleDir = dirname(fileURLToPath(import.meta.url));
const roots = [
  resolve(process.cwd(), "normative", "catalogs"), // container or repo root
  resolve(moduleDir, "..", "..", "..", "normative", "catalogs"), // source/dist in repo
];
const FILES = {
  "bcb-rc-16": "rc16-normative-catalog.yaml",
  "bcb-rc-17": "rc17-normative-catalog.yaml",
} as const;
type DocumentId = keyof typeof FILES;
type Clause = { id: string; candidateRuleIds: string[]; ambiguityRefs: string[] };
type Candidate = { id: string };
type Question = { id: string; fragmentRefs: string[] };
type Relation = { from: string; to: string[] };
type Catalog = {
  schemaVersion: string; status: string; reviewStatus: string; source: unknown;
  chapterInventory: unknown[]; domains: string[];
  fragmentCount: number; legacyRuleCount: number; candidateRuleCount: number; ambiguityCount: number;
  clauses: Clause[]; ruleCandidates: Candidate[]; ambiguities: Question[]; relations: Relation[];
};

const cache = new Map<DocumentId, Catalog>();

function isDocumentId(id: string): id is DocumentId {
  return Object.hasOwn(FILES, id);
}

export function getNormativeCatalog(id: string): Catalog | undefined {
  if (!isDocumentId(id)) return undefined; // Never resolve a user-supplied path.
  const existing = cache.get(id);
  if (existing) return existing;
  const path = roots.map(root => resolve(root, FILES[id])).find(existsSync);
  if (!path) throw new Error("catalog unavailable");
  const catalog = load(readFileSync(path, "utf-8")) as Catalog;
  if (catalog?.schemaVersion !== "lexflow-normative-catalog/v1" ||
      catalog.status !== "draft" || catalog.reviewStatus !== "pending" ||
      !Array.isArray(catalog.clauses) || catalog.clauses.length !== catalog.fragmentCount ||
      !Array.isArray(catalog.ruleCandidates) || catalog.ruleCandidates.length !== catalog.candidateRuleCount ||
      !Array.isArray(catalog.ambiguities) || catalog.ambiguities.length !== catalog.ambiguityCount ||
      !Array.isArray(catalog.relations)) throw new Error("invalid catalog");
  cache.set(id, catalog);
  return catalog;
}

export function listNormativeCatalogs() {
  return Object.keys(FILES).map(id => {
    const c = getNormativeCatalog(id)!;
    return { id, schemaVersion: c.schemaVersion, status: c.status, reviewStatus: c.reviewStatus,
      domains: c.domains, fragmentCount: c.fragmentCount, legacyRuleCount: c.legacyRuleCount,
      candidateRuleCount: c.candidateRuleCount, ambiguityCount: c.ambiguityCount };
  });
}

export function getNormativeFragment(id: string, fragment: string) {
  const c = getNormativeCatalog(id);
  const clause = c?.clauses.find(x => x.id === fragment);
  if (!c || !clause) return undefined;
  return { schemaVersion: c.schemaVersion, status: c.status, reviewStatus: c.reviewStatus, source: c.source,
    clause, ruleCandidates: c.ruleCandidates.filter(x => clause.candidateRuleIds.includes(x.id)),
    ambiguities: c.ambiguities.filter(x => clause.ambiguityRefs.includes(x.id)),
    relations: c.relations.filter(x => x.from === fragment || x.to.includes(fragment)) };
}
