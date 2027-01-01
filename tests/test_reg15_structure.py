"""REG15 structural coverage and review-matrix integrity."""
import copy
import json
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import build_reg15_structure as reg
class Reg15Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.models={n:reg.build(n) for n in (16,17)}
    def test_pinned_exact_outputs_and_matrix_counts(self):
        lock=json.loads((ROOT/"semantic/reg15/revision-lock.json").read_text())
        for n,x in self.models.items():
            row=next(r for r in lock["resolutions"] if r["resolution"]==n)
            b=(ROOT/row["path"]).read_bytes()
            self.assertEqual(b.decode(),reg.serial(x));self.assertEqual(reg.sha(b),row["sha256"])
            self.assertEqual(x["counts"]["partialReviewed"],{16:126,17:33}[n])
            self.assertEqual(x["counts"]["normativeRelations"],{16:29,17:24}[n])
            self.assertEqual(x["strictGate"],"blocked")
            self.assertTrue(all(r["reviewStatus"]=="pending" and r["promotion"]=="blocked" and not r["executableCompliance"] for r in x["residualMatrix"]))
    def test_art2_corpus_reference_not_conjunction(self):
        rows={r["candidateId"]:r for r in self.models[16]["compoundReferences"]}
        r=rows["RC16-art-2-caput-base"];self.assertEqual(r["representation"],"normative-reference")
        self.assertEqual(r["edges"],[]);self.assertIsNone(r["formula"]);self.assertFalse(r["executable"])
        self.assertEqual(r["corpusReference"]["catalogSha256"],reg.PINS[16]["normative/catalogs/rc16-normative-catalog.yaml"])
    def test_art19_and_art24_distinct_scopes_modality_preserved(self):
        r={x["candidateId"]:x for x in self.models[16]["compoundReferences"]}
        self.assertEqual([e["target"]["modality"] for e in r["RC16-art-19-caput-base"]["edges"]],["prohibition","prohibition"])
        edges=r["RC16-art-24-caput-base"]["edges"]
        self.assertEqual([e["target"]["modality"] for e in edges],["permission","permission","obligation"])
        self.assertEqual(edges[-1]["relation"],"procedural-precondition-reference")
        self.assertTrue(all(e["nonExecutable"] for e in edges))
        self.assertTrue(all(x["formalizationStatus"]=="review-required" and x["formula"] is None for x in r.values()))
    def test_exception_scope_not_flattened(self):
        rel=self.models[16]["normativeRelations"]
        x=next(r for r in rel if r["from"]=="art-6-par-unico" and r["relation"]=="exception-to")
        self.assertEqual(x["to"],["art-6-inc-II","art-6-inc-III","art-6-inc-IV","art-6-inc-V"])
        self.assertTrue(any(r["relation"]=="exception-within" and r["from"]=="art-6-inc-VI" for r in rel))
    def test_reject_fabricated_edges_modalities_and_promotion(self):
        x=self.models[16]
        for change in [lambda a:next(r for r in a["compoundReferences"] if r["candidateId"]=="RC16-art-19-caput-base")["edges"].pop(),
            lambda a:next(r for r in a["compoundReferences"] if r["candidateId"]=="RC16-art-24-caput-base")["edges"][-1]["target"].update(modality="permission"),
            lambda a:next(r for r in a["compoundReferences"] if r["candidateId"]=="RC16-art-2-caput-base").update(formula={"op":"fact"}),
            lambda a:a["residualMatrix"][0].update(promotion="approved"),
            lambda a:a["residualMatrix"].pop(),lambda a:a["normativeRelations"].pop(),
            lambda a:a["residualMatrix"][0]["source"].update(sourceTextSha256="0"*64)]:
            b=copy.deepcopy(x);change(b)
            with self.assertRaises(ValueError):reg.validate(16,b)
    def test_reject_source_pin_drift(self):
        with self.assertRaises(ValueError):reg.pinned("semantic/reg12/revision-lock.json","0"*64)
if __name__=="__main__":unittest.main()
