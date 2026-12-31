"""Regression tests for REG-01, independent of network and legal interpretation."""
import copy
import hashlib
import html
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from regulatory_structure import build, iter_fragments
from verify_official_snapshot import verify

# SHA-256 of the ordered stable locators in the pre-REG-01 tracked JSON.
BASELINE = {
    16: (173, "a40be9d7fd916f657c1b3f104e0dc4086a1073a52e824551fdc05794d5d3fde0"),
    17: (47, "4cc1f600ec971ab403fca88f1f06a84ce771b8da2f1cffd2fad3090f2868553c"),
}
CONNECTORS_17 = (
    "art-1-par-unico-inc-II", "art-3-par-1-inc-I", "art-7-inc-II",
    "art-8-inc-I", "art-8-par-2-inc-I", "art-9-par-2-inc-I",
    "art-9-par-4-inc-I", "art-10-inc-I",
)
# Independent one-line transcription oracle for this checked-in corpus.
SOURCE_LINE = re.compile(r"^(?:Art\.\s+\d+[º.]|§\s+\d+º?|Parágrafo único\.|"
                         r"[IVXLCDM]+ -|[a-z]\)|\d+\.)\s+(.*)$")


def files(n):
    folder = ROOT / f"bcb-rc-{n}-28-11-2025"
    return folder / "resolucao-completa.md", folder / f"rc{n}-estrutura-detalhada.json", folder / f"build_json_rc{n}.py"


def source_text(n):
    return files(n)[0].read_text(encoding="utf-8")


def expected_text(source):
    return [m[1] for line in source.splitlines() if (m := SOURCE_LINE.match(line.strip()))]


def fake_snapshot(n, source):
    return {"conteudo": [{"Id": 52750+n, "Numero": n, "Data": "2025-11-28T13:32:00Z",
                          "Tipo": "Resolução Conjunta",
                          "Texto": "".join("<p>"+html.escape(line)+"</p>" for line in source.splitlines())}]}


class FidelityTests(unittest.TestCase):
    def test_all_220_labels_and_texts(self):
        for n, (count, digest) in BASELINE.items():
            with self.subTest(n=n):
                source = source_text(n)
                data = build(source, n)
                units = list(iter_fragments(data))
                self.assertEqual(len(units), count)
                self.assertEqual(hashlib.sha256("\n".join(id_ for id_, _ in units).encode()).hexdigest(), digest)
                self.assertEqual([text for _, text in units], expected_text(source))
                self.assertEqual(data, json.loads(files(n)[1].read_text(encoding="utf-8")))

    def test_preview_data_matches_structured_sources(self):
        preview = json.loads((ROOT / "preview-ui/src/data/regulatory-data.json").read_text(encoding="utf-8"))
        self.assertEqual(len(preview["documentos"]), 2)
        self.assertEqual(len(preview["regras"]), 117)
        expected_ids = {file.stem for n in BASELINE for file in files(n)[0].parent.joinpath("sbvr").glob("*.yaml")}
        self.assertEqual(len(expected_ids), 117)
        self.assertEqual({r["id"] for r in preview["regras"]}, expected_ids)
        for n in BASELINE:
            canonical = json.loads(files(n)[1].read_text(encoding="utf-8"))
            document = next(d for d in preview["documentos"] if d["id"] == f"bcb-rc-{n}")
            self.assertEqual(document["estrutura"], canonical["estrutura"])
            self.assertEqual(document["norma"], canonical["norma"])

    def test_signature_and_metadata_are_not_normative(self):
        for n, last in ((16, 25), (17, 14)):
            with self.subTest(n=n):
                data = build(source_text(n), n)
                body = dict(iter_fragments(data))
                self.assertEqual(body[f"art-{last}-caput"], "Esta Resolução Conjunta entra em vigor na data de sua publicação.")
                self.assertEqual(len(data["assinaturas"]), 1)
                self.assertTrue(data["publicacao"]["dou"].startswith("1º/12/2025"))
                for text in body.values():
                    self.assertNotIn("GABRIEL MURICCA", text)
                    self.assertNotIn("Publicada no DOU", text)

    def test_rc17_eight_connectors_and_original_ordinals(self):
        units = dict(iter_fragments(build(source_text(17), 17)))
        for id_ in CONNECTORS_17:
            self.assertTrue(units[id_].endswith("; e"), id_)
        self.assertIn("nº 4.935", units["art-13-caput"])
        self.assertIn("§ 1º", units["art-9-par-2"])

    def test_check_mode_fails_on_mutated_artifact_without_writing(self):
        for n in BASELINE:
            _, output, script = files(n)
            with self.subTest(n=n), tempfile.TemporaryDirectory() as d:
                target = Path(d) / "structure.json"
                target.write_text("{}", encoding="utf-8")
                cmd = [sys.executable, str(script), "--output", str(target)]
                changed = subprocess.run([*cmd, "--check"], cwd=d, capture_output=True)
                self.assertNotEqual(changed.returncode, 0)
                self.assertEqual(target.read_text(), "{}")
                subprocess.run(cmd, cwd=d, check=True, capture_output=True)
                self.assertEqual(target.read_bytes(), output.read_bytes())
                subprocess.run([*cmd, "--check"], cwd=d, check=True, capture_output=True)

    def test_missing_signature_and_duplicate_provision_rejected(self):
        source = source_text(16)
        with self.assertRaises(ValueError):
            build(source.replace("GABRIEL MURICCA GALÍPOLO", "UNKNOWN"), 16)
        with self.assertRaises(ValueError):
            build(source.replace("CAPÍTULO II", "Art. 1º Texto duplicado.\n\nCAPÍTULO II", 1), 16)

    def test_missing_fragment_rejected(self):
        source = source_text(17)
        # Remove a complete labelled inciso (no fallback to same article).
        source = re.sub(r"(?m)^III - o conglomerado prudencial[^\n]*\n", "", source, count=1)
        self.assertNotIn("III - o conglomerado prudencial", source)
        with self.assertRaises(ValueError):
            build(source, 17)

    def test_mismatched_source_identity_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "identity mismatch"):
            build17 = build(source_text(17), 17)
            verify(fake_snapshot(16, source_text(16)), build17, 17)

    def test_official_comparison_detects_conjunction_loss(self):
        source = source_text(17)
        data = build(source, 17)
        self.assertEqual(verify(fake_snapshot(17, source), data, 17), 47)
        mutation = copy.deepcopy(data)
        art1 = mutation["estrutura"]["capitulos"][0]["artigos"][0]
        node = art1["paragrafos"][0]["incisos"][1]
        self.assertTrue(node["texto"].endswith("; e"))
        node["texto"] = node["texto"][:-2]
        with self.assertRaisesRegex(ValueError, "art-1-par-unico-inc-II"):
            verify(fake_snapshot(17, source), mutation, 17)


if __name__ == "__main__":
    unittest.main()
