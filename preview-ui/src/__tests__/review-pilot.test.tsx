import { describe,it,expect } from "vitest";
import { render,screen,fireEvent } from "@testing-library/react";
import { createRequire } from "node:module";
import MainPanel from "@/components/main-panel";
import pilot from "@/data/review-rc17-art6.json";
import type { RegraDetalhada } from "@/types";
const require=createRequire(import.meta.url);
const { validate,provenance }=require("../../scripts/build-review-pilot.cjs");
const rule = {
  id: "bcb-rc-17-r12", artigo: "Art. 6º", regra_sbvr: "Domínio próprio",
  modalidade: "obrigado", texto_original: "Texto original",
  keywords: [], vocabulario_conceitos: [], ambiguidades_relacionadas: [],
  documento:{id:"bcb-rc-17",titulo:"RC17",versao:"1.0",data_vigencia:"",ementa:""},
} as unknown as RegraDetalhada;
describe("REG-09 review pilot",()=>{
  it("shows the exact source, all partial candidates, blocking questions, testing gaps and export from the legacy detail",()=>{
    const {rerender}=render(<MainPanel regra={rule} documentosCompletos={[]} carregando={false}/>);
    expect(screen.getByRole("button",{name:"Fonte"})).toBeDefined();
    fireEvent.click(screen.getByRole("button",{name:"Revisão"}));
    expect(screen.getByText(pilot.source.text)).toBeDefined();
    expect(screen.getAllByText("Parcial • Revisão pendente")).toHaveLength(3);
    for(const q of pilot.questions)expect(screen.getByText(q.id)).toBeDefined();
    expect(screen.getAllByText("constraint • Sem caso direto")).toHaveLength(2);
    expect(screen.getByText("Evidência operacional: não coletada.")).toBeDefined();
    expect(screen.getByRole("button",{name:"Baixar PROV-O (JSON-LD)"})).toBeDefined();
    expect(screen.getByText("REVISAR_EVIDENCIA")).toBeDefined();
    rerender(<MainPanel regra={{...rule,id:"bcb-rc-17-r13"}} documentosCompletos={[]} carregando={false}/>);
    expect(screen.queryByRole("button",{name:"Revisão"})).toBeNull();
    expect(screen.getByText("Texto Original")).toBeDefined();
  });
  it("verifies every PROV reference and deterministically reconstructs graph",()=>{
    validate(pilot);
    const {provenance:graph,...payload}=pilot;
    expect(graph).toEqual(provenance(payload));
    expect(graph["@graph"].filter(n=>n["@type"]==="prov:Activity")).toHaveLength(1);
    expect(graph["@graph"].filter(n=>n["@type"]==="prov:SoftwareAgent")).toHaveLength(1);
    expect(graph["@graph"].some(n=>"prov:wasGeneratedBy" in n)).toBe(true);
  });
  it.each([
    ["missing candidate",(d:any)=>d.candidates.pop()],
    ["tampered fragment",(d:any)=>d.source.text+="alterado"],
    ["false evidence",(d:any)=>d.operationalEvidence="passed"],
    ["closed question",(d:any)=>d.questions[0].blocking=false],
    ["fake constraint cover",(d:any)=>d.requirements[1].caseIds=["CASE-RC17-R12-01"]],
    ["forged provenance",(d:any)=>d.provenance["@graph"].pop()],
    ["missing source pin",(d:any)=>d.sources.shift()]
  ])("rejects %s",(label,mutate)=>{
    const d=structuredClone(pilot);
    (mutate as (d:any)=>void)(d);
    expect(()=>validate(d)).toThrow();
  });
});
