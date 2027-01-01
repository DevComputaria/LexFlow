import copy
import json
import sys
import unittest
from pathlib import Path

from rdflib import Graph, Namespace, RDF, URIRef

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import build_regulatory_reviews as r


class RegulatoryReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest=json.loads(r.read_pinned(r.PINS,r.PIN_SHA256))
        cls.pin=cls.manifest["resolutions"][0]
        cls.raw=r.read_pinned(cls.pin["receiptPath"],cls.pin["receiptSha256"])
        cls.catalog=r.read_pinned(cls.pin["catalogPath"],cls.pin["catalogSha256"])

    def test_pinned_batches(self):
        export,graph=r.build()
        self.assertEqual([len(x["form"]["answers"]) for x in export["records"]],[16,11])
        self.assertEqual(export["strictGate"],"blocked")
        self.assertEqual(len({q["questionId"] for x in export["records"] for q in x["form"]["answers"]}),27)
        self.assertTrue(all(x["competence"]=="not-verified" and x["legalApproval"]=="not-granted" and x["operationalEvidence"]=="not-collected" for x in export["records"]))
        for suffix,obj in ((".json",export),(".jsonld",graph)):
            self.assertEqual((r.ROOT/(r.OUTPUT+suffix)).read_bytes(),r.json_bytes(obj))

    def test_graph(self):
        export,graph=r.build()
        rdf=Graph().parse(data=json.dumps(graph),format="json-ld")
        prov=Namespace("http://www.w3.org/ns/prov#")
        lex=Namespace("https://github.com/DevComputaria/LexFlow#")
        self.assertEqual(len(list(rdf.subjects(RDF.type,prov.Activity))),2)
        self.assertEqual(len(list(rdf.triples((None,lex.reviewsQuestion,None)))),27)
        for item in export["records"]:
            s=item["source"]
            comment=URIRef(f"urn:github:issuecomment:{s['commentId']}:sha256:{s['bodySha256']}")
            self.assertIn((comment,prov.wasAttributedTo,URIRef(f"urn:github:account:{s['account']['id']}")),rdf)
        ids={x["@id"] for x in graph["@graph"]}
        self.assertEqual(len(ids),len(graph["@graph"]))
        for node in graph["@graph"]:
            for key,val in node.items():
                if key=="prov:atLocation":continue
                for ref in val if isinstance(val,list) else [val]:
                    if isinstance(ref,dict) and "@id" in ref:self.assertIn(ref["@id"],ids)

    def test_raw_tamper(self):
        with self.assertRaisesRegex(ValueError,"Receipt digest"):
            r.import_receipt(self.raw+b" ",self.pin,self.manifest,self.catalog)

    def mutate(self, edit, message):
        # Rehash attacker-modified inputs to exercise semantic checks independently
        # of the outer immutable pin.
        receipt=json.loads(self.raw)
        pin=copy.deepcopy(self.pin)
        edit(receipt)
        receipt["bodySha256"]=r.sha(receipt["body"].encode())
        pin["bodySha256"]=receipt["bodySha256"]
        pin["receiptPath"]=f"reviews/reg25/receipts/{receipt['commentId']}-{receipt['bodySha256']}.json"
        raw=r.json_bytes(receipt)
        pin["receiptSha256"]=r.sha(raw)
        with self.assertRaisesRegex(ValueError,message):
            r.import_receipt(raw,pin,self.manifest,self.catalog)

    def test_edits_require_new_version(self):
        self.mutate(lambda x:x.update(updatedAt="2027-01-02T00:00:00Z"),"Edited comment")

    def test_wrong_revision(self):
        self.mutate(lambda x:x.update(body=x["body"].replace(self.manifest["prdRevision"],"0"*40)),"Wrong source")

    def test_stale_target(self):
        d=self.pin["questions"][0]["digest"]
        self.mutate(lambda x:x.update(body=x["body"].replace(d,"sha256:"+"0"*64)),"Stale question")

    def test_duplicate_key(self):
        self.mutate(lambda x:x.update(body=x["body"].replace("resolution: 16","resolution: 16\nresolution: 16")),"Duplicate")

    def test_unverified_role(self):
        self.mutate(lambda x:x.update(body=x["body"].replace("authorityVerificationRef: null","authorityVerificationRef: fake")),"Authority")

    def test_evidence_injection(self):
        self.mutate(lambda x:x.update(body=x["body"].replace("evidenceReferences: []","evidenceReferences: [fake]",1)),"Operational evidence")

    def test_legal_promotion(self):
        self.mutate(lambda x:x.update(body=x["body"].replace("disposition: recomendar","disposition: admitido",1)),"Non-technical")

    def test_alternative_mismatch(self):
        self.mutate(lambda x:x.update(body=x["body"].replace("selectedAlternative: A","selectedAlternative: B",1)),"Alternative text")

    def test_wrong_comment_url(self):
        self.mutate(lambda x:x.update(url=x["url"]+"-fake"),"Wrong comment URL")

    def test_catalog_mismatch(self):
        with self.assertRaisesRegex(ValueError,"Catalog digest"):
            r.verify_catalog(self.pin,self.catalog+b" ")
