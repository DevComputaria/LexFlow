"""REG-11 preserves historical catalogs while formalizing the explicit delta."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import build_reg11_semantics as reg
import build_sbvr_semantics as base

class Reg11Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results={n:reg.build(n) for n in (16,17)}

    def test_versioned_catalogs_and_lock_reproduce(self):
        lock=json.loads((ROOT/"semantic/reg11/revision-lock.json").read_text())
        self.assertEqual(lock["revision"],"reg11")
        for n,(m,r) in self.results.items():
            self.assertEqual(m,reg.read_yaml(ROOT/r["catalogPath"]))
            self.assertEqual(reg.sha((ROOT/r["catalogPath"]).read_bytes()),r["catalogSha256"])
            self.assertEqual(r,next(x for x in lock["resolutions"] if x["resolution"]==n))
            self.assertEqual(r["newPartialFormulas"],{16:24,17:1}[n])
            self.assertEqual(r["remainingWithoutFormula"],{16:3,17:0}[n])
            self.assertTrue(all(x["promotion"]=="blocked" and x["reviewStatus"]=="pending" for x in m["formulations"]))
            self.assertEqual(m["counts"]["ambiguities"],{16:16,17:13}[n])
    def test_existing_formulations_and_historical_source_preserved(self):
        for n,(m,_) in self.results.items():
            old=reg.read_yaml(ROOT/f"semantic/catalogs/rc{n}-sbvr.yaml")
            by={x["candidateId"]:x for x in m["formulations"]}
            self.assertEqual(m["source"],old["source"])
            self.assertEqual(m["ambiguities"],old["ambiguities"])
            self.assertEqual(m["legacyRuleProjection"],old["legacyRuleProjection"])
            for x in old["formulations"]:
                if x["formula"]:self.assertEqual(by[x["candidateId"]],x)
                self.assertEqual(by[x["candidateId"]]["temporal"],x["temporal"])
                self.assertEqual(by[x["candidateId"]]["scd"],x["scd"])
    def test_rc17_art8_partial_requires_reviewed_input_not_composition(self):
        m,_=self.results[17]
        r=next(x for x in m["formulations"] if x["candidateId"]=="RC17-art-8-caput-base")
        f=r["formula"]
        self.assertEqual(r["modality"],"prohibition")
        self.assertEqual(r["formalizationStatus"],"partial")
        self.assertIn("RC17-A-11",r["ambiguityRefs"])
        self.assertEqual(f["assertion"]["fact"],"F-ART8-FIRMA-VINCULO")
        self.assertIn("F-ART8-INCISOS-ENQUADRAMENTO",[x["fact"] for x in f["when"]["operands"]])
        self.assertEqual({x["fact"] for x in f["unless"]["operands"]},{"F-ART8-EXCECAO-I","F-ART8-EXCECAO-II"})
        self.assertFalse(any(x["fact"] in {"F-ART8-INC-I","F-ART8-INC-II"} for x in f["when"]["operands"]))
    def test_rc16_remaining_three_explicit_not_silent(self):
        rows=[x for x in self.results[16][0]["formulations"] if x["formula"] is None]
        self.assertEqual({x["candidateId"] for x in rows},{"RC16-art-2-caput-base","RC16-art-19-caput-base","RC16-art-24-caput-base"})
        self.assertTrue(all(x["limitations"] and "Sem formulação lógica tipada aprovada" not in x["limitations"][0] for x in rows))
    def test_reject_mutations_of_delta_and_audit(self):
        n=17
        delta=reg.read_yaml(ROOT/"semantic/reg11/rc17-delta.yaml")
        audit=reg.read_json(ROOT/"semantic/reg11/rc17-audit.json")
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)/"delta.yaml";a=Path(tmp)/"audit.json"
            def reject(dd,aa):
                d.write_text(base.dump(dd));a.write_text(json.dumps(aa))
                with self.assertRaises((ValueError,AssertionError)):reg.build(n,d,a)
            x=copy.deepcopy(delta);x["concepts"]["C-INST"]={"designation":"x","definition":"alterado"};reject(x,audit)
            x=copy.deepcopy(delta);x["formulations"]["RC17-art-8-caput-base"]["completeness"]="structured-draft";reject(x,audit)
            x=copy.deepcopy(audit);x[0]["sourceFragmentIds"]=["art-999"];reject(delta,x)
            reject(delta,[])
            x=copy.deepcopy(delta);x["formulations"]["RC17-art-8-caput-base"]["assertion"]["bindings"]["instituicao"]="y";reject(x,audit)

if __name__=="__main__":unittest.main()
