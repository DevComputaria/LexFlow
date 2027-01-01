#!/usr/bin/env python3
"""REG-13A: deterministic semantic alias inventory, preserving all historical IDs."""
import argparse
import hashlib
import json
import re
import unicodedata
from pathlib import Path
from collections import Counter,defaultdict
import yaml

ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/"naming"
BASE="c9698f6bf740ad1c40be73cf776f67396bdbc9dd"
PINS={
16:{"semantic":"471c8b04b724adbe998ccf0610331212e81066c412f58d3fd998ec2008cc0dd7","normative":"9a107d719200009cc99ce90b58f57126f787d8b42e25646f174e0f5686ab4a57"},
17:{"semantic":"16a3a16bfb7b2304290b1854e07856d191aeefcec03b43d105767956fe06f11d","normative":"035594798bc0d3a636b8ab7de2596c31e93993e65a44cf895d243aae9eec3e36"}}
LOCKS={"reg11":"ce7776a9ffc1d566c524cae711764260daf6c46b8355af72f8af54ff5c5bb180","reg12":"c80c245327d96671e7a58ce89358f057f1157ae3cb3a68474fbcaea19d6329f5"}
def sha(data):return hashlib.sha256(data).hexdigest()
def ensure(condition,message):
    if not condition:raise ValueError(message)
def contract():return json.loads((DIR/"glossary.json").read_text())
def slug(text,maximum=56):
    s=unicodedata.normalize("NFKD",text).encode("ascii","ignore").decode().lower()
    s=re.sub(r"[^a-z0-9]+","-",s).strip("-")[:maximum].rstrip("-")
    ensure(bool(s),"Empty semantic slug");return s
def act_key(act,g=None):
    g=g or contract()
    types={v:k for k,v in g["actTypes"].items()}
    typ=types.get(act["type"]);ensure(bool(typ),"Unregistered act type")
    ensure(isinstance(act["number"],int) and act["number"]>0 and isinstance(act["actYear"],int) and 1000<=act["actYear"]<=9999,"Invalid act identity")
    ensure(bool(act["issuers"]) and len(act["issuers"])==len(set(act["issuers"])),"Invalid issuer identity")
    return "-".join([slug(act["jurisdiction"]),*[slug(x) for x in act["issuers"]],typ,str(act["actYear"]),str(act["number"]).zfill(g["rules"]["numberMinimumWidth"])])
def scope(refs):
    if not refs:return "geral"
    if len(refs)>1:return "multidispositivo"
    ref=refs[0].lower()
    ensure(bool(re.fullmatch(r"(?:art|anexo|item|capitulo|secao|titulo)-[a-z0-9]+(?:-[a-z0-9]+)*",ref)),"Unknown fragment syntax "+ref)
    return re.sub(r"(?<=-)([0-9]+)(?=-|$)",lambda m:m[1].zfill(3),ref)
def canonical(act,refs,kind,purpose,namespace,original_id,g=None):
    g=g or contract();ensure(kind in g["kinds"],"Unknown artifact kind")
    ensure(bool(namespace) and bool(original_id) and "\n" not in namespace and "\n" not in original_id,"Invalid origin identity")
    return "--".join([act_key(act,g),scope(refs),kind,slug(purpose,g["rules"]["purposeMaximumLength"]),sha((namespace+"\n"+original_id).encode())[:g["rules"]["stableKeyLength"]]])
def read_pinned(path,digest):
    b=(ROOT/path).read_bytes();ensure(sha(b)==digest,"Source digest mismatch: "+str(path));return b
def load_semantic(n):
    norm=f"normative/catalogs/rc{n}-normative-catalog.yaml"; sem=f"semantic/catalogs/reg12/rc{n}-sbvr.yaml"
    return yaml.safe_load(read_pinned(norm,PINS[n]["normative"])),yaml.safe_load(read_pinned(sem,PINS[n]["semantic"]))
def walk_facts(x):
    if isinstance(x,dict):
        if x.get("op")=="fact":yield x["fact"]
        for v in x.values():yield from walk_facts(v)
    elif isinstance(x,list):
        for v in x:yield from walk_facts(v)
