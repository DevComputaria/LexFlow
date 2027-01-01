"""REG-25: offline import of immutable, observed GitHub review submissions.

An accepted import records a proposal, never legal approval or evidence.
New/edited comments need a new, explicitly reviewed receipt and pin.
"""
import argparse
import datetime as dt
import hashlib
import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
PINS = "reviews/reg25/pins.json"
PIN_SHA256 = "0aa15b3c13b4ef1b82c94f18e253103f85489d0ba1a515779dc8136a2e919944"
REPO = "DevComputaria/LexFlow"
OUTPUT = "preview-ui/public/provenance/reg25-regulatory-reviews"
FORM_KEYS = "schemaVersion resolution reviewRole reviewAuthority authorityVerificationRef conflictOfInterest submissionMode sourceRevision prdRevision projectionSha256 answers recommendation reviewNotes".split()
ANSWER_KEYS = "questionId questionDigest selectedAlternative disposition interpretation rationale conditionsAndExceptions sourceReferences evidenceRequirements evidenceReferences affectedArtifacts openPoints".split()
RECEIPT_KEYS = "schemaVersion repository issue commentId url author createdAt updatedAt body bodySha256".split()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def read_pinned(path, digest, root=ROOT):
    file = root / path
    require(file.resolve().is_relative_to(root.resolve()), "Unsafe source path")
    data = file.read_bytes()
    require(sha(data) == digest, f"Digest mismatch: {path}")
    return data


def keys(value, wanted):
    require(isinstance(value, dict) and set(value) == set(wanted), "Unexpected or missing fields")


def meaningful(s):
    return isinstance(s, str) and bool(s.strip())


def string_list(value, nonempty=False):
    require(isinstance(value, list) and (not nonempty or len(value) > 0) and all(map(meaningful, value)), "Expected string list")
    require(len(value) == len(set(value)), "Duplicate list item")


class StrictLoader(yaml.SafeLoader):
    """No duplicate keys, alias references or implicit custom tags."""
    def compose_node(self, parent, index):
        require(not self.check_event(yaml.AliasEvent), "YAML alias is not permitted")
        return super().compose_node(parent, index)

    def construct_mapping(self, node, deep=False):
        pairs = self.construct_pairs(node, deep=deep)
        result = {}
        for key, value in pairs:
            require(isinstance(key, str) and key not in result, "Duplicate or non-string YAML key")
            result[key] = value
        return result


def canonical_time(value):
    return isinstance(value, str) and bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", value)) and dt.datetime.fromisoformat(value).isoformat().replace("+00:00", "Z") == value


def verify_catalog(pin, raw):
    require(sha(raw) == pin["catalogSha256"], "Catalog digest mismatch")
    catalog = yaml.safe_load(raw)
    n = pin["resolution"]
    all_q = {f"Q-RC{n}-A{int(x['id'].split('-')[-1]):02}": x for x in catalog["ambiguities"]}
    expected = set(all_q) - ({"Q-RC17-A03", "Q-RC17-A04"} if n == 17 else set())
    questions = pin["questions"]
    require(len(questions) == len(expected) and {x["id"] for x in questions} == expected, "Question coverage mismatch")
    for q in questions:
        original = all_q[q["id"]]
        require(original["blockingReview"] is True and original["reviewStatus"] == "pending", "Question must remain pending")
        require(q["question"] == original["question"] and q["alternatives"] == original["reviewAlternatives"], "Question/alternatives mismatch")
        key = catalog["source"]["source"]["documentKey"]
        require(q["fragments"] == [f"{key}#{f}" for f in original["fragmentRefs"]], "Fragment scope mismatch")
        require(re.fullmatch(r"sha256:[a-f0-9]{64}", q["digest"]), "Invalid question digest")
    return {q["id"]: q for q in questions}


