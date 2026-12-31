import copy
import json
import sys
import unittest
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import build_sbvr_semantics as b

class SemanticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models={n:b.build(n) for n in (16,17)}
        schema=json.loads((ROOT/"semantic/sbvr-profile.schema.json").read_text())
        Draft202012Validator.check_schema(schema)
        cls.validator=Draft202012Validator(schema)

    def test_complete_inventory_and_review_gate(self):
        for n,c in self.models.items():
            self.validator.validate(c)
            self.assertEqual(c,yaml.safe_load((ROOT/f"semantic/catalogs/rc{n}-sbvr.yaml").read_text()))
            self.assertEqual(c["counts"]["candidates"],{16:165,17:35}[n])
            self.assertEqual(c["counts"]["legacyRules"],{16:81,17:36}[n])
            self.assertEqual(c["counts"]["ambiguities"],{16:16,17:13}[n])
            self.assertEqual(len(c["vocabulary"]["legacyFactReadings"]),{16:10,17:13}[n])
            self.assertTrue(all(f["promotion"]=="blocked" and f["reviewStatus"]=="pending" for f in c["formulations"]))
            self.assertEqual(c["counts"]["typedFormulations"]+c["counts"]["reviewRequired"],c["counts"]["candidates"])
            self.assertEqual(c["counts"]["partial"]+c["counts"]["structuredDraft"],c["counts"]["typedFormulations"])

    def test_no_generic_legacy_demand_and_reproducible_projection(self):
        for n,c in self.models.items():
            b.process_legacy(n,c,True)
            for r in c["legacyRuleProjection"]:
                p=ROOT/f"bcb-rc-{n}-28-11-2025/sbvr/{r['id']}.yaml"
                d=yaml.safe_load(p.read_text())["sbvr"]["scd"]
                self.assertNotIn("cumprimento_da_regra",b.dump(d["demand"]))
                self.assertIs(d["demand"]["contextOnly"],not r["legacyDemandProjection"]["actions"])
                self.assertNotIn("Aplicar condicoes expressas",b.dump(d["condition"]))

    def test_context_not_invented_demand_and_rc17_ambiguity_preserved(self):
        for n in (16,17):
            rules={r["id"]:r for r in self.models[n]["legacyRuleProjection"]}
            self.assertTrue(rules[f"bcb-rc-{n}-r01"]["legacyDemandProjection"]["contextOnly"])
        r={f["candidateId"]:f for f in self.models[17]["formulations"]}["RC17-art-8-caput-base"]
        self.assertIsNone(r["formula"])
        self.assertIn("RC17-A-11",r["ambiguityRefs"])
        self.assertEqual(r["formalizationStatus"],"review-required")

    def test_typed_role_binding_rejects_wrong_concept(self):
        c=self.models[17]; x=next(f for f in c["formulations"] if f["formula"] and len(f["formula"]["quantifiers"])>1)
        cat=yaml.safe_load((ROOT/"normative/catalogs/rc17-normative-catalog.yaml").read_text())
        candidate=next(q for q in cat["ruleCandidates"] if q["id"]==x["candidateId"])
        formula=copy.deepcopy(x["formula"]);formula["quantifiers"][0]["concept"]="NO-SUCH-CONCEPT"
        with self.assertRaisesRegex(ValueError,"undefined concept"):
            b.check_formula(formula,c["vocabulary"]["typedConcepts"],c["vocabulary"]["typedFactTypes"],candidate,{q["id"] for q in cat["clauses"]})

    def test_no_unbound_or_extra_roles(self):
        f={"quantifiers":[{"kind":"forall","variable":"x","concept":"C"}],
           "assertion":{"op":"fact","fact":"F","bindings":{"role":"y"}},"completeness":"structured-draft","limitations":[]}
        cand={"ambiguityRefs":[],"conditionRefs":[],"exceptionRefs":[],"conditionText":None,"granularity":"leaf-candidate","sourceFragment":"art-1-caput"}
        with self.assertRaisesRegex(ValueError,"unbound or ill-typed"):
            b.check_formula(f,{"C":{}},{"F":{"roles":{"role":"C"}}},cand,{"art-1-caput"})
        f["assertion"]["bindings"]={"role":"x","extra":"x"}
        with self.assertRaisesRegex(ValueError,"missing or extra"):
            b.check_formula(f,{"C":{}},{"F":{"roles":{"role":"C"}}},cand,{"art-1-caput"})

    def test_unresolved_exception_or_ambiguity_cannot_be_complete(self):
        f={"quantifiers":[{"kind":"forall","variable":"x","concept":"C"}],"assertion":{"op":"fact","fact":"F","bindings":{"r":"x"}},"completeness":"structured-draft","limitations":[]}
        cand={"ambiguityRefs":[],"conditionRefs":[],"exceptionRefs":["art-2-caput"],"conditionText":None,"granularity":"leaf-candidate","sourceFragment":"art-1-caput"}
        with self.assertRaisesRegex(ValueError,"exception dropped"):
            b.check_formula(f,{"C":{}},{"F":{"roles":{"r":"C"}}},cand,{"art-1-caput","art-2-caput"})
        cand["ambiguityRefs"]=["A"]
        with self.assertRaisesRegex(ValueError,"blocked ambiguity"):
            b.check_formula(f,{"C":{}},{"F":{"roles":{"r":"C"}}},cand,{"art-1-caput","art-2-caput"})

    def test_temporal_records_keep_explicit_markers(self):
        for n,m in self.models.items():
            rows=[t for f in m["formulations"] for t in f["temporal"]]
            self.assertGreater(len(rows),0)
            req={"P30D","P5Y","P10Y","P1Y"} if n==16 else {"P90D","P120D","P1Y"}
            self.assertTrue(req<={r["amount"] for r in rows})
        bad={"relation":"minimum","amount":"5years","event":"extinction","date":None,"evidenceFragment":"art-21-inc-I","note":"x"}
        with self.assertRaisesRegex(ValueError,"duration"):
            b.validate_temporal([bad],{"art-21-inc-I"})

    def test_schema_rejects_legal_approval(self):
        c=copy.deepcopy(self.models[17]);c["formulations"][0]["promotion"]="approved"
        self.assertFalse(self.validator.is_valid(c))
