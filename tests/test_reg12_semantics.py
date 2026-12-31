"""REG-12: exact source-qualified review and fail-closed delta."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import build_reg12_semantics as reg

class Reg12Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results={n:reg.build(n) for n in (16,17)}

    def test_complete_review_reproducible_and_preserves_source(self):
        lock=json.loads((ROOT/"semantic/reg12/revision-lock.json").read_text())
        for n,(model,meta) in self.results.items():
            self.assertEqual(meta,next(x for x in lock["resolutions"] if x["resolution"]==n))
            self.assertEqual(reg.sha((ROOT/meta["catalogPath"]).read_bytes()),meta["catalogSha256"])
            self.assertEqual(reg.read_yaml(ROOT/meta["catalogPath"]),model)
            old=reg.read_yaml(ROOT/meta["baselinePath"])
            self.assertEqual(old["source"],model["source"]);self.assertEqual(old["ambiguities"],model["ambiguities"])
            self.assertEqual(old["legacyRuleProjection"],model["legacyRuleProjection"])
            self.assertEqual(meta["reviewed"],{16:126,17:33}[n])
            self.assertEqual(meta["dispositions"],{16:{"improve-partial":5,"retain-partial":121},17:{"improve-partial":2,"retain-partial":31}}[n])
            self.assertEqual(model["counts"],old["counts"])
            delta={r["candidateId"] for r in meta["changes"]}
            for a,b in zip(old["formulations"],model["formulations"]):
                self.assertEqual(a["candidateId"],b["candidateId"])
                self.assertEqual(b["reviewStatus"],"pending");self.assertEqual(b["promotion"],"blocked")
                if a["candidateId"] not in delta:self.assertEqual(a,b)
                else:
                    self.assertEqual({k:v for k,v in a.items() if k not in {"formula","limitations","formalizationStatus"}},
                                     {k:v for k,v in b.items() if k not in {"formula","limitations","formalizationStatus"}})
                if n==17 and a["sourceFragment"]=="art-6-caput":self.assertEqual(a,b)

    def test_rc16_explicit_condition_and_child_clause_composition(self):
        r={x["candidateId"]:x for x in self.results[16][0]["formulations"]}
        f=r["RC16-art-5-par-2-base"]["formula"]
        self.assertEqual(f["assertion"]["op"],"all")
        self.assertEqual([x["antecedent"]["fact"] for x in f["assertion"]["operands"]],["F-REG12-CONSELHO-EXISTE","F-REG12-CONSELHO-INEXISTENTE"])
        self.assertEqual([x["consequent"]["fact"] for x in f["assertion"]["operands"]],["F-REG12-CONSELHO-APROVA","F-REG12-DIRETORIA-APROVA"])
        f=r["RC16-art-4-par-6-inc-III-base"]["formula"]
        self.assertEqual({x["fact"] for x in f["when"]["operands"]},{"F-REG12-CONTRATO-ART4PAR6","F-REG12-SERVICO-FORA-ART4"})
        for id,count in [("RC16-art-8-inc-V-base",3),("RC16-art-8-par-2-inc-III-base",3),("RC16-art-8-par-2-inc-V-base",2)]:
            f=r[id]["formula"];self.assertEqual(f["assertion"]["op"],"all");self.assertEqual(len(f["assertion"]["operands"]),count)
            self.assertEqual(f["completeness"],"partial")

    def test_rc17_absence_is_explicit_fact_not_open_world_negation(self):
        r={x["candidateId"]:x for x in self.results[17][0]["formulations"]}
        for id in ("RC17-art-3-caput-base","RC17-art-5-caput-base"):
            a=r[id];self.assertEqual(a["modality"],"prohibition")
            self.assertEqual(a["formula"]["when"]["op"],"all")
            self.assertIn("F-SEM-AUSENCIA-AUTORIZACAO-ESPECIFICA-COMPROVADA",[f["fact"] for f in a["formula"]["when"]["operands"]])
            self.assertTrue(a["ambiguityRefs"]);self.assertTrue(a["scd"]["condition"]["exceptionRefs"])
            self.assertEqual(a["formalizationStatus"],"partial")

    def test_invalid_audit_delta_rejected(self):
        n=17;delta=reg.read_yaml(ROOT/"semantic/reg12/rc17-delta.yaml")
        audit=json.loads((ROOT/"semantic/reg12/rc17-review.json").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)/"delta.yaml";a=Path(tmp)/"audit.json"
            def reject(dd,aa):
                d.write_text(reg.base.dump(dd));a.write_text(json.dumps(aa))
                with self.assertRaises(ValueError):reg.build(n,d,a)
            reject(delta,audit[:-1])
            x=copy.deepcopy(audit);x[0]["sourceFragmentIds"]=["art-inexistente"];reject(delta,x)
            x=copy.deepcopy(audit);x[0]["remainingLimitations"]=[];reject(delta,x)
            x=copy.deepcopy(delta);x["concepts"]["C-INST"]={"designation":"x","definition":"x"};reject(x,audit)
            x=copy.deepcopy(delta);x["formulations"]["RC17-art-3-caput-base"]["completeness"]="structured-draft";reject(x,audit)
            protected=next(r for r in self.results[17][0]["formulations"] if r["sourceFragment"]=="art-6-caput")
            x=copy.deepcopy(delta);x["formulations"][protected["candidateId"]]=protected["formula"];reject(x,audit)

if __name__=="__main__":unittest.main()
