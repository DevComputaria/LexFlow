#!/usr/bin/env python3
"""REG-04 draft SBVR-inspired semantic exchange profile (not OMG conformance)."""
from __future__ import annotations
import argparse
import copy
import datetime
import hashlib
import json
import re
import unicodedata
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator
from build_normative_catalog import NoAliasesDumper, ROOT, clean

PROFILE="lexflow-sbvr-draft/v1"
SEM=ROOT/"semantic"
MODS={"obligation":"obrigacao","prohibition":"proibicao","permission":"permissao"}
DEMAND_KEYS={"obrigacao":"obrigacoes","proibicao":"proibicoes","permissao":"permissoes"}
PERIODS={"minimum","maximum","deadline","periodicity","extension","effective"}
DURATION=re.compile(r"^P(?=\d)(?:\d+Y)?(?:\d+M)?(?:\d+D)?$")
PLACEHOLDER=re.compile(r"cumprimento_da_regra|aplicar condi[cç][oõ]es expressas",re.I)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def stable(prefix, label):
    slug=re.sub(r"[^a-z0-9]+","-",unicodedata.normalize("NFKD",label.lower()).encode("ascii","ignore").decode()).strip("-")[:48]
    return f"{prefix}-{slug}-{digest(label.encode())[:10]}"


def jsonable(value):
    if isinstance(value,(datetime.date,datetime.datetime)):
        return value.isoformat()
    if isinstance(value,dict):
        return {k:jsonable(v) for k,v in value.items()}
    if isinstance(value,list):
        return [jsonable(x) for x in value]
    return value


def dump(value):
    return yaml.dump(value,Dumper=NoAliasesDumper,allow_unicode=True,sort_keys=False,width=120)


def legacy_vocab(folder,number,rules):
    file=folder/f"sbvr-bcb-rc-{number}-28-11-2025.md"
    text=file.read_text(encoding="utf-8")
    vocab=text.split("### 3.1 Conceitos",1)[1].split("### 3.2 Tipos de fato",1)[0]
    facts=text.split("### 3.2 Tipos de fato",1)[1].split("## 4. Catalogo",1)[0]
    concepts={}
    def add(label,definition,origin):
        k=stable("LEGACY",label+"\0"+definition)
        row=concepts.setdefault(k,{"designation":label,"definition":definition,"sourceOccurrences":[]})
        row["sourceOccurrences"].append(origin)
    documented=[l[2:] for l in vocab.splitlines() if l.startswith("- ")]
    for line in documented:
        term,definition=line.split(":",1)
        add(term.strip(),definition.strip(),{"document":file.name,"section":"3.1"})
    for rid,d in rules.items():
        for v in d.get("vocabulario_conceitos",[]):
            add(v["termo"],v["conceito"],{"legacyRuleId":rid})
    readings=[{"id":stable("READING",l[2:]),"reading":l[2:],"source":{"document":file.name,"section":"3.2"},"roleMappingStatus":"pending"}
              for l in facts.splitlines() if l.startswith("- ")]
    if len(documented)!={16:9,17:11}[number] or len(readings)!={16:10,17:13}[number]:
        raise ValueError("unexpected documented vocabulary/fact-readings inventory")
    return concepts,readings


def ensure(cond,message):
    if not cond: raise ValueError(message)


