import {describe,it,expect} from "vitest";
import request from "supertest";
import express from "express";
import router from "../taxonomia.js";
const app=express();app.use("/api/taxonomia",router);
describe("draft SBVR exchange API",()=>{
 it("lists both semantic models without approval",async()=>{
  const r=await request(app).get("/api/taxonomia/sbvr");
  expect(r.status).toBe(200);
  expect(r.body.modelos.map((x:any)=>[x.counts.candidates,x.status])).toEqual([[165,"draft"],[35,"draft"]]);
 });
 it("returns a draft blocked candidate with scoped source",async()=>{
  const r=await request(app).get("/api/taxonomia/sbvr/bcb-rc-16/RC16-art-4-par-2-base");
  expect(r.status).toBe(200);expect(r.body.formulation.modality).toBe("obligation");
  expect(r.body.formulation.promotion).toBe("blocked");expect(r.body.formulation.reviewStatus).toBe("pending");
  expect(r.body.formulation.scd.demand.action).not.toBe("cumprimento_da_regra");
 });
 it("unknown models and candidates return 404",async()=>{
  expect((await request(app).get("/api/taxonomia/sbvr/not-found")).status).toBe(404);
  expect((await request(app).get("/api/taxonomia/sbvr/bcb-rc-17/not-found")).status).toBe(404);
 });
});
describe("REG-11 additive semantic catalog selection",()=>{
 it("keeps legacy and REG11 independent",async()=>{
  const old=await request(app).get("/api/taxonomia/sbvr");
  const revised=await request(app).get("/api/taxonomia/sbvr?version=reg11");
  expect(old.status).toBe(200);expect(revised.status).toBe(200);
  expect(old.body.modelos.map((x:any)=>x.counts.typedFormulations)).toEqual([138,34]);
  expect(revised.body.modelos.map((x:any)=>[x.counts.typedFormulations,x.counts.reviewRequired,x.catalogVersion])).toEqual([[162,3,"reg11"],[35,0,"reg11"]]);
 });
 it("queries pilot and remaining candidates without fake approval",async()=>{
  const route="/api/taxonomia/sbvr/bcb-rc-17/RC17-art-8-caput-base";
  const old=await request(app).get(route);
  const revised=await request(app).get(route+"?version=reg11");
  expect(old.body.formulation.formula).toBeNull();
  expect(revised.status).toBe(200);expect(revised.body.formulation.formalizationStatus).toBe("partial");
  expect(revised.body.formulation.formula).toBeTruthy();expect(revised.body.formulation.promotion).toBe("blocked");
  expect(revised.body.formulation.ambiguityRefs).toContain("RC17-A-11");
  const remaining=await request(app).get("/api/taxonomia/sbvr/bcb-rc-16/RC16-art-2-caput-base?version=reg11");
  expect(remaining.body.formulation.formula).toBeNull();expect(remaining.body.formulation.formalizationStatus).toBe("review-required");
 });
 it("rejects unknown/ambiguous version and missing candidate",async()=>{
  expect((await request(app).get("/api/taxonomia/sbvr?version=../reg04")).status).toBe(400);
  expect((await request(app).get("/api/taxonomia/sbvr?version=reg04&version=reg11")).status).toBe(400);
  expect((await request(app).get("/api/taxonomia/sbvr/bcb-rc-17/not-found?version=reg11")).status).toBe(404);
 });
});
describe("REG-12 audited partial revision",()=>{
 it("is opt-in and retains REG11 and REG04",async()=>{
  const old=await request(app).get("/api/taxonomia/sbvr?version=reg11");
  const next=await request(app).get("/api/taxonomia/sbvr?version=reg12");
  expect(old.status).toBe(200);expect(next.status).toBe(200);
  expect(next.body.modelos.map((x:any)=>[x.counts.typedFormulations,x.counts.reviewRequired,x.catalogVersion])).toEqual([[162,3,"reg12"],[35,0,"reg12"]]);
  expect(old.body.modelos.map((x:any)=>x.counts.partial)).toEqual([126,33]);
 });
 it("retains every RC17 art 6 review target and pending questions",async()=>{
  const path="/api/taxonomia/sbvr/bcb-rc-17";
  const orig=await request(app).get(path+"?version=reg11");
  const next=await request(app).get(path+"?version=reg12");
  expect(next.status).toBe(200);
  expect(next.body.formulations.filter((f:any)=>f.sourceFragment==="art-6-caput")).toEqual(orig.body.formulations.filter((f:any)=>f.sourceFragment==="art-6-caput"));
  expect(next.body.ambiguities).toEqual(orig.body.ambiguities);
  expect(next.body.formulations.every((f:any)=>f.reviewStatus==="pending"&&f.promotion==="blocked")).toBe(true);
 });
});
