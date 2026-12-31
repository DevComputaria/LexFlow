#!/usr/bin/env python3
"""REG-12: audited, additive review of REG-11 partial formulations."""
from __future__ import annotations
import argparse
import copy
import json
from collections import Counter
from pathlib import Path

from jsonschema import Draft202012Validator
import build_reg11_semantics as reg11
import build_sbvr_semantics as base

ROOT=base.ROOT
SEM=ROOT/"semantic"
INPUT=SEM/"reg12"
OUTPUT=SEM/"catalogs"/"reg12"
REVISION="8129ac2fece8fe04e83133f8525bfbf56719f734"
PINS={16:"e9b36f64e8340bff103d83d31f5fcad48cb8f726504d562afada8363c8a00d6a",
      17:"908f5a9ab8dafb58895e64c17a33ecd4128f191ec5d886a9755d5a1df3644d46"}
LOCK_PIN="ce7776a9ffc1d566c524cae711764260daf6c46b8355af72f8af54ff5c5bb180"
EXPECTED={16:126,17:33}
CATEGORY={"profile-expressivity","external-norm","human-interpretation","scope","exception","temporal","evidence","technical-detail","composition","vocabulary"}
DISPOSITIONS={"retain-partial","improve-partial","structured-draft"}
AUDIT_KEYS={"candidateId","statusBefore","disposition","reason","sourceFragmentIds","limitationCategories","resolvedLimitations","remainingLimitations"}

def require(condition,message):
    if not condition:raise ValueError(message)

def read_yaml(path):return base.jsonable(reg11.read_yaml(path))
def sha(raw):return base.digest(raw)
def serial(value):return json.dumps(value,ensure_ascii=False,indent=2)+"\n"
def texts(v):return isinstance(v,list) and all(isinstance(x,str) and x.strip() for x in v)

