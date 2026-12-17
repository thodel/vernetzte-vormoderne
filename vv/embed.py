"""Embeddings of all documents, made the same way for every source (issue #5).

Model qwen3-embedding-4b (GPUStack), cut to DIM dimensions (the model is trained for that) and normalised. One
instruction, one way of cutting. Two sets:

  inhalt   one text per document: the regest; else the title, a short one with the opening of the text; where the
           title says nothing of the matter (letters «X an Y», signatures) the opening alone. `basis` says which
  text     the source text in sections of about CHUNK letters; a long document gives MAX_SECTIONS of them, spread
           evenly over it

Vectors are cached by model, instruction and text in data/cache/embed.sqlite. They are not in the repository.

  python -m vv.embed items           # only count
  python -m vv.embed inhalt|text     # -> data/cache/embed/<set>.npy + <set>.json"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import sqlite3
import time
import urllib.request
from collections import Counter

import numpy as np

from vv.common import CACHE, UA
from vv.textlinks import load

MODEL, DIM = "qwen3-embedding-4b", 1024
INSTRUCT = ("Instruct: Given a historical document, its summary or its title, find documents about the same matter, "
            "in any language\nQuery: ")
OUT = CACHE / "embed"
CHUNK, MIN_CHUNK, MAX_SECTIONS = 1500, 80, 24
BATCH = 32

SHORT_TITLE, OPENING = 80, 600      # a shorter title is joined by the opening of the text
GREETING = 200                      # letters open with a greeting that is the same for all

SIGNATURE = re.compile(r"(StAAG|BAT) ")
NO_TEXT = re.compile(r"Da der Dokumenttext durch")      # a note of the edition in place of a text
SENTENCE = re.compile(r"(?<=[.;:!?])\s+|\s+(?=Item\b)")


def sections(text: str, size: int = CHUNK) -> list[str]:
    """Sections of at most `size` letters, cut at the end of a sentence where there is one in the second half."""
    out, start = [], 0
    text = re.sub(r"\s+", " ", text).strip()
    while start < len(text):
        end = min(len(text), start + size)
        if end < len(text):
            ends = [m.start() for m in SENTENCE.finditer(text, start + size // 2, end)]
            end = ends[-1] if ends else max(text.rfind(" ", start + size // 2, end), start + size // 2)
        part = text[start:end].strip()
        if len(part) >= MIN_CHUNK and sum(c.isalpha() for c in part) >= len(part) / 2:
            out.append(part)
        start = end
    return out


def clip(text: str, size: int) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= size else text[:text.rfind(" ", 0, size)]


def spread(parts: list, most: int = MAX_SECTIONS) -> list:
    if len(parts) <= most:
        return parts
    return [parts[round(k * (len(parts) - 1) / (most - 1))] for k in range(most)]


def content(doc: dict, text: str) -> tuple[str, str] | None:
    """(basis, text) of the set `inhalt`; None where nothing tells the matter (a letter known only by its
    correspondents, a record known only by its signature)."""
    regest, title = doc.get("regest") or "", doc.get("title") or ""
    if NO_TEXT.search(text):
        text = ""
    named = bool(SIGNATURE.match(title)) or (doc["kind"] == "Brief" and " an " in title)  # says who or where, not what
    if len(regest) >= 40:
        return "regest", regest if named or not title or title[:40] in regest else f"{title.rstrip('. ')}. {regest}"
    if title and not named and not title.endswith("…"):
        if len(text) < MIN_CHUNK or (len(title) >= SHORT_TITLE and doc["kind"] != "Abschied"):  # «Jahrrechnung …»
            return ("titel", title) if len(title) >= 12 else None
        return "titel und textanfang", f"{title.rstrip('. ')}. {clip(text, OPENING)}"
    if doc["kind"] == "Brief" and len(text) > 4 * GREETING:
        text = clip(text[text.find(" ", GREETING):], CHUNK)
    if len(text) >= MIN_CHUNK:
        return "textanfang", clip(text, CHUNK)
    return ("titel", title) if len(title) >= 40 and not named else None


def items(kind: str) -> list[dict]:
    docs, texts = load()
    out = []
    for d in docs:
        text = texts.get(d["id"], "")
        if kind == "inhalt":
            c = content(d, text)
            if c:
                out.append({"id": d["id"], "basis": c[0], "text": c[1]})
        else:
            out += [{"id": d["id"], "basis": "text", "text": t} for t in spread(sections(text))
                    if not NO_TEXT.search(t)]
    return out


def request(texts: list[str]) -> np.ndarray:
    """The vectors of one batch, cut to DIM and normalised."""
    body = json.dumps({"model": MODEL, "input": [INSTRUCT + t for t in texts], "encoding_format": "base64"}).encode()
    url = os.environ["GPUSTACK_BASE_URL"].rstrip("/") + "/embeddings"
    head = {"Authorization": f"Bearer {os.environ['GPUSTACK_API_KEY']}", "Content-Type": "application/json",
            "User-Agent": UA}
    for attempt in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, body, head), timeout=300) as r:
                data = sorted(json.load(r)["data"], key=lambda d: d["index"])
            v = np.stack([np.frombuffer(base64.b64decode(d["embedding"]), np.float32) if isinstance(d["embedding"], str)
                          else np.asarray(d["embedding"], np.float32) for d in data])[:, :DIM]
            if len(v) != len(texts) or not np.isfinite(v).all():
                raise ValueError("incomplete answer")
            return v / np.linalg.norm(v, axis=1, keepdims=True)
        except (OSError, KeyError, ValueError) as e:
            if attempt == 7:
                raise
            print(f"  retry: {e}", flush=True)
            time.sleep(15 * (attempt + 1))
    raise AssertionError


def key(text: str) -> str:
    return hashlib.sha1(f"{MODEL}\n{DIM}\n{INSTRUCT}\n{text}".encode()).hexdigest()


def embed(kind: str) -> None:
    rows = items(kind)
    OUT.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(CACHE / "embed.sqlite")
    db.execute("CREATE TABLE IF NOT EXISTS emb (key TEXT PRIMARY KEY, vec BLOB)")
    have = {k for (k,) in db.execute("SELECT key FROM emb")}
    todo = list({key(r["text"]): r["text"] for r in rows if key(r["text"]) not in have}.items())
    todo.sort(key=lambda x: len(x[1]))      # batches of equal length are quicker
    print(f"{kind}: {len(rows)} texts, {len(todo)} to embed", flush=True)
    t = time.time()
    for i in range(0, len(todo), BATCH):
        batch = todo[i:i + BATCH]
        v = request([x for _, x in batch]).astype(np.float16)
        db.executemany("INSERT OR REPLACE INTO emb VALUES (?, ?)",
                       [(k, x.tobytes()) for (k, _), x in zip(batch, v, strict=True)])
        db.commit()
        if i // BATCH % 100 == 0:
            print(f"  {i + len(batch)}/{len(todo)} ({time.time() - t:.0f} s)", flush=True)
    vec = np.zeros((len(rows), DIM), np.float16)
    for i, r in enumerate(rows):
        blob = db.execute("SELECT vec FROM emb WHERE key = ?", (key(r["text"]),)).fetchone()[0]
        vec[i] = np.frombuffer(blob, np.float16)
    np.save(OUT / f"{kind}.npy", vec)
    (OUT / f"{kind}.json").write_text(json.dumps([[r["id"], r["basis"]] for r in rows]))
    print(f"{kind}: {len(rows)} vectors ({time.time() - t:.0f} s)", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("what", choices=["items", "inhalt", "text"])
    a = ap.parse_args()
    if a.what != "items":
        return embed(a.what)
    for kind in ("inhalt", "text"):
        rows = items(kind)
        size = sum(len(r["text"]) for r in rows) // 10**6
        print(kind, len(rows), "texts,", len({r["id"] for r in rows}), "documents,", size, "M letters")
        print("  ", sorted(Counter((r["id"].split(":")[0], r["basis"]) for r in rows).items()))


if __name__ == "__main__":
    main()