def import_receipt(raw, pin, manifest, catalog_raw):
    require(sha(raw) == pin["receiptSha256"], "Receipt digest mismatch; new version requires reviewed pin")
    questions = verify_catalog(pin, catalog_raw)
    r = json.loads(raw)
    keys(r, RECEIPT_KEYS)
    require(r["schemaVersion"] == "lexflow-github-comment-receipt/v1" and r["repository"] == REPO, "Wrong receipt")
    require(r["issue"] == pin["issue"] and r["commentId"] == pin["commentId"], "Wrong comment identity")
    require(r["url"] == f"https://github.com/{REPO}/issues/{r['issue']}#issuecomment-{r['commentId']}", "Wrong comment URL")
    keys(r["author"], ["login", "id"])
    require(meaningful(r["author"]["login"]) and type(r["author"]["id"]) is int and r["author"]["id"] > 0, "Invalid observed account")
    require(canonical_time(r["createdAt"]) and canonical_time(r["updatedAt"]) and r["createdAt"] == r["updatedAt"], "Edited comment requires explicit revision mapping")
    require(sha(r["body"].encode()) == r["bodySha256"] == pin["bodySha256"], "Comment body mismatch")
    require(Path(pin["receiptPath"]).name == f"{r['commentId']}-{r['bodySha256']}.json", "Wrong receipt filename")
    blocks = re.findall(r"```yaml\r?\n([\s\S]*?)\r?\n```", r["body"])
    require(len(blocks) == 1, "Exactly one YAML submission required")
    form = yaml.load(blocks[0], Loader=StrictLoader)
    keys(form, FORM_KEYS)
    require(form["schemaVersion"] == "lexflow-regulatory-review-response/v1", "Unsupported form schema")
    require(form["resolution"] == pin["resolution"] and form["sourceRevision"] == manifest["sourceRevision"] and form["prdRevision"] == manifest["prdRevision"] and form["projectionSha256"] == pin["projectionSha256"], "Wrong source/revision")
    require(form["reviewRole"] == "engenharia" and form["submissionMode"] == "assistida" and form["conflictOfInterest"] == "inexistente", "Only observed engineering proposals supported")
    require(form["authorityVerificationRef"] is None and meaningful(form["reviewAuthority"]) and meaningful(form["reviewNotes"]), "Authority cannot be verified by submission")
    require(form["recommendation"] == "encaminhar-para-revisao-independente", "Only non-promoting recommendation supported")
    require(isinstance(form["answers"], list) and len(form["answers"]) == len(questions), "Incomplete answer coverage")
    ids = set()
    for a in form["answers"]:
        keys(a, ANSWER_KEYS)
        qid = a["questionId"]
        require(qid in questions and qid not in ids, "Unknown/duplicate question")
        ids.add(qid)
        q = questions[qid]
        require(a["questionDigest"] == q["digest"], "Stale question digest")
        require(a["selectedAlternative"] in ("A", "B") and a["disposition"] == "recomendar", "Non-technical disposition")
        require(a["interpretation"] == q["alternatives"][ord(a["selectedAlternative"]) - ord("A")], "Alternative text mismatch")
        require(meaningful(a["rationale"]), "Missing rationale")
        for key in ("conditionsAndExceptions", "sourceReferences", "evidenceRequirements", "openPoints"):
            string_list(a[key], True)
        require(a["sourceReferences"] == q["fragments"], "Fragment references differ")
        string_list(a["affectedArtifacts"])
        require(a["affectedArtifacts"] == q["directRules"], "Direct rule references differ")
        require(a["evidenceReferences"] == [], "Operational evidence not collected")
    return {"id": f"github-comment-{r['commentId']}-sha256-{r['bodySha256']}",
            "resolution": pin["resolution"], "reviewKind": "technical-recommendation",
            "source": {"repository": REPO, "issue": r["issue"], "commentId": r["commentId"], "url": r["url"], "account": r["author"], "createdAt": r["createdAt"], "updatedAt": r["updatedAt"], "bodySha256": r["bodySha256"], "receiptSha256": pin["receiptSha256"], "receiptPath": pin["receiptPath"]},
            "form": form, "submissionMode": "assistant-mediated-user-authorized",
            "competence": "not-verified", "legalApproval": "not-granted", "operationalEvidence": "not-collected", "strictGate": "blocked"}


