"""One adapter per source, in the shape of docs/datenvertrag.md.

  python -m vv.adapters [--source ssrq,kf,…]         load() -> data/norm/<source>/{persons,places}.jsonl
  python -m vv.adapters --docs [--source ssrq,ea,…]  documents() -> data/norm/<source>/documents.jsonl

documents() yields (record, source text). The text goes to data/raw/texts/<source>.jsonl, which is not in git.
"""
from __future__ import annotations

import argparse
import importlib
import re

from ..common import DOC_SOURCES, NORM, RAW, SOURCES, write_jsonl

TEXTS = RAW / "texts"


def _module(name: str):
    return importlib.import_module(f".{name}", __name__)


def run(names) -> dict:
    out = {}
    for name in names:
        persons, places = _module(name).load()
        out[name] = (write_jsonl(NORM / name / "persons.jsonl", persons),
                     write_jsonl(NORM / name / "places.jsonl", places))
        print(f"{name}: {out[name][0]} persons, {out[name][1]} places", flush=True)
    return out


def run_documents(names) -> dict:
    out = {}
    for name in names:
        texts = []

        def records(name=name, texts=texts):
            for rec, text in _module(name).documents():
                rec["words"] = len(re.findall(r"[^\W\d_]+", text))
                if text:
                    texts.append({"id": rec["id"], "text": text})
                yield rec
        out[name] = write_jsonl(NORM / name / "documents.jsonl", records())
        n = write_jsonl(TEXTS / f"{name}.jsonl", texts)
        print(f"{name}: {out[name]} documents, {n} with text", flush=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source")
    ap.add_argument("--docs", action="store_true", help="the document lists instead of persons and places")
    a = ap.parse_args()
    names = a.source.split(",") if a.source else DOC_SOURCES if a.docs else SOURCES
    (run_documents if a.docs else run)(names)


if __name__ == "__main__":
    main()
