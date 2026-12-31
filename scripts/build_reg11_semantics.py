#!/usr/bin/env python3
"""REG-11: additive, source-pinned semantic revision, never rewrite REG-04."""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
import tempfile
from pathlib import Path
import yaml
from jsonschema import Draft202012Validator
import build_sbvr_semantics as base

ROOT=base.ROOT
SEM=ROOT/"semantic"
INPUT=SEM/"reg11"
OUTPUT=SEM/"catalogs"/"reg11"
PINS={
  16:"44bc5c31acf09a923bfe6ea9037880c7ab208571f39ad818149db013f0a988af",
  17:"c8e3f947c8c852e8ab8079254b3ee223d37e428a54b5809237caa0cb174ce4c0"
}
EXPECTED={16:27,17:1}
def sha(b): return hashlib.sha256(b).hexdigest()
def ensure(cond,msg):
    if not cond: raise ValueError(msg)
def read_yaml(path):return base.jsonable(yaml.safe_load(path.read_text(encoding="utf-8")))
def read_json(path):return json.loads(path.read_text(encoding="utf-8"))

def build(n,delta_path=None,audit_path=None):
    baseline_path=SEM/"catalogs"/f"rc{n}-sbvr.yaml"
    baseline_bytes=baseline_path.read_bytes()
    ensure(sha(baseline_bytes)==PINS[n],"REG-04 historical catalog changed")
    historical=read_yaml(baseline_path)
    ensure(base.build(n)==historical,"REG-04 generator or source changed")
    original=read_yaml(SEM/"inputs"/f"rc{n}-model.yaml")
    delta_path=delta_path or INPUT/f"rc{n}-delta.yaml"
    audit_path=audit_path or INPUT/f"rc{n}-audit.json"
    delta=read_yaml(delta_path)
    ensure(set(delta)=={"concepts","factTypes","formulations"},"unexpected delta section")
    model=copy.deepcopy(original)
    for k in ("concepts","factTypes","formulations"):
        ensure(not (set(model[k]) & set(delta[k])),"delta overwrites existing "+k)
        model[k].update(copy.deepcopy(delta[k]))
    old={f["candidateId"]:f for f in historical["formulations"]}
    missing={cid for cid,f in old.items() if f["formula"] is None}
    ensure(len(missing)==EXPECTED[n],"unexpected baseline null inventory")
    ensure(set(delta["formulations"])<=missing,"delta contains non-null baseline candidate")
    audit=read_json(audit_path)
    ensure(isinstance(audit,list),"audit must be a list")
    audit_by={r["candidateId"]:r for r in audit}
    ensure(len(audit_by)==len(audit) and set(audit_by)==missing,"audit must cover each null candidate exactly once")
    norm=read_yaml(SEM.parent/"normative"/"catalogs"/f"rc{n}-normative-catalog.yaml")
    fragments={c["id"]:c for c in norm["clauses"]}
    for cid,r in audit_by.items():
        ensure(set(r)=={"candidateId","status","reason","sourceFragmentIds"},"unexpected audit record keys")
        ensure(r["status"] in {"partial","review-required"} and isinstance(r["reason"],str) and r["reason"].strip(),"invalid audit decision "+cid)
        ensure((r["status"]=="partial")== (cid in delta["formulations"]),"audit/formula mismatch "+cid)
        ensure(old[cid]["sourceFragment"] in r["sourceFragmentIds"] and all(x in fragments for x in r["sourceFragmentIds"]),"audit reference invalid "+cid)
        if cid in delta["formulations"]:
            ensure(delta["formulations"][cid]["completeness"]=="partial","REG-11 proposals must remain partial")
    with tempfile.TemporaryDirectory(prefix="reg11-model-") as tmp:
        path=Path(tmp)/"model.yaml";path.write_text(base.dump(model),encoding="utf-8")
        current=base.build(n,path)
    updated={f["candidateId"]:f for f in current["formulations"]}
    ensure(set(updated)==set(old),"candidate IDs changed")
    preserved={"schemaVersion","status","reviewStatus","semanticClaim","source","legacyRuleProjection","ambiguities","relations"}
    for k in preserved:ensure(current[k]==historical[k],"historical field changed: "+k)
    for cid,old_row in old.items():
        new=updated[cid]
        if cid not in missing:
            ensure(new==old_row,"existing formula/metadata changed: "+cid)
        else:
            for k in old_row:
                if k not in {"formula","formalizationStatus","limitations"}:
                    ensure(new[k]==old_row[k],"candidate metadata changed: "+cid+" / "+k)
            if new["formula"] is None:
                new["limitations"]=[audit_by[cid]["reason"]]
            ensure(new["promotion"]=="blocked" and new["reviewStatus"]=="pending","promotion attempted")
            ensure(new["formalizationStatus"]==audit_by[cid]["status"],"audit status mismatch")
    for k,v in historical["vocabulary"].items():
        if k in {"typedConcepts","typedFactTypes"}:
            ensure(all(current["vocabulary"][k].get(i)==v[i] for i in v),"historical vocabulary altered")
        else:ensure(current["vocabulary"][k]==v,"baseline vocabulary changed: "+k)
    schema=read_json(SEM/"sbvr-profile.schema.json")
    Draft202012Validator(schema).validate(current)
    manifest={"resolution":n,"baselineCommit":"68ef83008526d670380c155743282383bf5099f4","baselinePath":str(baseline_path.relative_to(ROOT)),
      "baselineSha256":PINS[n],"deltaPath":str(delta_path.relative_to(ROOT)) if delta_path.is_relative_to(ROOT) else str(delta_path),"deltaSha256":sha(delta_path.read_bytes()),
      "auditPath":str(audit_path.relative_to(ROOT)) if audit_path.is_relative_to(ROOT) else str(audit_path),"auditSha256":sha(audit_path.read_bytes()),
      "catalogPath":f"semantic/catalogs/reg11/rc{n}-sbvr.yaml","catalogSha256":sha(base.dump(current).encode()),"baselineWithoutFormula":EXPECTED[n],
      "newPartialFormulas":len(delta["formulations"]),"remainingWithoutFormula":len(missing)-len(delta["formulations"]),"counts":current["counts"],"reviewStatus":"pending","promotion":"blocked"}
    return current,manifest

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--check",action="store_true");a=p.parse_args()
    results=[build(n) for n in (16,17)]
    manifest={"schemaVersion":"lexflow-formalization-revision/v1","revision":"reg11","scope":"draft subset, no legal approval or automatic compliance","resolutions":[m for _,m in results]}
    for current,m in results:
        path=ROOT/m["catalogPath"];out=base.dump(current)
        if a.check:ensure(path.is_file() and path.read_text(encoding="utf-8")==out,"REG-11 catalog stale: "+str(path))
        else:path.parent.mkdir(parents=True,exist_ok=True);path.write_text(out,encoding="utf-8")
        print("RC"+str(m["resolution"])+": "+json.dumps(m["counts"]))
    lock=INPUT/"revision-lock.json";text=json.dumps(manifest,ensure_ascii=False,indent=2)+"\n"
    if a.check:ensure(lock.read_text(encoding="utf-8")==text,"REG-11 revision lock stale")
    else:lock.write_text(text,encoding="utf-8")
if __name__=="__main__":main()