def build(n):
    g=contract();norm,sem=load_semantic(n);act=norm["source"]["act"]
    ensure(act==sem["source"]["navigator"]["act"],"Act mismatch")
    fragments={c["id"]:c for c in norm["clauses"]}; rows=[]
    v=sem["vocabulary"];concept_refs=defaultdict(set);fact_refs=defaultdict(set);lexical_refs=defaultdict(set);lexfact_refs=defaultdict(set)
    locks={k:json.loads(read_pinned(f"semantic/{k}/revision-lock.json",v)) for k,v in LOCKS.items()}
    audit_by_delivery={}
    for k,lock in locks.items():
        r=next(x for x in lock["resolutions"] if x["resolution"]==n)
        audit=json.loads(read_pinned(r["auditPath"],r["auditSha256"]))
        audit_by_delivery[k]={x["candidateId"]:x for x in audit}
    def add(kind,id,purpose,refs,*,origin="lexflow",delivery=None):
        refs=sorted(set(refs));ensure(all(ref in fragments for ref in refs),"Foreign fragment "+id)
        name=canonical(act,refs,kind,purpose,origin,id,g)
        r={"canonicalName":name,"kind":kind,"originalId":id,"namespace":origin,"purpose":purpose,"fragmentRefs":refs}
        if delivery:r["deliveryRefs"]=delivery
        rows.append(r)
    for c in norm["clauses"]:
        add("dispositivo",c["id"]," ".join([c["action"] or c["classification"],c["object"] or c["domain"]]),[c["id"]],origin="bacen-navigator")
    for c in sem["formulations"]:
        cid=c["candidateId"];ref=c["sourceFragment"];f=c["formula"]
        d=c["scd"]["demand"];deliveries=[]
        for k,items in audit_by_delivery.items():
            if cid in items:
                a=items[cid];deliveries.append({"deliveryId":k.upper().replace("REG","REG-"),"disposition":a.get("disposition",a.get("status"))})
        add("candidato",cid,d["action"]+" "+d["object"],[ref],delivery=deliveries)
        lexical_refs[c["scd"]["scope"]["subjectRef"]].add(ref)
        lexfact_refs[d["factTypeCandidateRef"]].add(ref)
        if f:
            for q in f["quantifiers"]:concept_refs[q["concept"]].add(ref)
            for id in walk_facts(f):fact_refs[id].add(ref)
    for r in sem["legacyRuleProjection"]:
        refs=r["sourceFragments"];primary=fragments[refs[0]]
        add("regra",r["id"]," ".join([primary["action"] or primary["classification"],primary["object"] or primary["domain"]]),refs)
    for q in sem["ambiguities"]:add("questao",q["id"],q["question"],q["fragmentRefs"])
    for k,c in v["typedConcepts"].items():add("termo",k,c["designation"],sorted(concept_refs[k]))
    for k,f in v["typedFactTypes"].items():add("fato",k,f["reading"],sorted(fact_refs[k]))
    # Derived lexical aliases are not treated as approved vocabulary.
    for k,f in v["lexicalFactCandidates"].items():
        for c in f["roles"].values():lexical_refs[c].update(lexfact_refs[k])
        add("fato-candidato",k,f["reading"],sorted(lexfact_refs[k]))
    for k,c in v["lexicalDesignations"].items():add("lexema",k,c["designation"],sorted(lexical_refs[k]))
    legacy={r["id"]:r["sourceFragments"] for r in sem["legacyRuleProjection"]}
    for k,c in v["legacyConcepts"].items():
        refs=[ref for o in c["sourceOccurrences"] for ref in legacy.get(o.get("legacyRuleId"),[])]
        add("termo-legado",k,c["designation"],refs)
    for f in v["legacyFactReadings"]:add("fato-legado",f["id"],f["reading"],[])
    for k,items in audit_by_delivery.items():
        refs=[r["sourceFragment"] for r in sem["formulations"] if r["candidateId"] in items]
        add("entrega",k,"formalizacao faltante" if k=="reg11" else "revisao formulacoes parciais",refs,delivery=[{"deliveryId":k.upper().replace("REG","REG-"),"disposition":"scope"}])
        add("auditoria",f"semantic/{k}/rc{n}-"+("audit.json" if k=="reg11" else "review.json"),"auditoria candidatas "+k,refs)
    add("catalogo",f"semantic/catalogs/reg12/rc{n}-sbvr.yaml","catalogo semantico sbvr",[])
    add("catalogo",f"normative/catalogs/rc{n}-normative-catalog.yaml","catalogo normativo",[])
    rows.sort(key=lambda r:r["canonicalName"])
    ensure(len({r["canonicalName"] for r in rows})==len(rows),"Duplicate canonical name")
    ensure(len({(r["namespace"],r["originalId"]) for r in rows})==len(rows),"Duplicate origin alias")
    return {"schemaVersion":"regulatory-name-index/v1","act":act,"actKey":act_key(act,g),"sourceRevision":BASE,"sourceSha256":PINS[n],"glossarySha256":sha((DIR/"glossary.json").read_bytes()),"counts":dict(sorted(Counter(r["kind"] for r in rows).items())),"entries":rows}
def encode(x):return json.dumps(x,ensure_ascii=False,separators=(",",":"))+"\n"
def main():
    p=argparse.ArgumentParser();p.add_argument("--check",action="store_true");a=p.parse_args()
    manifest={"schemaVersion":"regulatory-naming-lock/v1","sourceRevision":BASE,"glossarySha256":sha((DIR/"glossary.json").read_bytes()),"resolutions":[]}
    for n in (16,17):
        x=build(n);path=DIR/f"rc{n}-name-index.json";s=encode(x)
        if a.check:ensure(path.read_text()==s,"Stale name index RC"+str(n))
        else:path.write_text(s)
        manifest["resolutions"].append({"resolution":n,"actKey":x["actKey"],"path":str(path.relative_to(ROOT)),"sha256":sha(s.encode()),"counts":x["counts"],"total":len(x["entries"])})
        print(x["actKey"],len(x["entries"]),x["counts"])
    path=DIR/"naming-lock.json";s=json.dumps(manifest,indent=2,ensure_ascii=False)+"\n"
    if a.check:ensure(path.read_text()==s,"Stale naming lock")
    else:path.write_text(s)
if __name__=="__main__":main()
