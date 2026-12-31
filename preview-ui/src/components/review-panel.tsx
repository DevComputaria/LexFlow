"use client";

import pilot from "@/data/review-rc17-art6.json";
import ReviewRecordsPanel from "./review-records-panel";

export const REVIEW_RULE_ID = pilot.legacyRuleId;

function DownloadGraph() {
  function download() {
    const blob = new Blob([JSON.stringify(pilot.provenance, null, 2) + "\n"], {
      type: "application/ld+json",
    });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "rc17-art6.prov.jsonld";
    anchor.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  return <button type="button" onClick={download} className="px-3 py-2 text-xs rounded border border-[var(--border)] text-[var(--accent)]">
    Baixar PROV-O (JSON-LD)
  </button>;
}

export default function ReviewPanel() {
  return (
    <article className="space-y-5 max-w-4xl text-sm text-[var(--text-primary)]" aria-label="Revisão RC 17 artigo 6">
      <header className="flex flex-wrap justify-between items-start gap-3">
        <div>
          <p className="text-xs uppercase tracking-wider text-[var(--text-muted)]">Piloto • RC 17/2025 • Art. 6º</p>
          <h3 className="font-bold text-lg">Trilha de revisão normativa</h3>
          <p className="mt-1 text-xs text-[var(--text-muted)]">Revisão pendente • Gate estrito bloqueado • Somente leitura</p>
        </div>
        <DownloadGraph />
      </header>
      <section className="p-4 rounded-lg border border-[var(--border)] space-y-2">
        <h4 className="font-semibold">1. Fonte e versão fixadas</h4>
        <blockquote className="border-l-2 border-[var(--accent)] pl-3 leading-relaxed">{pilot.source.text}</blockquote>
        <p className="text-xs font-mono break-all">Locator: {pilot.source.locator}</p>
        <p className="text-xs font-mono break-all">SHA-256 do fragmento: {pilot.source.textSha256}</p>
        <p className="text-xs font-mono break-all">SHA-256 do snapshot: {pilot.source.snapshotSha256}</p>
        <a className="text-[var(--accent)] underline" href={pilot.source.manifestUrl} target="_blank" rel="noreferrer">Manifesto Navigator fixado</a>
        <ul className="text-xs space-y-1">
          {pilot.sources.filter(s=>s.path.endsWith("projection-lock.json")||s.path.endsWith("rc17-sbvr.yaml")).map(s=>
            <li key={s.url}><a href={s.url} target="_blank" rel="noreferrer" className="text-[var(--accent)] underline">{s.repository}</a> <code className="break-all">{s.revision}</code></li>
          )}
        </ul>
      </section>
      <section className="p-4 rounded-lg border border-[var(--border)] space-y-3">
        <h4 className="font-semibold">2. Candidatas SBVR v2</h4>
        {pilot.candidates.map(c=><div key={c.id} className="p-3 bg-[var(--bg-secondary)] rounded space-y-1">
          <a href={c.source.url} target="_blank" rel="noreferrer" className="font-mono text-xs break-all text-[var(--accent)] underline">{c.prdId}</a>
          <p><strong>Parcial • Revisão pendente</strong></p>
          <p>{c.statement}</p>
          <p className="text-xs">Condição: {c.condition.text}</p>
          <ul className="text-xs list-disc pl-4 text-[var(--text-muted)]">{c.limitations.map(l=><li key={l}>{l}</li>)}</ul>
          <p className="text-xs">Bloqueios: {c.questionRefs.join(", ")}</p>
        </div>)}
      </section>
      <section className="p-4 rounded-lg border border-[var(--border)] space-y-3">
        <h4 className="font-semibold">3. Questões bloqueantes</h4>
        {pilot.questions.map(q=><div key={q.id} className="space-y-1 p-3 bg-[var(--bg-secondary)] rounded">
          <a href={q.source.url} target="_blank" rel="noreferrer" className="font-mono text-xs text-[var(--accent)] underline">{q.id}</a>
          <p><strong>{q.question}</strong></p>
          <p className="text-xs">Impacto: {q.impact} • Pendente, sem revisor designado</p>
          <p className="text-xs">Papel de revisão: {q.reviewRole}</p>
          <ul className="text-xs list-disc pl-4">{q.alternatives.map(a=><li key={a}>{a}</li>)}</ul>
        </div>)}
      </section>
      <section className="p-4 rounded-lg border border-[var(--border)] space-y-3">
        <h4 className="font-semibold">4. Requisitos, casos declarados e evidências</h4>
        <p className="font-medium">Evidência operacional: não coletada.</p>
        <p className="text-xs text-[var(--text-muted)]">A decisão recebe um domínio previamente classificado. Estes casos declarados não determinam titularidade nem comprovam a execução do serviço.</p>
        {pilot.requirements.map(r=><div key={r.id} className="space-y-1 p-3 bg-[var(--bg-secondary)] rounded">
          <a href={r.source.url} target="_blank" rel="noreferrer" className="font-mono text-xs break-all text-[var(--accent)] underline">{r.id}</a>
          <p>{r.statement}</p>
          <p className="text-xs">{r.category} • {r.caseIds.length ? r.caseIds.length+" casos modelados diretos" : "Sem caso direto"}</p>
        </div>)}
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left"><thead><tr><th className="p-2">Cenário</th><th className="p-2">Entrada declarada</th><th className="p-2">Resultado esperado</th></tr></thead>
            <tbody>{pilot.decision.cases.map(c=><tr key={c.id} className="border-t border-[var(--border)]"><td className="p-2">{c.scenario}</td><td className="p-2">{c.input}</td><td className="p-2">{c.expected}</td></tr>)}</tbody>
          </table>
        </div>
        <a href={pilot.decision.source.url} target="_blank" rel="noreferrer" className="text-xs text-[var(--accent)] underline">Decisão PRD fixada</a>
      </section>
      <ReviewRecordsPanel />
    </article>
  );
}
