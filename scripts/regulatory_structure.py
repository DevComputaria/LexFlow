"""Deterministic structure builder for the two checked-in RC 2025 sources.

This is a transcription, not a rule extractor or legal interpretation. Text within
each labelled provision is retained verbatim (only outer whitespace is stripped
and continuation lines are joined with a space).
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

CHAPTER = re.compile(r"^CAP[IÍ]TULO\s+([IVXLCDM]+)$")
ARTICLE = re.compile(r"^Art\.\s*(\d+)(?:º|\.)?\s+(.*)$")
PAR_UNIQUE = re.compile(r"^Par[aá]grafo\s+[uú]nico\.\s+(.*)$", re.I)
PAR = re.compile(r"^§\s*(\d+)[ºo]?\s+(.*)$")
INCISO = re.compile(r"^([IVXLCDM]+)\s*-\s*(.*)$")
ALINEA = re.compile(r"^([a-z])\)\s*(.*)$")
ITEM = re.compile(r"^(\d+)\.\s*(.*)$")

SIGNER = "GABRIEL MURICCA GALÍPOLO"
SIGNER_ROLE = "Presidente do Banco Central do Brasil"
SPECS = {
    16: (8, 25, 173),
    17: (7, 14, 47),
}


def fail(line: int, message: str):
    raise ValueError(f"line {line}: {message}")


def append_child(parent: dict, key: str, id_: str, text: str, line: int):
    children = parent.setdefault(key, [])
    if any(child["id"] == id_ for child in children):
        fail(line, f"duplicate {key} id {id_}")
    if not text:
        fail(line, f"empty {key} {id_}")
    node = {"id": id_, "texto": text}
    children.append(node)
    return node


def iter_fragments(doc):
    """Yield stable fragment IDs and text in normative source order."""
    def children(node, prefix):
        for collection, label in (("incisos", "inc"), ("alineas", "al"),
                                  ("itens", "item"), ("paragrafos", "par")):
            for child in node.get(collection, []):
                id_ = f"{prefix}-{label}-{child['id']}"
                yield id_, child["texto"]
                yield from children(child, id_)
    for chapter in doc["estrutura"]["capitulos"]:
        for article in chapter["artigos"]:
            prefix = f"art-{article['id']}"
            yield prefix + "-caput", article["caput"]
            yield from children(article, prefix)


def build(source: str, number: int) -> dict:
    if number not in SPECS:
        raise ValueError(f"unsupported resolution {number}")
    lines = [(i, text.strip()) for i, text in enumerate(source.splitlines(), 1)
             if text.strip()]
    title = f"RESOLUÇÃO CONJUNTA Nº {number}, DE 28 DE NOVEMBRO DE 2025"
    titles = [i for i, (_, text) in enumerate(lines) if text == title]
    if len(titles) != 1:
        raise ValueError(f"expected one official title for RC {number}")
    signatures = [i for i, (_, text) in enumerate(lines) if text == SIGNER]
    if len(signatures) != 1:
        raise ValueError("expected exactly one signature boundary")
    end = signatures[0]
    if end + 1 >= len(lines) or lines[end + 1][1] != SIGNER_ROLE:
        raise ValueError("signature boundary not followed by expected office")
    footer = [text for _, text in lines[end + 2:]]
    dou = [text.removeprefix("Publicada no DOU de ") for text in footer
           if text.startswith("Publicada no DOU de ")]
    disclaimer = [text for text in footer if text.startswith("Os textos não substituem")]
    if len(dou) != 1 or len(disclaimer) != 1:
        raise ValueError("expected publication and disclaimer metadata in footer")
    if any(ARTICLE.match(text) or PAR.match(text) or PAR_UNIQUE.match(text)
           or INCISO.match(text) or ALINEA.match(text) or ITEM.match(text)
           or CHAPTER.match(text) for text in footer):
        raise ValueError("labelled provision after signature boundary")
    chapter = article = paragraph = inciso = alinea = active = None
    active_key = None
    chapters = []
    article_ids = []
    for line_no, line in lines[:end]:
        if match := CHAPTER.match(line):
            if chapter and not chapter["artigos"]:
                fail(line_no, "empty chapter")
            id_ = match[1]
            if any(c["id"] == id_ for c in chapters):
                fail(line_no, f"duplicate chapter {id_}")
            chapter = {"id": id_, "titulo": "", "artigos": []}
            chapters.append(chapter)
            article = paragraph = inciso = alinea = active = None
            continue
        if chapter is None:
            continue  # Preamble, not part of labelled provisions.
        if not chapter["titulo"]:
            if ARTICLE.match(line):
                fail(line_no, "chapter missing title")
            chapter["titulo"] = line
            continue
        if match := ARTICLE.match(line):
            id_ = int(match[1])
            if id_ in article_ids or not match[2]:
                fail(line_no, f"duplicate or empty article {id_}")
            article_ids.append(id_)
            article = {"id": id_, "rotulo": f"Art. {id_}", "caput": match[2]}
            chapter["artigos"].append(article)
            paragraph = inciso = alinea = None
            active, active_key = article, "caput"
        elif article is None:
            fail(line_no, "provision outside article")
        elif (unique := PAR_UNIQUE.match(line)) or (numbered := PAR.match(line)):
            id_, text = ("unico", unique[1]) if unique else (numbered[1], numbered[2])
            paragraph = append_child(article, "paragrafos", id_, text, line_no)
            inciso = alinea = None
            active, active_key = paragraph, "texto"
        elif match := INCISO.match(line):
            inciso = append_child(paragraph if paragraph is not None else article,
                                  "incisos", match[1], match[2], line_no)
            alinea = None
            active, active_key = inciso, "texto"
        elif match := ALINEA.match(line):
            if inciso is None:
                fail(line_no, "alinea without inciso")
            alinea = append_child(inciso, "alineas", match[1], match[2], line_no)
            active, active_key = alinea, "texto"
        elif match := ITEM.match(line):
            if alinea is None:
                fail(line_no, "item without alinea")
            active = append_child(alinea, "itens", match[1], match[2], line_no)
            active_key = "texto"
        else:
            if active is None:
                fail(line_no, "unattached text")
            active[active_key] += " " + line

    expected_chapters, expected_articles, expected_fragments = SPECS[number]
    if len(chapters) != expected_chapters or article_ids != list(range(1, expected_articles + 1)):
        raise ValueError(f"unexpected chapter/article inventory for RC {number}")
    # Keep the public, flat article shape and publication metadata fields.
    ementa = lines[titles[0] + 1][1]
    doc = {
        "norma": {"tipo": "Resolucao Conjunta", "numero": number, "data": "2025-11-28",
                  "ementa": ementa, "publicacao_dou": "2025-12-01", "entrada_vigor": "2025-12-01"},
        "estrutura": {"capitulos": chapters},
        "assinaturas": [{"nome": SIGNER, "cargo": SIGNER_ROLE}],
        "publicacao": {"dou": dou[0]},
    }
    if number == 16:
        doc["observacao"] = disclaimer[0]
    else:
        doc["publicacao"]["observacao"] = disclaimer[0]
        doc["assunto"] = ementa
    fragments = list(iter_fragments(doc))
    if len(fragments) != expected_fragments or len({id_ for id_, _ in fragments}) != expected_fragments:
        raise ValueError(f"unexpected or duplicate fragment inventory for RC {number}")
    return doc


def main(number: int, directory: Path):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="fail if the checked-in generated JSON is stale; do not write")
    parser.add_argument("--source", type=Path, default=directory / "resolucao-completa.md")
    parser.add_argument("--output", type=Path, default=directory / f"rc{number}-estrutura-detalhada.json")
    args = parser.parse_args()
    result = json.dumps(build(args.source.read_text(encoding="utf-8"), number),
                        ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if not args.output.exists() or args.output.read_text(encoding="utf-8") != result:
            parser.exit(1, f"stale generated structure: {args.output}\n")
    else:
        args.output.write_text(result, encoding="utf-8")
    print(f"RC {number}: {SPECS[number][0]} chapters, {SPECS[number][1]} articles, "
          f"{SPECS[number][2]} fragments {'verified' if args.check else 'generated'}")