def build(n,delta_path=None,audit_path=None):
    baseline_path=SEM/"catalogs"/"reg11"/f"rc{n}-sbvr.yaml"
    historical=read_yaml(baseline_path)
    require(sha(baseline_path.read_bytes())==PINS[n],"REG-11 baseline hash changed")
    require(sha((SEM/"reg11"/"revision-lock.json").read_bytes())==LOCK_PIN,"REG-11 lock hash changed")
    require(reg11.build(n)[0]==historical,"REG-11 generator differs")
    norm_path=ROOT/historical["source"]["catalogPath"]
    require(sha(norm_path.read_bytes())==historical["source"]["catalogSha256"],"Normative source changed")
    norm=read_yaml(norm_path)
    clauses={c["id"]:c for c in norm["clauses"]}
    candidates={c["id"]:c for c in norm["ruleCandidates"]}
    old={r["candidateId"]:r for r in historical["formulations"]}
    partial={k for k,r in old.items() if r["formalizationStatus"]=="partial"}
    require(len(partial)==EXPECTED[n],"Partial inventory changed")
    delta_path=delta_path or INPUT/f"rc{n}-delta.yaml"
    audit_path=audit_path or INPUT/f"rc{n}-review.json"
    delta=read_yaml(delta_path)
    audit=json.loads(audit_path.read_text(encoding="utf8"))
    require(set(delta)=={"concepts","factTypes","formulations"},"Invalid delta fields")
    require(isinstance(audit,list) and all(set(x)==AUDIT_KEYS for x in audit),"Invalid audit fields")
    by={r["candidateId"]:r for r in audit}
    require(len(by)==len(audit) and set(by)==partial,"Audit must cover each REG11 partial exactly once")
    require(set(delta["formulations"])<=partial,"Cannot rewrite non-partial baseline rows")
    # REG-10 ReviewRecord binds art.6 source rule digests. Leave every candidate
    # from that fragment byte-identical, including its review metadata.
    protected={k for k,v in old.items() if n==17 and v["sourceFragment"]=="art-6-caput"}
    require(not set(delta["formulations"]) & protected,"REG10 review target cannot change silently")
    current=copy.deepcopy(historical)
    vocab=current["vocabulary"]
    concepts=vocab["typedConcepts"];facts=vocab["typedFactTypes"]
    require(not set(concepts)&set(delta["concepts"]),"Existing concept overwritten")
    require(not set(facts)&set(delta["factTypes"]),"Existing fact overwritten")
    concepts.update(copy.deepcopy(delta["concepts"]))
    facts.update(copy.deepcopy(delta["factTypes"]))
    for k,c in concepts.items():
        require(set(c)=={"designation","definition"} and all(isinstance(v,str) and v.strip() for v in c.values()),"Invalid concept "+k)
    for k,f in facts.items():
        require(set(f)=={"reading","roles"} and isinstance(f["reading"],str) and f["reading"].strip() and isinstance(f["roles"],dict) and f["roles"],"Invalid fact "+k)
        require(all(v in concepts for v in f["roles"].values()) and not base.PLACEHOLDER.search(f["reading"]),"Invalid fact roles or generic predicate "+k)
    changes=[];chapter_counts={};category_counts=Counter();dispositions=Counter()
    for row in current["formulations"]:
        cid=row["candidateId"]
        if cid not in partial:continue
        a=by[cid];before=old[cid]
        require(a["statusBefore"]=="partial" and a["disposition"] in DISPOSITIONS,"Invalid disposition "+cid)
        require(isinstance(a["reason"],str) and a["reason"].strip(),"Missing source-specific review reason "+cid)
        refs=a["sourceFragmentIds"]
        require(texts(refs) and len(refs)==len(set(refs)) and row["sourceFragment"] in refs and all(r in clauses for r in refs),"Invalid audit locator "+cid)
        cats=a["limitationCategories"]
        require(texts(cats) and set(cats)<=CATEGORY and len(cats)==len(set(cats)),"Invalid limitation categories "+cid)
        resolved=a["resolvedLimitations"];remaining=a["remainingLimitations"]
        require(texts(resolved) and texts(remaining),"Invalid limitation list "+cid)
        disposition=a["disposition"];f=delta["formulations"].get(cid)
        require((f is None)==(disposition=="retain-partial"),"Delta and audit disagree "+cid)
        if f is None:
            require(not resolved and remaining==before["limitations"] and bool(cats),"Retained review changed limitations or lacks categories "+cid)
        else:
            require(f!=before["formula"],"No-op delta "+cid)
            require(bool(resolved) and remaining==f["limitations"],"Resolved/remaining mismatch "+cid)
            expected="structured-draft" if disposition=="structured-draft" else "partial"
            require(f["completeness"]==expected,"Disposition/formalization mismatch "+cid)
            if expected=="structured-draft":
                require(not row["ambiguityRefs"] and row["granularity"]=="leaf-candidate" and not remaining and not cats,"Structured draft with unresolved limits "+cid)
            else:require(bool(remaining) and bool(cats),"Partial needs residual limitation "+cid)
            row["formula"]=copy.deepcopy(f);row["limitations"]=copy.deepcopy(remaining);row["formalizationStatus"]=expected
            changes.append({"candidateId":cid,"before":"partial","after":expected})
        category_counts.update(cats);dispositions[disposition]+=1
        clause=clauses[row["sourceFragment"]]
        chapter=(clause.get("chapter") or {}).get("id","sem-capitulo")
        chapter_counts.setdefault(chapter,Counter())[disposition]+=1
        # Source-only evidence: hashes identify normative text, not review authority.
        require(row["reviewStatus"]=="pending" and row["promotion"]=="blocked","Promotion attempted "+cid)
    for row in current["formulations"]:
        f=row["formula"]
        if f:base.check_formula(f,concepts,facts,candidates[row["candidateId"]],clauses)
    for k in ("structuredDraft","partial","reviewRequired","typedFormulations"):
        if k=="typedFormulations":current["counts"][k]=sum(bool(r["formula"]) for r in current["formulations"])
        else:
            status={"structuredDraft":"structured-draft","partial":"partial","reviewRequired":"review-required"}[k]
            current["counts"][k]=sum(r["formalizationStatus"]==status for r in current["formulations"])
    # Verify the only fields changed from the previous source revision.
    for row in current["formulations"]:
        cid=row["candidateId"];before=old[cid]
        if cid not in delta["formulations"]:require(row==before,"Unreviewed row changed "+cid)
        else:require(all(row[k]==before[k] for k in before if k not in {"formula","limitations","formalizationStatus"}),"Source or scope changed "+cid)
    require(current["counts"]["typedFormulations"]==historical["counts"]["typedFormulations"],"Typed count changed")
    require(current["counts"]["reviewRequired"]==historical["counts"]["reviewRequired"],"Unformalized count changed")
    Draft202012Validator(json.loads((SEM/"sbvr-profile.schema.json").read_text())).validate(current)
    meta={"resolution":n,"baselineCommit":REVISION,"baselinePath":str(baseline_path.relative_to(ROOT)),
          "baselineSha256":PINS[n],"baselineLockPath":"semantic/reg11/revision-lock.json","baselineLockSha256":LOCK_PIN,
          "deltaPath":str(delta_path.relative_to(ROOT)) if delta_path.is_relative_to(ROOT) else str(delta_path),
          "deltaSha256":sha(delta_path.read_bytes()),"auditPath":str(audit_path.relative_to(ROOT)) if audit_path.is_relative_to(ROOT) else str(audit_path),
          "auditSha256":sha(audit_path.read_bytes()),"catalogPath":f"semantic/catalogs/reg12/rc{n}-sbvr.yaml",
          "catalogSha256":sha(base.dump(current).encode()),"reviewed":len(audit),
          "dispositions":dict(sorted(dispositions.items())),"limitationCategories":dict(sorted(category_counts.items())),
          "chapters":{k:dict(sorted(v.items())) for k,v in sorted(chapter_counts.items())},"changes":changes,
          "counts":current["counts"],"reviewStatus":"pending","promotion":"blocked"}
    return current,meta

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--check",action="store_true");a=p.parse_args()
    results=[build(n) for n in (16,17)]
    manifest={"schemaVersion":"lexflow-partial-review/v1","revision":"reg12","scope":"technical review of draft semantic subset; no legal approval or automatic compliance","resolutions":[x[1] for x in results]}
    for model,m in results:
        path=ROOT/m["catalogPath"];content=base.dump(model)
        if a.check:require(path.read_text(encoding="utf8")==content,"Stale catalog "+str(path))
        else:path.parent.mkdir(parents=True,exist_ok=True);path.write_text(content,encoding="utf8")
        print(f"RC{m['resolution']}: "+json.dumps(m["dispositions"])+" / "+json.dumps(m["counts"]))
    path=INPUT/"revision-lock.json";content=serial(manifest)
    if a.check:require(path.read_text(encoding="utf8")==content,"Stale REG12 lock")
    else:path.write_text(content,encoding="utf8")

if __name__=="__main__":main()
