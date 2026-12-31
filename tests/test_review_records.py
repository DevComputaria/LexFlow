"""REG-10 submitted review records and provenance assertions."""
import json
from pathlib import Path
import unittest
from rdflib import Graph, RDF, Namespace, URIRef

ROOT=Path(__file__).resolve().parents[1]
PROV=Namespace("http://www.w3.org/ns/prov#")
LEX=Namespace("https://github.com/DevComputaria/LexFlow#")

class ReviewRecordsTests(unittest.TestCase):
    def setUp(self):
        self.payload=json.loads((ROOT/"preview-ui/src/data/review-rc17-art6-records.json").read_text())
        file=ROOT/"preview-ui/public/provenance/rc17-art6-reviews.jsonld"
        self.assertEqual(json.loads(file.read_text()),self.payload["provenance"])
        self.graph=Graph().parse(file,format="json-ld")

    def test_actual_public_comment_and_account_lineage(self):
        account=URIRef("urn:github:account:16365313")
        self.assertIn((account,RDF.type,PROV.Agent),self.graph)
        for r in self.payload["records"]:
            source=r["source"]
            uri=URIRef(source["url"])
            entities=list(self.graph.subjects(PROV.atLocation,uri))
            self.assertEqual(len(entities),1)
            c=entities[0]
            self.assertIn((c,PROV.wasAttributedTo,account),self.graph)
            self.assertEqual(str(self.graph.value(c,LEX.sha256)),source["bodySha256"])
            activity=self.graph.value(c,PROV.wasGeneratedBy)
            self.assertIn((activity,RDF.type,PROV.Activity),self.graph)
            self.assertIn((activity,PROV.wasAssociatedWith,account),self.graph)
            self.assertTrue(list(self.graph.subjects(PROV.wasDerivedFrom,c)))
        self.assertEqual(len(list(self.graph.subjects(RDF.type,PROV.Activity))),3)
        self.assertFalse(list(self.graph.subjects(RDF.type,PROV.Person)))

    def test_no_promotion_and_four_conditional_two_inconclusive(self):
        self.assertEqual(self.payload["strictGate"],"blocked")
        self.assertEqual(self.payload["operationalEvidence"],"not-collected")
        self.assertEqual([r["competence"] for r in self.payload["records"]],["not-verified"]*2)
        legal=self.payload["records"][1]["form"]["answers"]
        self.assertEqual([r["conclusion"] for r in legal].count("condicional"),4)
        self.assertEqual([r["conclusion"] for r in legal].count("inconclusivo"),2)
        self.assertEqual([r["legalApproval"] for r in self.payload["records"]],["not-granted"]*2)
        self.assertTrue(all(str(x)!="approved" for x in self.graph.objects(None,LEX.legalApproval)))

if __name__=="__main__":
    unittest.main()
