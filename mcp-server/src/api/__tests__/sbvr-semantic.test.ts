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
