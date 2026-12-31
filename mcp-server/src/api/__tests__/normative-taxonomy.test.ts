import { describe, it, expect } from "vitest";
import express from "express";
import request from "supertest";
import router from "../taxonomia.js";

const app = express();
app.use("/api/taxonomia", router);

describe("draft normative taxonomy API", () => {
  it("lists both catalogs and exact inventory", async () => {
    const res = await request(app).get("/api/taxonomia/normativa");
    expect(res.status).toBe(200);
    expect(res.body.catalogos.map((x: any) => [x.fragmentCount, x.legacyRuleCount, x.status])).toEqual([[173,81,"draft"],[47,36,"draft"]]);
  });
  it("loads RC17 catalog with all ambiguous points", async () => {
    const res = await request(app).get("/api/taxonomia/normativa/bcb-rc-17");
    expect(res.status).toBe(200);
    expect(res.body.clauses).toHaveLength(47);
    expect(res.body.ambiguities).toHaveLength(13);
    expect(res.body.reviewStatus).toBe("pending");
  });
  it("preserves distinct contractual inclusion and embedded prohibition", async () => {
    const res = await request(app).get("/api/taxonomia/normativa/bcb-rc-16/art-8-inc-XI");
    expect(res.status).toBe(200);
    expect(res.body.clause.classification).toBe("contract-content");
    expect(res.body.ruleCandidates.map((r: any) => r.modality)).toEqual(["obligation","prohibition"]);
    expect(res.body.ruleCandidates[1].scope).toBe("embedded-contract-term");
  });
  it("returns conditions plus pending ambiguity without an independent prohibition", async () => {
    const res = await request(app).get("/api/taxonomia/normativa/bcb-rc-17/art-8-inc-I");
    expect(res.status).toBe(200);
    expect(res.body.clause.classification).toBe("condition");
    expect(res.body.ruleCandidates).toEqual([]);
    expect(res.body.ambiguities.some((q: any) => q.id === "RC17-A-11" && q.blockingReview)).toBe(true);
  });
  it("rejects unknown catalog and fragment", async () => {
    expect((await request(app).get("/api/taxonomia/normativa/unknown")).status).toBe(404);
    expect((await request(app).get("/api/taxonomia/normativa/bcb-rc-16/art-999-caput")).status).toBe(404);
  });
});
