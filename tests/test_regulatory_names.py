import copy
import json
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import build_regulatory_names as names
class NamesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.index={n:names.build(n) for n in (16,17)}
    def test_exact_inventory_reproduces(self):
        lock=json.loads((ROOT/"naming/naming-lock.json").read_text())
        for n,x in self.index.items():
            p=ROOT/"naming"/f"rc{n}-name-index.json";self.assertEqual(p.read_text(),names.encode(x))
            r=next(r for r in lock["resolutions"] if r["resolution"]==n)
            self.assertEqual(r["sha256"],names.sha(p.read_bytes()))
            self.assertEqual(x["counts"]["dispositivo"],{16:173,17:47}[n])
            self.assertEqual(x["counts"]["candidato"],{16:165,17:35}[n])
            self.assertEqual(x["counts"]["regra"],{16:81,17:36}[n])
            self.assertEqual(x["counts"]["questao"],{16:16,17:13}[n])
    def test_canonical_unique_cross_act_and_delivery_separate(self):
        rows=[r for x in self.index.values() for r in x["entries"]]
        self.assertEqual(len({r["canonicalName"] for r in rows}),len(rows))
        for n,x in self.index.items():
            for r in x["entries"]:
                self.assertTrue(r["canonicalName"].startswith(f"br-bcb-cmn-rc-2025-{n:03}--"))
                self.assertEqual(r["canonicalName"],names.canonical(x["act"],r["fragmentRefs"],r["kind"],r["purpose"],r["namespace"],r["originalId"]))
            candidates=[r for r in x["entries"] if r["kind"]=="candidato"]
            reviewed=[r for r in candidates if any(y["deliveryId"]=="REG-12" for y in r.get("deliveryRefs",[]))]
            self.assertEqual(len(reviewed),{16:126,17:33}[n])
            self.assertEqual(sum(any(y.get("disposition")=="improve-partial" for y in r.get("deliveryRefs",[])) for r in reviewed),{16:5,17:2}[n])
    def test_other_act_and_year_not_collision_and_ascii(self):
        a=self.index[16]["act"];b={**a,"actYear":2026};c={**a,"type":"Instrução Normativa"}
        args=(["art-5-par-2"],"regra","Aprovação de políticas","prd","BR-123")
        self.assertEqual(names.scope(args[0]),"art-005-par-002")
        self.assertEqual(len({names.canonical(x,*args) for x in (a,b,c)}),3)
        self.assertEqual(names.scope(["art-3-caput","art-4-inc-I"]),"multidispositivo")
        self.assertEqual(names.scope([]),"geral")
        self.assertIn("--aprovacao-de-politicas--",names.canonical(a,*args))
    def test_reject_invalid_identity(self):
        a=self.index[16]["act"]
        with self.assertRaises(ValueError):names.act_key({**a,"type":"Outro"})
        with self.assertRaises(ValueError):names.act_key({**a,"number":0})
        with self.assertRaises(ValueError):names.canonical(a,["arquivo-falso"],"regra","X","prd","a")
        with self.assertRaises(ValueError):names.canonical(a,[],"tipo-inventado","X","prd","a")
        with self.assertRaises(ValueError):names.canonical(a,[],"regra","X","prd\nnovo","a")
if __name__=="__main__":unittest.main()
