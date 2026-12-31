"""REG-09 RDF serialization and PROV-O domain/range regression checks."""
import hashlib
import json
from pathlib import Path
import unittest
from rdflib import Graph, Namespace, RDF, URIRef

ROOT = Path(__file__).resolve().parents[1]
PROV = Namespace("http://www.w3.org/ns/prov#")
LEX = Namespace("https://github.com/DevComputaria/LexFlow#")

class ReviewProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.bundle = json.loads((ROOT / "preview-ui/src/data/review-rc17-art6.json").read_text())
        file = ROOT / "preview-ui/public/provenance/rc17-art6.jsonld"
        self.assertEqual(json.loads(file.read_text()), self.bundle["provenance"])
        self.graph = Graph().parse(file, format="json-ld")

    def test_graph_parses_and_has_versioned_source_entities(self):
        self.assertGreater(len(self.graph), 100)
        for source in self.bundle["sources"]:
            ids = list(self.graph.subjects(PROV.atLocation, URIRef(source["url"])))
            self.assertEqual(len(ids), 1)
            entity = ids[0]
            self.assertIn((entity, RDF.type, PROV.Entity), self.graph)
            self.assertEqual(str(self.graph.value(entity, LEX.sha256)), source["sha256"])
            self.assertEqual(str(self.graph.value(entity, LEX.revision)), source["revision"])
        self.assertEqual(hashlib.sha256(self.bundle["source"]["text"].encode()).hexdigest(),
                         self.bundle["source"]["textSha256"])

    def test_prov_relations_have_typed_endpoints(self):
        for predicate, domain, range_type in (
            (PROV.wasDerivedFrom, PROV.Entity, PROV.Entity),
            (PROV.used, PROV.Activity, PROV.Entity),
            (PROV.wasGeneratedBy, PROV.Entity, PROV.Activity),
            (PROV.wasAssociatedWith, PROV.Activity, PROV.SoftwareAgent),
        ):
            pairs = list(self.graph.subject_objects(predicate))
            self.assertTrue(pairs)
            for subject, obj in pairs:
                self.assertIn((subject, RDF.type, domain), self.graph)
                self.assertIn((obj, RDF.type, range_type), self.graph)

    def test_no_fabricated_execution_or_review_agents(self):
        self.assertEqual(len(list(self.graph.subjects(RDF.type, PROV.Activity))), 1)
        self.assertEqual(len(list(self.graph.subjects(RDF.type, PROV.SoftwareAgent))), 1)
        self.assertFalse(list(self.graph.subjects(RDF.type, PROV.Person)))
        self.assertFalse(list(self.graph.triples((None, PROV.generatedAtTime, None))))
        self.assertEqual(self.bundle["operationalEvidence"], "not-collected")
        self.assertEqual(self.bundle["strictReview"], "blocked")
        self.assertEqual(len(list(self.graph.subjects(LEX.caseKind, None))), 3)

if __name__ == "__main__":
    unittest.main()
