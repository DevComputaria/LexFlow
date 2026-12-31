#!/usr/bin/env python3
"""REG-03: draft semantic classification of RC16/17, not SBVR formal equivalence."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

import yaml

from regulatory_structure import iter_fragments

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "normative" / "inputs"
OUTPUT = ROOT / "normative" / "catalogs"
SCHEMA_VERSION = "lexflow-normative-catalog/v1"


class NoAliasesDumper(yaml.SafeDumper):
    def ignore_aliases(self, data):
        return True
CLASS = {
    "S": ("scope", None), "D": ("definition", None), "V": ("legal-effect", None),
    "C": ("context", None), "CO": ("context", "obligation"), "CF": ("context", "prohibition"),
    "CP": ("context", "permission"), "CA": ("context", "permission"), "CE": ("context", None),
    "N": ("condition", None), "E": ("exception", None), "O": ("obligation", "obligation"),
    "P": ("permission", "permission"), "F": ("prohibition", "prohibition"),
    "A": ("regulatory-competence", "permission"), "T": ("transition", "obligation"),
    "R": ("responsibility", "obligation"), "K": ("contract-content", "obligation"),
}
DOMAINS = {
    16: {
        1:"escopo",2:"definicoes",3:"definicoes",4:"escopo",5:"governanca",
        6:"contratacao",7:"diligencia",8:"contratacao",9:"seguranca",
        10:"responsabilidades",11:"responsabilidades",12:"credito",13:"governanca",
        14:"atendimento",15:"tarifas",16:"atendimento",17:"auditoria",18:"qualidade",
        19:"escopo",20:"reporte",21:"retencao",22:"transicao",23:"supervisao",
        24:"supervisao",25:"vigencia",
    },
    17: {1:"definicoes",2:"nomenclatura",3:"nomenclatura",4:"apresentacao",
         5:"apresentacao",6:"dominio",7:"apresentacao",8:"contratacao",
         9:"adequacao",10:"adequacao",11:"escopo",12:"supervisao",13:"revogacao",14:"vigencia"},
}
EXTRA_DOMAINS = {"identidade","monitoramento","privacidade","kyc","fraude","pld-ft","reporte"}
RELATIONS = {"exception-to","exception-within","extends-scope","verification-alternative-for",
             "constrains","elaborates","extends-condition","permission-with-responsibility",
             "depends-on","permission-with-condition","nonrestriction-of","retention-for",
             "authority-for","condition-of","composition-review","transition-for"}


def clean(text):
    return " ".join("".join(c for c in text if unicodedata.category(c) != "Cf").split())


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_rows(path, minimum, maximum):
    rows = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        fields = [part.strip() for part in line.split("|")]
        if not minimum <= len(fields) <= maximum or any(not x for x in fields[:minimum]):
            raise ValueError(f"{path}:{line_no}: invalid number or empty field")
        rows.append(fields + [""]*(maximum-len(fields)))
    return rows


def unique_map(rows, label):
    result = {}
    for row in rows:
        if row[0] in result:
            raise ValueError(f"duplicate {label}: {row[0]}")
        result[row[0]] = row[1:]
    return result


def git_blob(repo, commit, path):
    if not re.fullmatch(r"[a-f0-9]{40}", commit) or not re.fullmatch(r"[A-Za-z0-9_./-]+", path) or ".." in path.split("/"):
        raise ValueError("unsafe source lock path or revision")
    return subprocess.check_output(["git","-C",str(repo),"show",commit+":"+path])


def source_verified(lock, navigator):
    data = git_blob(navigator, lock["navigatorCommit"], lock["navigatorManifestPath"])
    if hashlib.sha256(data).hexdigest() != lock["navigatorManifestSha256"]:
        raise ValueError("pinned navigator manifest hash mismatch")
    m = json.loads(data)
    for k in ("act","dates","source","revision"):
        if m[k] != lock[k]:
            raise ValueError("pinned navigator metadata mismatch: "+k)
    exact = [(f["id"], f["chapter"], f["parent"], f["sha256"], f["raw_block_sha256"]) for f in m["fragments"]]
    locked = [(f["id"], f["chapter"], f["parent"], f["textSha256"], f["rawBlockSha256"]) for f in lock["fragments"]]
    if exact != locked:
        raise ValueError("pinned fragment lock mismatch")


def crosswalk_verified(lock, prd):
    c=lock["legacyCrosswalk"]
    d=json.loads(git_blob(prd,c["revision"],c["path"]))
    original=[(f["fragment"],f["coverage"],f.get("ruleIds",[])) for f in d["fragments"]]
    stored=[(f["id"],f["legacyMapping"],f["legacyRuleIds"]) for f in lock["fragments"]]
    # Order was different in some upstream traversals; compare identity and exact payload.
    if len(original)!=len(stored) or sorted(original)!=sorted(stored):
        raise ValueError("legacy crosswalk differs from pinned PRD mapping")


def build(number, navigator=None, input_dir=INPUT, prd=None):
    folder = ROOT / f"bcb-rc-{number}-28-11-2025"
    lock = json.loads((input_dir/f"rc{number}-source-lock.json").read_text())
    if navigator:
        source_verified(lock,navigator)
    if prd:
        crosswalk_verified(lock,prd)
    source_doc = json.loads((folder/f"rc{number}-estrutura-detalhada.json").read_text())
    source = [(fid,clean(t)) for fid,t in iter_fragments(source_doc)]
    ids = [fid for fid,_ in source]
    texts = dict(source)
    locked = unique_map([[f["id"],f] for f in lock["fragments"]], "locked fragments")
    if ids != list(locked) or len(ids) != {16:173,17:47}[number]:
        raise ValueError("source lock inventory differs")
    ann = unique_map(read_rows(input_dir/f"rc{number}-clauses.psv",5,7), "classification")
    if set(ann) != set(ids):
        raise ValueError(f"classification coverage missing={set(ids)-set(ann)} extra={set(ann)-set(ids)}")
    rules = {}
    original_ambiguities = {}
    legacy_to_frags = {}
    for p in sorted((folder/"sbvr").glob("*.yaml")):
        d = yaml.safe_load(p.read_text(encoding="utf-8"))
        rid = d["id"]
        if p.stem != rid or rid in rules:
            raise ValueError("invalid legacy rule identity")
        rules[rid] = d
        for a in d.get("ambiguidades_relacionadas",[]):
            ai = original_ambiguities.setdefault(a["id"], {"legacyRuleIds":[], "sourceOccurrences":[]})
            ai["legacyRuleIds"].append(rid)
            ai["sourceOccurrences"].append({"legacyRuleId":rid,"title":a["titulo"],"description":a["descricao"]})
    chapters = {c["id"]:c["titulo"] for c in source_doc["estrutura"]["capitulos"]}
    article_chapter = {a["id"]:c["id"] for c in source_doc["estrutura"]["capitulos"] for a in c["artigos"]}
    children = {i:[] for i in ids}
    for fid in ids:
        entry = locked[fid][0]
        parent = entry["parent"]
        if fid.endswith("-caput"):
            expected_parent=None
        else:
            match = re.fullmatch(r"(.+)-(?:par|inc|al|item)-[^-]+",fid)
            if not match:
                raise ValueError("invalid locator structure: "+fid)
            expected_parent=match[1]
            if re.fullmatch(r"art-\d+",expected_parent):
                expected_parent+="-caput"
        if parent != expected_parent:
            raise ValueError("parent differs from locator hierarchy: "+fid)
        if parent:
            if parent not in children or ids.index(parent)>=ids.index(fid):
                raise ValueError("unknown/misordered parent")
            children[parent].append(fid)
        for rid in entry["legacyRuleIds"]:
            if rid not in rules:
                raise ValueError("unknown legacy rule "+rid)
            legacy_to_frags.setdefault(rid,[]).append(fid)
    if set(legacy_to_frags)!=set(rules):
        raise ValueError("legacy crosswalk incomplete")

    relations=[]
    relation_keys=set()
    for source_id, rel, destinations, qualifier in read_rows(input_dir/f"rc{number}-relations.psv",4,4):
        targets=destinations.split(",")
        if (source_id not in texts or rel not in RELATIONS or not set(targets)<=set(ids)
            or len(set(targets))!=len(targets) or (source_id in targets and rel!="exception-within")):
            raise ValueError("invalid relation "+source_id+" "+rel)
        k=(source_id,rel,tuple(targets))
        if k in relation_keys:
            raise ValueError("duplicate relation")
        relation_keys.add(k)
        relations.append({"from":source_id,"relation":rel,"to":targets,"interpretation":qualifier,"reviewStatus":"pending"})

    ambiguity=[]
    ambiguity_inputs=unique_map(read_rows(input_dir/f"rc{number}-ambiguities.psv",5,6),"ambiguity")
    if not set(original_ambiguities)<=set(ambiguity_inputs):
        raise ValueError("source ambiguity missing")
    for aid,(question,opt1,opt2,impact,extras) in ambiguity_inputs.items():
        is_original=aid in original_ambiguities
        explicit=extras.split(",") if extras else []
        if not set(explicit)<=set(ids) or (not is_original and not explicit):
            raise ValueError("unlinked ambiguity "+aid)
        orig=original_ambiguities.get(aid,{"legacyRuleIds":[],"sourceOccurrences":[]})
        linked={f for rid in orig["legacyRuleIds"] for f in legacy_to_frags[rid]}|set(explicit)
        if not linked:
            raise ValueError("empty ambiguity links")
        # Candidate new ambiguity inherits legacy crosswalk only as navigation, not prior annotation.
        inherited={rid for fid in linked for rid in locked[fid][0]["legacyRuleIds"]}
        ambiguity.append({"id":f"RC{number}-{aid}","legacyId":aid if is_original else None,
                          "origin":"lexflow-existing" if is_original else "reg03-review-candidate",
                          "question":question,"reviewAlternatives":[opt1,opt2],"impact":impact,
                          "fragmentRefs":[fid for fid in ids if fid in linked],
                          "legacyRuleIds":sorted(inherited|set(orig["legacyRuleIds"])),
                          "sourceOccurrences":orig["sourceOccurrences"],
                          "reviewRole":"Compliance/Jurídico com responsável de Produto",
                          "assignedReviewer":None,"reviewStatus":"pending","blockingReview":True,"resolution":None})
    ambiguity_by_frag={fid:[q["id"] for q in ambiguity if fid in q["fragmentRefs"]] for fid in ids}
    extras={}
    for fid,suffix,modal,subject,action,obj,when,relation in read_rows(input_dir/f"rc{number}-atoms.psv",6,8):
        if fid not in texts or not re.fullmatch(r"[a-z0-9-]+",suffix) or modal not in {"obligation","prohibition","permission"} or relation not in {"decomposition","contract-content"}:
            raise ValueError("invalid decomposition "+fid)
        bucket=extras.setdefault(fid,[])
        if any(a["suffix"]==suffix for a in bucket):
            raise ValueError("duplicate atom suffix")
        bucket.append({"suffix":suffix,"modality":modal,"subject":subject,"action":action,"object":obj,"conditionText":when or None,"relationshipToParent":relation})

    clauses, candidates=[],[]
    domain_set=set(DOMAINS[number].values())|EXTRA_DOMAINS
    for fid,text in source:
        entry=locked[fid][0]
        if sha(text)!=entry["textSha256"]:
            raise ValueError("text digest differs from Navigator source: "+fid)
        code,subject,action,obj,when,domain=ann[fid]
        if code not in CLASS:
            raise ValueError("unknown classification "+code)
        classification,modal=CLASS[code]
        article=int(fid.split("-")[1])
        chapter=article_chapter[article]
        if chapter!=entry["chapter"]:
            raise ValueError("chapter mismatch")
        domain=domain or DOMAINS[number][article]
        if domain not in domain_set:
            raise ValueError("unknown domain "+domain)
        ancestors=[]
        parent=entry["parent"]
        while parent:
            ancestors.insert(0,parent)
            parent=locked[parent][0]["parent"]
        # Surface punctuation is evidence, not an interpreted boolean operator.
        connective = re.search(r";\s*(e|ou)$",text,re.I)
        if not connective:
            connective = re.search(r"[,;]\s*(e|ou)$",text,re.I)
        candidate_id=f"RC{number}-{fid}-base"
        is_candidate=modal is not None
        explicit_children=children[fid]
        granularity=("group-scope" if classification=="context" else
                     "compound-candidate" if explicit_children or fid in extras else
                     "leaf-candidate")
        if not is_candidate:
            granularity="non-deontic-clause"
        clause={"id":fid,"chapter":{"id":chapter,"title":chapters[chapter]},"domain":domain,
                "chapterDomain":DOMAINS[number][article],"classification":classification,
                "modality":None if classification=="context" else modal,
                "modalScope":modal if classification=="context" else None,
                "sourceText":text,"sourceTextSha256":entry["textSha256"],"sourceRawBlockSha256":entry["rawBlockSha256"],
                "sourceLocator":lock["source"]["documentKey"]+"#"+fid,"parent":entry["parent"],"children":explicit_children,
                "ancestorScopeRefs":ancestors,"surfaceConnectiveAfter":connective[1].lower() if connective else None,
                "subject":subject,"action":action,"object":obj,"conditionText":when or None,
                "legacyMapping":entry["legacyMapping"],"legacyRuleIds":entry["legacyRuleIds"],
                "sourceModalities":{rid:rules[rid]["modalidade"] for rid in entry["legacyRuleIds"]},
                "ambiguityRefs":ambiguity_by_frag[fid],"reviewStatus":"pending",
                "candidateRuleIds":([candidate_id]+[f"RC{number}-{fid}-{a['suffix']}" for a in extras.get(fid,[])]) if is_candidate else []}
        if fid in extras and not is_candidate:
            raise ValueError("decomposition without candidate")
        clauses.append(clause)
        if is_candidate:
            conditions=[t for r in relations if r["from"]==fid and r["relation"] in {"permission-with-condition","composition-review"} for t in r["to"]]
            conditions.extend(r["from"] for r in relations if fid in r["to"] and r["relation"]=="condition-of")
            exceptions=[r["from"] for r in relations if fid in r["to"] and r["relation"] in {"exception-to","exception-within"}]
            base={"id":candidate_id,"sourceFragment":fid,"sourceContextRefs":ancestors,
                  "legacyRuleIds":entry["legacyRuleIds"],"modality":modal,
                  "subject":subject,"action":action,"object":obj,"conditionText":when or None,
                  "conditionRefs":list(dict.fromkeys(conditions)),"exceptionRefs":list(dict.fromkeys(exceptions)),
                  "granularity":granularity,"scope":("contract-inclusion" if code=="K" else "governing-context" if code.startswith("C") else "normative-candidate"),
                  "ambiguityRefs":ambiguity_by_frag[fid],"reviewStatus":"pending","formalization":"not-formalized"}
            candidates.append(base)
            for a in extras.get(fid,[]):
                candidates.append({**base,"id":f"RC{number}-{fid}-{a['suffix']}",
                                   "subject":a["subject"],"action":a["action"],"object":a["object"],
                                   "modality":a["modality"],"conditionText":a["conditionText"],
                                   "granularity":"leaf-candidate","scope":"embedded-contract-term" if a["relationshipToParent"]=="contract-content" else "decomposition-candidate",
                                   "parentCandidate":candidate_id,
                                   "relationshipToParent":a["relationshipToParent"]})
    missing={q["id"] for q in ambiguity if not q["fragmentRefs"]}
    if missing or len(set(c["id"] for c in candidates))!=len(candidates):
        raise ValueError("missing ambiguity or duplicate candidate")
    return {"schemaVersion":SCHEMA_VERSION,"status":"draft","reviewStatus":"pending",
            "semanticClaim":"classification and candidate decomposition only; not full SBVR or legal approval",
            "source":{"navigatorCommit":lock["navigatorCommit"],"navigatorManifestPath":lock["navigatorManifestPath"],
                      "navigatorManifestSha256":lock["navigatorManifestSha256"],"act":lock["act"],"source":lock["source"],
                      "revision":lock["revision"],"dates":lock["dates"],"legacyCrosswalk":lock["legacyCrosswalk"]},
            "chapterInventory":[{"id":k,"title":v} for k,v in chapters.items()],
            "domains":sorted(set(c["domain"] for c in clauses)),
            "legacyRuleCount":len(rules),"fragmentCount":len(clauses),"candidateRuleCount":len(candidates),
            "ambiguityCount":len(ambiguity),"clauses":clauses,"ruleCandidates":candidates,
            "relations":relations,"ambiguities":ambiguity}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check",action="store_true")
    p.add_argument("--navigator",type=Path,help="optional Git checkout to validate frozen REG-02 manifest")
    p.add_argument("--prd",type=Path,help="optional Git checkout to validate the historical PRD crosswalk")
    args=p.parse_args()
    try:
        results=[(n,build(n,args.navigator,prd=args.prd)) for n in (16,17)]
        for n,result in results:
            file=OUTPUT/f"rc{n}-normative-catalog.yaml"
            rendered=yaml.dump(result,Dumper=NoAliasesDumper,allow_unicode=True,sort_keys=False,width=120)
            if args.check:
                if not file.exists() or file.read_text(encoding="utf-8")!=rendered:
                    raise ValueError(f"stale normative catalog: {file}")
            else:
                file.parent.mkdir(parents=True,exist_ok=True)
                file.write_text(rendered,encoding="utf-8")
            print(f"RC{n}: {result['fragmentCount']} clauses; {result['legacyRuleCount']} legacy rules; {result['candidateRuleCount']} draft candidates; {result['ambiguityCount']} questions")
    except (OSError,ValueError,KeyError,subprocess.CalledProcessError) as exc:
        print(f"Catalog error: {exc}",file=sys.stderr)
        return 1
    return 0


if __name__=="__main__":
    raise SystemExit(main())
