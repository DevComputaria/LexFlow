#!/usr/bin/env python3
"""REG-15: references for compound caputs and residual review matrix, not executable rules."""
import argparse
import json
from collections import Counter
from pathlib import Path
import yaml
import build_regulatory_names as names

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"semantic/reg15"
BASE="a1b0c0ec02545cfa660f90d65aea3251524c88a6"
PINS={
16:{"semantic/catalogs/reg12/rc16-sbvr.yaml":"471c8b04b724adbe998ccf0610331212e81066c412f58d3fd998ec2008cc0dd7","normative/catalogs/rc16-normative-catalog.yaml":"9a107d719200009cc99ce90b58f57126f787d8b42e25646f174e0f5686ab4a57","semantic/reg12/rc16-review.json":"c6b34fb3610a4e210b95ca42c7d5d762ae2bc1148084daf4ddde26442aebadd4","naming/rc16-name-index.json":"a32eeba4753c168627c9e3b07909637be1b31f55cdb13a5b2e167997231bdb30"},
17:{"semantic/catalogs/reg12/rc17-sbvr.yaml":"16a3a16bfb7b2304290b1854e07856d191aeefcec03b43d105767956fe06f11d","normative/catalogs/rc17-normative-catalog.yaml":"035594798bc0d3a636b8ab7de2596c31e93993e65a44cf895d243aae9eec3e36","semantic/reg12/rc17-review.json":"97d991a05246e91e6a26c3333fd11b71e57ff21c69a2ccaf4c231cac33e13e16","naming/rc17-name-index.json":"2db5af1b9e46c3b71ed5497364976a2071139a4c6a99e5b38c576286d2207f47"}}
COMMON={"semantic/reg12/revision-lock.json":"c80c245327d96671e7a58ce89358f057f1157ae3cb3a68474fbcaea19d6329f5","naming/naming-lock.json":"9ec947ce0a2d10dbecdd8f033735f9e968e49987c31c87a5531452b0afccf52b"}
CATEGORY={
 "scope":("scope-review","Delimitar sujeito, papel, objeto e aplicabilidade; se ambíguo, submeter a revisão humana."),
 "human-interpretation":("legal-review","Obter decisão formal de revisor competente e independente; não inferir conclusão."),
 "evidence":("operational-evidence","Definir e coletar evidência do fato, origem e momento; ausência de dado não prova ausência do fato."),
 "profile-expressivity":("profile-engineering","Modelar escopo lógico, quantificadores locais e estado desconhecido; testar sem promoção."),
 "external-norm":("external-source","Identificar ato externo e revisão vigente, capturar fonte oficial e avaliar escopo."),
 "composition":("profile-engineering","Separar ramos e relações normativas; preservar modalidade, condição e exceção."),
 "temporal":("temporal-engineering","Modelar evento, unidade, relógio/calendário e evidência de marco; não inferir vencimento."),
 "exception":("scope-review","Preservar alcance e dependências da exceção; não tratá-la como autorização genérica."),
 "technical-detail":("operational-evidence","Definir controles e dados técnicos observáveis sem presumir cumprimento."),
 "vocabulary":("profile-engineering","Definir conceitos e papéis tipados; não usar predicado genérico de conformidade.")
}
NULLS={
 "RC16-art-2-caput-base":("normative-reference",[],"Remissão expressa às disposições deste ato no contexto da prestação de BaaS; não é conjunção operacional de todas as regras e modalidades."),
 "RC16-art-19-caput-base":("governing-context",["RC16-art-19-inc-I-base","RC16-art-19-inc-II-base"],"O caput introduz proibições distintas; atores e papéis permanecem nos incisos, sem generalização."),
 "RC16-art-24-caput-base":("governing-context",["RC16-art-24-inc-I-base","RC16-art-24-inc-II-base","RC16-art-24-par-unico-base"],"O caput introduz permissões com gatilhos distintos; o parágrafo único é obrigação procedimental de manifestação prévia, não permissão.")
}
def ensure(condition,message):
    if not condition:raise ValueError(message)
def sha(b):return names.sha(b)
def pinned(path,digest):
    b=(ROOT/path).read_bytes();ensure(sha(b)==digest,"Source pin mismatch: "+path);return b
