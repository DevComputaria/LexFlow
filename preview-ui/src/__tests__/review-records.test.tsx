import {describe,it,expect} from "vitest";
import {render,screen} from "@testing-library/react";
import {createRequire} from "node:module";
import {readFileSync} from "node:fs";
import {resolve} from "node:path";
import ReviewRecordsPanel from "@/components/review-records-panel";
import review from "@/data/review-rc17-art6-records.json";
import pilot from "@/data/review-rc17-art6.json";
const require=createRequire(import.meta.url);
const {build,validate,parseReceipt,anchors}=require("../../scripts/build-review-records.cjs");

describe("REG-10 review records",()=>{
  it("renders account and both distinct review statuses, no legal approval",()=>{
    render(<ReviewRecordsPanel/>);
    expect(screen.getByText("Recomendação de Engenharia/Arquitetura")).toBeDefined();
    expect(screen.getByText("Minuta para Jurídico/Compliance — pendente")).toBeDefined();
    expect(screen.getAllByText("marcialwushu (ID 16365313)")).toHaveLength(2);
    expect(screen.getByText("A03.2: inconclusivo")).toBeDefined();
    expect(screen.getByText("A04.1: inconclusivo")).toBeDefined();
    expect(screen.getByText("A03.1: condicional")).toBeDefined();
    expect(screen.getAllByText("Sem aprovação jurídica · Sem evidência operacional")).toHaveLength(2);
    expect(screen.getByRole("button",{name:"Baixar PROV-O com revisões"})).toBeDefined();
  });
  it("regenerates exact revisioned records from archived public receipts",()=>{
    expect(build()).toEqual(review);
    expect(review.records.map(r=>r.source.commentId)).toEqual([8262365187,8262589564]);
  });
  it.each(["body","author","updatedAt","issue"])("rejects tampered immutable receipt %s",(key)=>{
    const record=review.records[0];
    const bytes=readFileSync(resolve("..",record.source.receiptPath));
    expect(parseReceipt(bytes,anchors[0]).source.bodySha256).toBe(record.source.bodySha256);
    const m=JSON.parse(bytes.toString());m[key]="tampered";
    expect(()=>parseReceipt(Buffer.from(JSON.stringify(m)),anchors[0])).toThrow();
  });
  it.each([
    ["legal promotion",(d:any)=>d.records[1].legalApproval="approved"],
    ["competence claim",(d:any)=>d.records[1].competence="verified"],
    ["stale revision",(d:any)=>d.records[0].form.sourceRevision="a".repeat(40)],
    ["false evidence",(d:any)=>d.records[0].operationalEvidence="passed"],
    ["false strict pass",(d:any)=>d.strictGate="passed"],
    ["inconclusive relabelled",(d:any)=>d.records[1].form.answers[1].conclusion="admitido"],
    ["removed provenance",(d:any)=>d.provenance["@graph"].pop()]
  ])("rejects %s",(name,mutate)=>{
    const copy=structuredClone(review);(mutate as (d:any)=>void)(copy);
    expect(()=>validate(copy,pilot)).toThrow();
  });
});
