from __future__ import annotations

import copy
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import build_normative_catalog as builder

class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogs={n:builder.build(n) for n in (16,17)}
        schema=json.loads((ROOT/"normative/catalog.schema.json").read_text())
        Draft202012Validator.check_schema(schema)
        cls.validator=Draft202012Validator(schema)

    def test_all_fragments_and_legacy_ids_preserved(self):
        for n,c in self.catalogs.items():
            self.validator.validate(c)
            self.assertEqual(c,yaml.safe_load((ROOT/f"normative/catalogs/rc{n}-normative-catalog.yaml").read_text()))
            self.assertEqual(len(c["clauses"]),{16:173,17:47}[n])
            ids={r for f in c["clauses"] for r in f["legacyRuleIds"]}
            self.assertEqual(ids,{p.stem for p in (ROOT/f"bcb-rc-{n}-28-11-2025/sbvr").glob("*.yaml")})
            self.assertEqual(len(c["ruleCandidates"]),c["candidateRuleCount"])
            self.assertEqual(len(c["ambiguities"]),c["ambiguityCount"])
            self.assertTrue(all(a["reviewStatus"]=="pending" and a["blockingReview"] for a in c["ambiguities"]))
            self.assertTrue(all(r["formalization"]=="not-formalized" for r in c["ruleCandidates"]))

    def test_source_identity_and_every_hash(self):
        for n,c in self.catalogs.items():
            source=c["source"]
            self.assertEqual(source["navigatorCommit"],"d90a70467029428b11d4e0d101d40e6b4a8b9c98")
            clauses={f["id"]:f for f in c["clauses"]}
            for f in c["clauses"]:
                self.assertEqual(builder.sha(f["sourceText"]),f["sourceTextSha256"])
                self.assertTrue(f["sourceLocator"].endswith("#"+f["id"]))
                if f["parent"]:
                    self.assertIn(f["id"],clauses[f["parent"]]["children"])
                if f["classification"] in {"definition","scope","legal-effect","condition","exception","context"}:
                    self.assertIsNone(f["modality"])

    def test_rc16_exact_exception_and_contract_terms(self):
        c=self.catalogs[16]; r={r["id"]:r for r in c["ruleCandidates"]}
        for i in ["II","III","IV","V"]:
            self.assertIn("art-6-par-unico",r["RC16-art-6-inc-"+i+"-base"]["exceptionRefs"])
        self.assertNotIn("art-6-par-unico",r["RC16-art-6-inc-VI-base"]["exceptionRefs"])
        for i in ("XI","XIV","XV"):
            self.assertEqual(r[f"RC16-art-8-inc-{i}-base"]["modality"],"obligation")
        atom=r["RC16-art-8-inc-XI-embedded"]
        self.assertEqual(atom["modality"],"prohibition")
        self.assertEqual(atom["scope"],"embedded-contract-term")
        self.assertEqual(atom["parentCandidate"],"RC16-art-8-inc-XI-base")
        self.assertEqual(r["RC16-art-10-par-3-scr-access"]["modality"],"prohibition")
        self.assertEqual(r["RC16-art-10-par-3-scr-data"]["modality"],"prohibition")
        self.assertEqual(r["RC16-art-10-par-3-secrecy"]["modality"],"obligation")

    def test_rc17_conditional_permissions_and_connectors_not_inferred(self):
        c=self.catalogs[17]; clauses={f["id"]:f for f in c["clauses"]}
        r={r["id"]:r for r in c["ruleCandidates"]}
        self.assertEqual(r["RC17-art-3-par-1-base"]["conditionRefs"],["art-3-par-1-inc-I","art-3-par-1-inc-II"])
        self.assertEqual(clauses["art-3-par-1-inc-I"]["surfaceConnectiveAfter"],"e")
        self.assertEqual(clauses["art-8-inc-I"]["surfaceConnectiveAfter"],"e")
        self.assertEqual(clauses["art-8-inc-II"]["classification"],"condition")
        self.assertFalse(clauses["art-8-inc-II"]["candidateRuleIds"])
        self.assertIn("RC17-A-11",r["RC17-art-8-caput-base"]["ambiguityRefs"])
        self.assertIn("art-8-par-2-inc-I",r["RC17-art-8-caput-base"]["exceptionRefs"])
        self.assertFalse(r["RC17-art-9-par-2-inc-II-prepare"]["exceptionRefs"])

    def test_all_19_legacy_and_10_new_ambiguities(self):
        for n,c in self.catalogs.items():
            original=[q for q in c["ambiguities"] if q["origin"]=="lexflow-existing"]
            added=[q for q in c["ambiguities"] if q["origin"]=="reg03-review-candidate"]
            self.assertEqual(len(original),{16:10,17:9}[n])
            self.assertEqual(len(added),{16:6,17:4}[n])
            self.assertTrue(all(q["sourceOccurrences"] for q in original))
            self.assertTrue(all(len(q["reviewAlternatives"])>=2 and q["fragmentRefs"] for q in c["ambiguities"]))

    def mutate(self,filename,transform):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);shutil.copytree(builder.INPUT,p/"inputs")
            target=p/"inputs"/filename
            target.write_text(transform(target.read_text()))
            with self.assertRaises(ValueError):
                builder.build(16,input_dir=p/"inputs")

    def test_missing_classification_fails(self):
        self.mutate("rc16-clauses.psv", lambda t:"\n".join(l for l in t.splitlines() if not l.startswith("art-6-inc-VI|")))

    def test_mutation_source_hash_fails(self):
        def mutate(t):
            obj=json.loads(t);obj["fragments"][0]["textSha256"]="0"*64
            return json.dumps(obj)
        self.mutate("rc16-source-lock.json",mutate)

    def test_mutation_parent_hierarchy_fails(self):
        def mutate(t):
            obj=json.loads(t)
            next(f for f in obj["fragments"] if f["id"]=="art-3-inc-I")["parent"]="art-2-caput"
            return json.dumps(obj)
        self.mutate("rc16-source-lock.json",mutate)

    def test_missing_legacy_ambiguity_fails(self):
        self.mutate("rc16-ambiguities.psv",lambda t:"\n".join(l for l in t.splitlines() if not l.startswith("A-01|")))

    def test_invalid_relation_target_fails(self):
        self.mutate("rc16-relations.psv",lambda t:t.replace("art-6-inc-II,", "art-999-caput,",1))

    def test_no_approval_or_formal_claim(self):
        bad=copy.deepcopy(self.catalogs[16]);bad["ruleCandidates"][0]["reviewStatus"]="approved"
        self.assertFalse(self.validator.is_valid(bad))

if __name__=="__main__":
    unittest.main()
