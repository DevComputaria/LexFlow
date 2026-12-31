"""Compare generated fragment texts with a saved response of the BCB public API.

The snapshot is input only: this command makes no network request. Whitespace
and invisible formatting are ignored, but punctuation, diacritics and words
(including conjunctions) are not. It does not prove semantic equivalence.
"""
import argparse
import json
import re
import unicodedata
from html.parser import HTMLParser
from pathlib import Path

from regulatory_structure import iter_fragments


class Paragraphs(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.paragraphs = []
        self.current = None

    def handle_starttag(self, tag, attrs):
        if tag == "p":
            self.current = []

    def handle_data(self, data):
        if self.current is not None:
            self.current.append(data)

    def handle_endtag(self, tag):
        if tag == "p" and self.current is not None:
            self.paragraphs.append("".join(self.current))
            self.current = None


def clean(text):
    return " ".join("".join(c for c in text if unicodedata.category(c) != "Cf").split())


# Independent extraction from the official HTML paragraph sequence.
LABEL = re.compile(r"^(Art\.\s*\d+[º.]?|§\s*\d+[ºo]?|Parágrafo\s+único\.|"
                   r"[IVXLCDM]+\s*-|[a-z]\)|\d+\.)\s+")


def official_units(snapshot, number):
    docs = snapshot.get("conteudo")
    if not isinstance(docs, list) or len(docs) != 1:
        raise ValueError("expected exactly one norm in BCB response")
    act = docs[0]
    if (act["Numero"] != number or act["Id"] != {16: 52766, 17: 52767}[number]
            or act["Data"][:10] != "2025-11-28" or act["Tipo"] != "Resolução Conjunta"):
        raise ValueError("snapshot identity mismatch")
    parser = Paragraphs()
    parser.feed(act["Texto"])
    units = []
    for paragraph in parser.paragraphs:
        text = clean(paragraph)
        if match := LABEL.match(text):
            units.append(text[match.end():])
    return units


def verify(snapshot, structured, number):
    units = official_units(snapshot, number)
    actual = [(id_, clean(text)) for id_, text in iter_fragments(structured)]
    if len(units) != len(actual):
        raise ValueError(f"official={len(units)}, generated={len(actual)}")
    errors = [id_ for expected, (id_, text) in zip(units, actual) if expected != text]
    if errors:
        raise ValueError("official text differs: " + ", ".join(errors))
    return len(units)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("number", type=int, choices=[16, 17])
    parser.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    path = Path(__file__).resolve().parents[1] / f"bcb-rc-{args.number}-28-11-2025" / f"rc{args.number}-estrutura-detalhada.json"
    result = verify(json.loads(args.snapshot.read_text(encoding="utf-8")),
                    json.loads(path.read_text(encoding="utf-8")), args.number)
    print(f"RC {args.number}: {result}/{result} official labelled texts match")