def serial(obj):return json.dumps(obj,ensure_ascii=False,separators=(",",":"))+"\n"
def build(n):
    paths=PINS[n];source={k:pinned(k,v) for k,v in {**paths,**COMMON}.items()}
    sem=yaml.safe_load(source[f"semantic/catalogs/reg12/rc{n}-sbvr.yaml"]);norm=yaml.safe_load(source[f"normative/catalogs/rc{n}-normative-catalog.yaml"])
    audit=json.loads(source[f"semantic/reg12/rc{n}-review.json"]);idx=json.loads(source[f"naming/rc{n}-name-index.json"])
    candidates={r["candidateId"]:r for r in sem["formulations"]};clauses={r["id"]:r for r in norm["clauses"]}
    aliases={r["originalId"]:r["canonicalName"] for r in idx["entries"] if r["kind"]=="candidato"}
    ensure(set(aliases)==set(candidates),"Naming crosswalk differs from source")
    questions={x["id"]:x for x in sem["ambiguities"]}
    audit_map={a["candidateId"]:a for a in audit};partial={k for k,p in candidates.items() if p["formalizationStatus"]=="partial"}
    ensure(len(audit_map)==len(audit) and set(audit_map)==partial,"Audit coverage mismatch")
    nulls={k for k,p in candidates.items() if p["formula"] is None}
    ensure(nulls==(set(NULLS) if n==16 else set()),"Unformalized set changed")
    act=norm["source"]["act"];ensure(act==idx["act"]==sem["source"]["navigator"]["act"],"Act mismatch")
    def locator(ref):
        c=clauses[ref];return {"fragmentId":ref,"sourceLocator":c["sourceLocator"],"sourceTextSha256":c["sourceTextSha256"]}
    def identity(id):
        c=candidates[id];return {"candidateId":id,"canonicalName":aliases[id],"source":locator(c["sourceFragment"]),"scopeKind":c["scopeKind"],"modality":c["modality"],"formalizationStatus":c["formalizationStatus"],"condition":c["scd"]["condition"],"temporal":c["temporal"],"questionRefs":c["ambiguityRefs"],"reviewStatus":"pending","promotion":"blocked"}
    structures=[]
    for id in sorted(nulls):
        c=candidates[id];mode,children,reason=NULLS[id];ref=c["sourceFragment"]
        expected=[cid for fr in clauses[ref]["children"] for cid in clauses[fr]["candidateRuleIds"]]
        ensure(children==expected,"Compound child mismatch "+id)
        ensure(c["formalizationStatus"]=="review-required" and c["formula"] is None,"Null candidate promoted")
        edges=[]
        for child in children:
            cc=candidates[child]
            if child=="RC16-art-24-par-unico-base":kind="procedural-precondition-reference"
            else:kind="introduces-branch"
            edges.append({"relation":kind,"target":identity(child),"basis":"explicit-structural-child","nonExecutable":True})
        structures.append({**identity(id),"recordName":names.canonical(act,[ref],"auditoria","estrutura composta "+ref,"lexflow-reg15",id),"representation":mode,"reason":reason,
            "corpusReference":{"act":act["id"],"catalogPath":sem["source"]["catalogPath"],"catalogSha256":sem["source"]["catalogSha256"],"meaning":"reference to corpus, not conjunction or rule execution"} if mode=="normative-reference" else None,
            "edges":edges,"formula":None,"limitations":c["limitations"],"executable":False})
    # Preserve the existing normative relationships verbatim, including self-edge exception-within.
    relations=sem["relations"];ensure(relations==norm["relations"],"Normative relation projection changed")
    for r in relations:
        ensure(r["from"] in clauses and all(x in clauses for x in r["to"]) and r["reviewStatus"]=="pending","Bad normative relation")
    rows=[];cats=Counter();streams=Counter()
    for id in sorted(partial):
        a=audit_map[id];c=candidates[id]
        ensure(a["remainingLimitations"]==c["limitations"],"Audit limitation drift "+id)
        ensure(all(x in questions for x in c["ambiguityRefs"]),"Missing question "+id)
        ensure(a["sourceFragmentIds"] and c["sourceFragment"] in a["sourceFragmentIds"],"Audit source missing")
        terms=a["limitationCategories"];ensure(bool(terms) and len(set(terms))==len(terms) and all(x in CATEGORY for x in terms),"Invalid categories")
        actions=[{"category":x,"workstream":CATEGORY[x][0],"requiredAction":CATEGORY[x][1]} for x in sorted(terms)]
        cats.update(terms);streams.update(set(x["workstream"] for x in actions))
        rows.append({**identity(id),"recordName":names.canonical(act,[c["sourceFragment"]],"auditoria","limitacoes residuais "+c["scd"]["demand"]["action"]+" "+c["scd"]["demand"]["object"],"lexflow-reg15",id),
             "reg12Disposition":a["disposition"],"reg12Reason":a["reason"],"auditSources":[locator(x) for x in a["sourceFragmentIds"]],
             "remainingLimitations":a["remainingLimitations"],"actions":actions,"executableCompliance":False})
    ensure(len(rows)=={16:126,17:33}[n],"Wrong matrix count")
    ensure(len({r["recordName"] for r in rows+structures})==len(rows)+len(structures),"Naming collision")
    return {"schemaVersion":"lexflow-structural-review/v1","sourceRevision":BASE,"resolution":n,"act":act,"sourcePins":{**paths,**COMMON},
      "status":"draft","reviewStatus":"pending","strictGate":"blocked","operationalEvidence":"not-collected","scope":"structural relationships and residual review actions; not a rule engine or legal approval",
      "counts":{"candidates":len(candidates),"typedFormulations":len(candidates)-len(nulls),"partialReviewed":len(rows),"structuralReferences":len(structures),"normativeRelations":len(relations),"ambiguities":len(questions),"categories":dict(sorted(cats.items())),"workstreams":dict(sorted(streams.items()))},
      "compoundReferences":structures,"normativeRelations":relations,"residualMatrix":rows}
def validate(n,result):
    ensure(result==build(n),"REG15 output differs from exact source derivation")
def main():
    p=argparse.ArgumentParser();p.add_argument("--check",action="store_true");a=p.parse_args()
    manifest={"schemaVersion":"lexflow-structural-review-lock/v1","sourceRevision":BASE,"resolutions":[]}
    for n in (16,17):
        x=build(n);path=OUT/f"rc{n}-structure-review.json";content=serial(x)
        if a.check:ensure(path.read_text()==content,"Stale REG15 output")
        else:path.write_text(content)
        manifest["resolutions"].append({"resolution":n,"path":str(path.relative_to(ROOT)),"sha256":sha(content.encode()),"counts":x["counts"]})
        print(n,x["counts"])
    path=OUT/"revision-lock.json";content=json.dumps(manifest,ensure_ascii=False,indent=2)+"\n"
    if a.check:ensure(path.read_text()==content,"Stale REG15 lock")
    else:path.write_text(content)
if __name__=="__main__":main()