def check_formula(formula,concepts,fact_types,candidate,clause_ids):
    """Check syntactic closure, role bindings, membership and review honesty (not validity)."""
    ensure(set(formula)<={"quantifiers","assertion","when","unless","completeness","limitations"},"unexpected formula field")
    ensure(formula.get("completeness") in {"structured-draft","partial"},"bad completeness")
    limitations=formula.get("limitations")
    ensure(isinstance(limitations,list) and all(isinstance(x,str) and x.strip() for x in limitations),"invalid limitations")
    if formula["completeness"]=="partial":
        ensure(bool(limitations),"partial formula must explain residual")
    if candidate["ambiguityRefs"] or candidate["conditionRefs"] or candidate["exceptionRefs"] or candidate.get("conditionText") or candidate["granularity"]!="leaf-candidate":
        ensure(formula["completeness"]=="partial" or not candidate["ambiguityRefs"],"blocked ambiguity cannot be represented as complete")
        if formula["completeness"]=="structured-draft":
            ensure(candidate["granularity"]=="leaf-candidate","group cannot be treated as a leaf formula")
            ensure(not candidate["conditionRefs"] and not candidate.get("conditionText") or bool(formula.get("when")),"condition dropped")
            ensure(not candidate["exceptionRefs"] or bool(formula.get("unless")),"exception dropped")
    bound={}
    for q in formula.get("quantifiers",[]):
        ensure(set(q)=={"kind","variable","concept"} and q["kind"] in {"forall","exists"},"invalid quantifier")
        ensure(re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*",q["variable"]) and q["variable"] not in bound,"duplicate or invalid variable")
        ensure(q["concept"] in concepts,"undefined concept")
        bound[q["variable"]]=q["concept"]
    ensure(bound,"formula missing quantifiers")
    used=set()
    def expr(e):
        ensure(isinstance(e,dict),"expression must be typed object")
        op=e.get("op")
        if op=="fact":
            ensure(set(e)=={"op","fact","bindings"} and e["fact"] in fact_types,"undefined fact type")
            fact=fact_types[e["fact"]]
            ensure(isinstance(e["bindings"],dict) and set(e["bindings"])==set(fact["roles"]),"missing or extra role binding")
            for role,var in e["bindings"].items():
                ensure(var in bound and bound[var]==fact["roles"][role],"unbound or ill-typed variable")
                used.add(var)
        elif op in {"all","any"}:
            ensure(set(e)=={"op","operands"} and isinstance(e["operands"],list) and len(e["operands"])>=2,"invalid connective")
            for x in e["operands"]:expr(x)
        elif op=="not":
            ensure(set(e)=={"op","operand"},"invalid negation");expr(e["operand"])
        elif op=="implies":
            ensure(set(e)=={"op","antecedent","consequent"},"invalid implication");expr(e["antecedent"]);expr(e["consequent"])
        else:raise ValueError("unknown expression operator "+str(op))
    expr(formula.get("assertion"))
    for key in ("when","unless"):
        if formula.get(key) is not None:expr(formula[key])
    ensure(used==set(bound),"unused variable in formulation")
    if candidate["sourceFragment"] not in clause_ids:
        raise ValueError("missing source fragment")


def validate_temporal(rows,clause_ids):
    ensure(isinstance(rows,list),"invalid temporal list")
    for item in rows:
        ensure(set(item)=={"relation","amount","event","date","evidenceFragment","note"},"invalid temporal record fields")
        ensure(item["relation"] in PERIODS and item["evidenceFragment"] in clause_ids,"invalid temporal relation or evidence")
        ensure(item["amount"] is None or isinstance(item["amount"],str) and DURATION.fullmatch(item["amount"]),"invalid ISO duration")
        ensure(isinstance(item["event"],str) and item["event"].strip() and isinstance(item["note"],str) and item["note"].strip(),"missing time event/note")
        if item["date"] is not None:
            ensure(isinstance(item["date"],str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}",item["date"]),"invalid date")
            datetime.date.fromisoformat(item["date"])


def build(n, model_path=None):
    folder=ROOT/f"bcb-rc-{n}-28-11-2025"
    raw=(ROOT/f"normative/catalogs/rc{n}-normative-catalog.yaml").read_bytes()
    cat=yaml.safe_load(raw)
    rules={p.stem:yaml.safe_load(p.read_text()) for p in sorted((folder/"sbvr").glob("*.yaml"))}
    baseline=json.loads((SEM/"inputs/legacy-projection-lock.json").read_text())["nonProjectionSha256"]
    for rid,rule in rules.items():
        comparable=copy.deepcopy(rule)
        del comparable["sbvr"]["scd"]["demand"]
        del comparable["sbvr"]["scd"]["condition"]
        actual=digest(json.dumps(jsonable(comparable),sort_keys=True,ensure_ascii=False,separators=(",",":")).encode())
        ensure(actual==baseline.get(rid),"legacy fields outside SCD projection changed: "+rid)
    source_vocab,readings=legacy_vocab(folder,n,rules)
    model=jsonable(yaml.safe_load((model_path or SEM/f"inputs/rc{n}-model.yaml").read_text()))
    ensure(set(model)=={"concepts","factTypes","formulations","temporal"},"invalid model sections")
    concepts,fact_types,formulas,temporal=(model[k] for k in ("concepts","factTypes","formulations","temporal"))
    for k,c in concepts.items():
        ensure(set(c)=={"designation","definition"} and all(isinstance(v,str) and v.strip() for v in c.values()),"invalid concept "+k)
    for k,f in fact_types.items():
        ensure(set(f)=={"reading","roles"} and f["reading"].strip() and isinstance(f["roles"],dict) and f["roles"],"invalid fact "+k)
        ensure(all(c in concepts for c in f["roles"].values()),"undefined role concept "+k)
        ensure(not PLACEHOLDER.search(f["reading"]),"generic predicate")
    cand={c["id"]:c for c in cat["ruleCandidates"]}
    clauses={c["id"]:c for c in cat["clauses"]}
    ensure(set(formulas)<=set(cand) and set(temporal)<=set(cand),"unknown candidate in model")
    for cid,f in formulas.items():
        try:check_formula(f,concepts,fact_types,cand[cid],clauses)
        except ValueError as e:raise ValueError(cid+": "+str(e)) from e
    for cid,rows in temporal.items():validate_temporal(rows,clauses)
    lexical_concepts={}
    lexical_facts={}
    projections=[]
    for cid,c in cand.items():
        subject=stable("LEX",c["subject"])
        obj=stable("LEX",c["object"])
        for k,label in ((subject,c["subject"]),(obj,c["object"])):
            lexical_concepts[k]={"designation":label,"status":"candidate-designation","definitionStatus":"not-established"}
        ft=stable("LEXFACT",c["subject"]+"\0"+c["action"]+"\0"+c["object"])
        lexical_facts[ft]={"reading":c["subject"]+" — "+c["action"]+" — "+c["object"],
                          "roles":{"subject":subject,"object":obj},"status":"lexical-candidate-not-typed-formula"}
        f=formulas.get(cid)
        p={"candidateId":cid,"sourceFragment":c["sourceFragment"],"sourceContextRefs":c["sourceContextRefs"],
           "legacyRuleIds":c["legacyRuleIds"],"modality":c["modality"],"scopeKind":c["scope"],
           "scd":{"scope":{"subjectDesignation":c["subject"],"subjectRef":subject,"contextRefs":c["sourceContextRefs"]},
                  "condition":{"text":c["conditionText"],"refs":c["conditionRefs"],"exceptionRefs":c["exceptionRefs"]},
                  "demand":{"action":c["action"],"object":c["object"],"factTypeCandidateRef":ft}},
           "ambiguityRefs":c["ambiguityRefs"],"granularity":c["granularity"],"temporal":temporal.get(cid,[]),
           "formula":f,"formalizationStatus":f["completeness"] if f else "review-required",
           "limitations":f["limitations"] if f else ["Sem formulação lógica tipada aprovada para este candidato; preservar escopo, condições, exceções e sujeito antes da formalização."],
           "reviewStatus":"pending","promotion":"blocked"}
        if "parentCandidate" in c:p["parentCandidate"]=c["parentCandidate"];p["relationshipToParent"]=c["relationshipToParent"]
        projections.append(p)
    # Preserve full textual legacy links, including definitions and scope with no deontic candidate.
    legacy=[]
    for rid,r in rules.items():
        source_clauses=[c for c in clauses.values() if rid in c["legacyRuleIds"]]
        ensure(source_clauses,"unmapped legacy rule")
        linked=[p for p in projections if rid in p["legacyRuleIds"]]
        fragment_ids={c["id"] for c in source_clauses}
        # A governing context is a navigational relationship, not a claim that
        # the historical rule is equivalent to a group permission/prohibition.
        related_context=[p["candidateId"] for p in projections if p["scopeKind"]=="governing-context"
                         and p["candidateId"] not in {q["candidateId"] for q in linked}
                         and any(p["sourceFragment"] in c["ancestorScopeRefs"] or
                                 c["id"] in p["sourceContextRefs"] for c in source_clauses)]
        related_context=list(dict.fromkeys(related_context))
        demand_kind={"obrigado":"obrigacao","proibido":"proibicao","permitido":"permissao"}[r["modalidade"]]
        eligible=[p for p in linked if MODS[p["modality"]]==demand_kind and p["scopeKind"] not in {"governing-context","embedded-contract-term","decomposition-candidate"}]
        # Contract parent candidates remain inclusion obligations; embedded terms are not direct legacy demands.
        actions=list(dict.fromkeys(f'{p["scd"]["scope"]["subjectDesignation"]}: {p["scd"]["demand"]["action"]} — {p["scd"]["demand"]["object"]}' for p in eligible))
        conditions=list(dict.fromkeys(
            [p["scd"]["condition"]["text"] for p in linked if p["scd"]["condition"]["text"]]
            + [x for x in r.get("condicoes",[]) if isinstance(x,str) and not PLACEHOLDER.search(x)]))
        condition_refs=list(dict.fromkeys(ref for p in linked for ref in p["scd"]["condition"]["refs"]+p["scd"]["condition"]["exceptionRefs"]))
        legacy.append({"id":rid,"sourceFragments":[c["id"] for c in source_clauses],
                       "candidateRefs":[p["candidateId"] for p in linked],"relatedContextCandidateRefs":related_context,
                       "legacySourceModality":r["modalidade"],"legacyDemandProjection":{"modalidade":demand_kind,
                           "key":DEMAND_KEYS[demand_kind],"actions":actions,
                           "contextOnly":not actions,"conditions":conditions,"conditionRefs":condition_refs},
                       "legacyTemporal":jsonable(r.get("periodo_tempo",{})),
                       "status":"draft","reviewStatus":"pending"})
    return {"schemaVersion":PROFILE,"status":"draft","reviewStatus":"pending",
            "semanticClaim":"SBVR-inspired typed draft subset; no OMG conformance, legal approval or automatic compliance",
            "source":{"catalogPath":f"normative/catalogs/rc{n}-normative-catalog.yaml",
                      "catalogSha256":digest(raw),"navigator":cat["source"]},
            "counts":{"clauses":cat["fragmentCount"],"legacyRules":len(legacy),"candidates":len(projections),
                      "typedFormulations":sum(p["formula"] is not None for p in projections),
                      "structuredDraft":sum(p["formalizationStatus"]=="structured-draft" for p in projections),
                      "partial":sum(p["formalizationStatus"]=="partial" for p in projections),
                      "reviewRequired":sum(p["formalizationStatus"]=="review-required" for p in projections),
                      "ambiguities":cat["ambiguityCount"],"temporalRecords":sum(len(p["temporal"]) for p in projections)},
            "vocabulary":{"legacyConcepts":source_vocab,"legacyFactReadings":readings,
                          "typedConcepts":concepts,"typedFactTypes":fact_types,
                          "lexicalDesignations":lexical_concepts,"lexicalFactCandidates":lexical_facts},
            "formulations":projections,"legacyRuleProjection":legacy,"ambiguities":cat["ambiguities"],"relations":cat["relations"]}


def legacy_expected(p,old):
    """Preserve existing extra demand object (RC16 R08), label and shape; eliminate placeholders."""
    d=p["legacyDemandProjection"]
    result={k:v for k,v in old.items() if k not in DEMAND_KEYS.values() and k not in {"semanticRefs","relatedContextCandidateRefs","contextOnly","reviewStatus"}}
    result["modalidade"]=d["modalidade"]
    result[d["key"]]=d["actions"]
    result["semanticRefs"]=p["candidateRefs"]
    result["relatedContextCandidateRefs"]=p["relatedContextCandidateRefs"]
    result["contextOnly"]=d["contextOnly"]
    result["reviewStatus"]="pending"
    return result


def process_legacy(n,built,check):
    folder=ROOT/f"bcb-rc-{n}-28-11-2025"/"sbvr"
    for p in built["legacyRuleProjection"]:
        path=folder/(p["id"]+".yaml")
        original=path.read_text()
        old=yaml.safe_load(original)
        desired=legacy_expected(p,old["sbvr"]["scd"]["demand"])
        # Replace only the two SCD projections; preserve statements and original source metadata.
        old_condition=old["sbvr"]["scd"]["condition"]
        d=p["legacyDemandProjection"]
        condition_rows=[{"tipo":"condicao_textual_pendente","descricao":value} for value in d["conditions"]]
        condition_rows.extend({"tipo":"referencia_pendente","descricao":ref} for ref in d["conditionRefs"])
        # Existing source explicitly signalled a condition even if its placeholder was vague.
        if old_condition.get("existe") and not condition_rows:
            condition_rows=[{"tipo":"revisao_pendente","descricao":"Dispositivo "+", ".join(p["sourceFragments"])+"; condição ainda requer formalização."}]
        condition={"existe":bool(condition_rows),"regras":condition_rows}
        cmatch=re.search(r"(?ms)^    condition:\n.*?(?=^    demand:)",original)
        ensure(cmatch is not None,"legacy condition block boundary not found")
        match=re.search(r"(?ms)^    demand:\n.*?(?=^texto_original:)",original)
        ensure(match is not None,"legacy demand block boundary not found")
        block="    demand:\n"+ "".join("      "+line+"\n" for line in dump(desired).splitlines())
        prefix="    condition:\n"+"".join("      "+line+"\n" for line in dump(condition).splitlines())
        output=original[:cmatch.start()]+prefix+original[cmatch.end():match.start()]+block+original[match.end():]
        verify=yaml.safe_load(output)
        ensure(verify["sbvr"]["scd"]["demand"]==desired,"legacy replacement failed")
        old["sbvr"]["scd"]["demand"]=desired
        old["sbvr"]["scd"]["condition"]=condition
        ensure(old==verify,"non-demand legacy content changed")
        ensure(not PLACEHOLDER.search(dump(desired)),"generic legacy demand placeholder")
        if check:
            ensure(output==original,"legacy SCD projection stale: "+p["id"])
        elif output!=original:
            path.write_text(output,encoding="utf-8")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check",action="store_true")
    a=p.parse_args()
    schema=json.loads((SEM/"sbvr-profile.schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    validator=Draft202012Validator(schema)
    try:
        data=[(n,build(n)) for n in (16,17)]
        for n,result in data:
            validator.validate(result)
        for n,result in data:
            path=SEM/f"catalogs/rc{n}-sbvr.yaml"
            output=dump(result)
            if a.check:
                ensure(path.is_file() and path.read_text()==output,"semantic artifact stale: "+str(path))
            else:path.parent.mkdir(parents=True,exist_ok=True);path.write_text(output,encoding="utf-8")
            process_legacy(n,result,a.check)
            print(f"RC{n}: "+json.dumps(result["counts"]))
    except (ValueError,KeyError,TypeError,OSError) as e:
        p.exit(1,"SBVR profile error: "+str(e)+"\n")
    return 0

if __name__=="__main__":
    raise SystemExit(main())
