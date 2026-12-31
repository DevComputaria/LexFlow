"use client";
import review from "@/data/review-rc17-art6-records.json";

function downloadGraph() {
  const url=URL.createObjectURL(new Blob([JSON.stringify(review.provenance,null,2)+"\n"],{type:"application/ld+json"}));
  const a=document.createElement("a");a.href=url;a.download="rc17-art6-reviews.prov.jsonld";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
export default function ReviewRecordsPanel(){
  return <section className="p-4 rounded-lg border border-[var(--border)] space-y-3" aria-label="Respostas de revisão versionadas">
    <div className="flex flex-wrap gap-2 justify-between items-center">
      <h4 className="font-semibold">5. Respostas de revisão versionadas</h4>
      <button type="button" onClick={downloadGraph} className="px-3 py-2 text-xs rounded border border-[var(--border)] text-[var(--accent)]">Baixar PROV-O com revisões</button>
    </div>
    <p className="text-xs text-[var(--text-muted)]">Autor da conta GitHub observado; publicação assistida e autorizada. Competência jurídica não verificada. Gate estrito bloqueado.</p>
    {review.records.map(r=><article key={r.id} className="space-y-2 bg-[var(--bg-secondary)] rounded p-3">
      <h5 className="font-medium">{r.reviewKind==="technical-recommendation"?"Recomendação de Engenharia/Arquitetura":"Minuta para Jurídico/Compliance — pendente"}</h5>
      <a className="text-[var(--accent)] underline text-xs" href={r.source.url} target="_blank" rel="noreferrer">Issue #{r.source.issue} · comentário {r.source.commentId}</a>
      <dl className="text-xs space-y-1">
        <div><dt>Conta GitHub</dt><dd>{r.source.account.login} (ID {r.source.account.id})</dd></div>
        <div><dt>Data registrada pelo GitHub</dt><dd>{r.source.createdAt}</dd></div>
        <div><dt>SHA-256 do corpo</dt><dd className="font-mono break-all">{r.source.bodySha256}</dd></div>
        <div><dt>Estado</dt><dd>Sem aprovação jurídica · Sem evidência operacional</dd></div>
      </dl>
      {r.form.questions && <ul className="text-xs list-disc pl-4">{r.form.questions.map(q=><li key={q.id}>{q.id}: alternativa {q.alternative} — {q.interpretation}</li>)}</ul>}
      {r.form.answers && <ul className="space-y-1 text-xs">{r.form.answers.map(q=><li key={q.questionId} className="border-t border-[var(--border)] pt-1"><strong>{q.questionId}: {q.conclusion}</strong><p className="text-[var(--text-muted)]">{q.openPoints.join("; ")}</p></li>)}</ul>}
    </article>)}
    <p className="text-xs text-[var(--text-muted)]">Os registros vinculam identidade, versão, resposta e origem; não encerram as questões bloqueantes.</p>
  </section>;
}