def graph_for(records, manifest):
    nodes = {}
    def ref(id_):
        return {"@id": id_}
    def add(id_, type_, **props):
        node = {"@id": id_, "@type": type_, **props}
        require(id_ not in nodes or nodes[id_] == node, "Conflicting provenance entity")
        nodes[id_] = node
        return ref(id_)
    def entity(id_, **props):
        return add(id_, "prov:Entity", **props)
    for r in records:
        form, s = r["form"], r["source"]
        pin = next(x for x in manifest["resolutions"] if x["resolution"] == r["resolution"])
        account = add(f"urn:github:account:{s['account']['id']}", "prov:Agent", **{"lex:githubLogin": s["account"]["login"], "lex:competence": "not-verified"})
        software = add("urn:lexflow:software:devfuleragem-assisted-submission", "prov:SoftwareAgent", **{"rdfs:label": "Assistant-mediated submission"})
        catalog = entity("urn:sha256:"+pin["catalogSha256"], **{"prov:atLocation": ref(f"https://github.com/{REPO}/blob/{manifest['sourceRevision']}/{pin['catalogPath']}"), "lex:sha256": pin["catalogSha256"]})
        proj = entity("urn:sha256:"+pin["projectionSha256"], **{"prov:atLocation": ref(f"https://github.com/DevComputaria/prd-as-code/blob/{manifest['prdRevision']}/examples/regulatory-native-technical/rc-{r['resolution']}-2025/projection-lock.json"), "lex:sha256": pin["projectionSha256"]})
        submit = add(f"urn:lexflow:submission:{r['id']}", "prov:Activity", **{"prov:used": [catalog, proj], "prov:wasAssociatedWith": [account,software], "prov:endedAtTime": {"@value": s["createdAt"], "@type":"xsd:dateTime"}})
        comment = entity(f"urn:github:issuecomment:{s['commentId']}:sha256:{s['bodySha256']}", **{"prov:atLocation":ref(s["url"]), "prov:wasAttributedTo":account, "prov:wasGeneratedBy":submit,"lex:sha256":s["bodySha256"],"lex:updatedAt":s["updatedAt"],"prov:generatedAtTime":{"@value":s["createdAt"],"@type":"xsd:dateTime"}})
        receipt = entity("urn:sha256:"+s["receiptSha256"], **{"prov:wasDerivedFrom":comment,"lex:sha256":s["receiptSha256"]})
        version_id = "urn:lexflow:regulatory-review:"+r["id"]
        version = entity(version_id, **{"prov:wasDerivedFrom":receipt, "lex:competence":"not-verified","lex:legalApproval":"not-granted","lex:strictGate":"blocked","lex:operationalEvidence":"not-collected","lex:submissionMode":r["submissionMode"],"lex:reviewRole":form["reviewRole"]})
        for a in form["answers"]:
            q = entity(f"urn:prd:question:{a['questionId']}:{a['questionDigest']}", **{"prov:wasDerivedFrom":proj, "lex:questionId":a["questionId"],"lex:digest":a["questionDigest"]})
            entity(version_id+":answer:"+a["questionId"], **{"prov:wasDerivedFrom":version,"lex:reviewsQuestion":q,"lex:alternative":a["selectedAlternative"],"lex:disposition":a["disposition"]})
    return {"@context":{"prov":"http://www.w3.org/ns/prov#","rdfs":"http://www.w3.org/2000/01/rdf-schema#","lex":"https://github.com/DevComputaria/LexFlow#","xsd":"http://www.w3.org/2001/XMLSchema#"},"@graph":list(nodes.values())}


def build():
    manifest = json.loads(read_pinned(PINS, PIN_SHA256))
    require(manifest["schemaVersion"] == "lexflow-regulatory-review-pins/v1", "Unknown pin schema")
    pins = manifest["resolutions"]
    require([p["resolution"] for p in pins] == [16,17], "Resolution coverage")
    receipts = sorted(str(p.relative_to(ROOT)) for p in (ROOT/"reviews/reg25/receipts").glob("*.json"))
    require(receipts == sorted(p["receiptPath"] for p in pins), "Missing or unreviewed receipt")
    records = [import_receipt(read_pinned(p["receiptPath"], p["receiptSha256"]),p,manifest,read_pinned(p["catalogPath"],p["catalogSha256"])) for p in pins]
    return {"schemaVersion":"lexflow-regulatory-review-records/v1","sourceRevision":manifest["sourceRevision"],"prdRevision":manifest["prdRevision"],"pinsSha256":PIN_SHA256,"reviewStatus":"pending-independent-validation","strictGate":"blocked","records":records}, graph_for(records,manifest)


def main():
    p=argparse.ArgumentParser()
    modes=p.add_mutually_exclusive_group(required=True)
    modes.add_argument("--generate",action="store_true")
    modes.add_argument("--check",action="store_true")
    args=p.parse_args()
    export,graph=build()
    for suffix,data in ((".json",export),(".jsonld",graph)):
        path=ROOT/(OUTPUT+suffix)
        content=json_bytes(data)
        if args.generate and not path.exists():
            with path.open("xb") as f:
                f.write(content)
        else:
            require(path.read_bytes()==content, f"Stale immutable output: {path}")
    print("REG-25: 27 proposals, 2 comments; strict blocked")


if __name__ == "__main__":
    main()
