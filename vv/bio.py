"""Short biographies of the joint persons from their HLS article, checked sentence by sentence before they count.

Every joint person gets a «Steckbrief» built without a model (years, sources, roles, offices, life data).
A biography is written only for a person with an HLS article of their own (an article on the family is none):
  1. the text model writes from the article alone (vv.hls: signs and abbreviations as words; CC BY-SA 4.0, the
     biography names article, author and version);
  2. `faults` checks without a model: every year and every name of the text has to stand in the article, no run of
     more than COPY words may be taken over;
  3. a second model checks each statement against the article and has to quote it (`review`);
  4. with faults the text is written anew, at most TRIES times; if faults remain, the person keeps the Steckbrief.
Where the sources attest the person is said by `attested`, without a model. Years of a register entry that reach
beyond the life are not stated there: the registers mix namesakes, and they count the years of commentary.

The first trial (18.11.2026, 23 texts) gave the model all records at once and checked nothing: 17 of 50 texts read on
17.12.2026 had false statements (docs/biografien.md).

Model: an OpenAI-compatible endpoint (GPUStack): VV_LLM_BASE_URL (or GPUSTACK_BASE_URL), VV_LLM_API_KEY
(or GPUSTACK_API_KEY), VV_LLM_MODEL (default gpt-oss-120b). At most VV_LLM_SLOTS calls at a time across
processes (default 2). Reviewer: VV_REVIEW_MODEL (default
qwen3.8-27b). Answers are cached by model, prompt and evidence.

  python -m vv.bio [--limit 50] [--no-llm] [--jid hls-021574]   -> links/bios.jsonl
"""
from __future__ import annotations

import argparse
import contextlib
import fcntl
import hashlib
import json
import re
import time
import urllib.request
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

from . import hls
from .common import CACHE, LINKS, NORM, SOURCES, env, read_jsonl, sources

SHORT = {k: v.get("short", k) for k, v in sources().items()}

COPY = 14       # longest run of words taken over from the article (names, offices and years run on by themselves)
TRIES = 4
MODERN = 1800   # born later: a scholar the editors cite, not a person of these sources
PROMPT = """Du schreibst eine Kurzbiografie für ein Personenregister zur Vormoderne. Einzige Grundlage ist der
HLS-Artikel im JSON. Nichts aus eigenem Wissen, nichts erschliessen.

Regeln:
- 3 bis 5 ganze Sätze, höchstens 110 Wörter, Deutsch mit ä, ö, ü und mit «ss» statt «ß», sachlich, im Präteritum.
  Der erste Satz beginnt mit dem Namen. Zuerst Lebensdaten und Herkunft, dann die wichtigsten Ämter und Tätigkeiten.
- Wähle aus: lieber wenige Angaben in ganzen Sätzen als eine lange Aufzählung.
- Formuliere eigene Sätze; übernimm keine Satzteile von mehr als zehn Wörtern.
- «Verheiratet mit» nennt Ehefrauen oder Ehemänner, nie die Eltern. Die Eltern stehen nach «Sohn des» oder
  «Tochter des».
- Nur «geboren» ist eine Geburt, nur «getauft» eine Taufe. Steht nur «erwähnt 1531», schreibe «1531 erstmals
  erwähnt»; bei «erwähnt zwischen 1462 und 1477» schreibe «zwischen 1462 und 1477 erwähnt».
- «von Zug», «von Bremgarten» nennt das Bürgerrecht oder die Herkunft, nicht den Geburtsort. Geburtsort nur, wenn er
  unmittelbar nach dem Geburtsdatum steht.
- Jedes Amt mit genau den Jahren und dem Ort, die im Artikel dabeistehen. Im Artikel steht die Jahreszahl vor dem Amt.
  «1496 als Subprior erwähnt» heisst nicht, dass er 1496 Subprior wurde. «Gesandter zu König Ludwig» heisst: Er wurde
  zum König geschickt, nicht: Er vertrat den König.
- Einschränkungen bleiben stehen: «um», «vermutlich», «wahrscheinlich», «vor», «nach», «nur als Handschrift».
- Titel und Ämter genau so, wie der Artikel sie nennt.
- Steht unter «beanstandet» etwas, vermeide diese Fehler.

Antworte nur mit dem Text der Biografie, ohne Überschrift und ohne Anführungszeichen."""
REVIEW = """Du prüfst eine Kurzbiografie gegen den HLS-Artikel, auf dem sie beruht. Zerlege sie in ihre einzelnen
Angaben (jede Lebensangabe, Verwandtschaft und Ehe, jedes Amt mit Jahren und Ort,
jede Tat, jedes Werk). Schreibe zu jeder
Angabe eine Zeile, die drei Teile mit senkrechten Strichen trennt:

JA | die Angabe | die Stelle im Artikel, wörtlich
NEIN | die Angabe | was der Artikel stattdessen sagt

NEIN gilt, wenn die Stelle etwas anderes sagt oder fehlt. Achte besonders auf:
- gehört dieses Jahr zu diesem Amt oder Ereignis?
- «als X erwähnt» ist nicht «wurde X»; ein Studienabschluss oder Amt im Kloster ist nicht der Eintritt ins Kloster
- Gesandter zu jemandem ist nicht Vertreter dieser Person
- «liegt nur als Handschrift vor» ist nicht veröffentlicht
- Eltern, Ehefrauen, Ehemänner und Kinder nicht verwechselt; Geburt, Taufe und erste Erwähnung nicht verwechselt
Andere Wortwahl, gekürzte Angaben, Jahre wie «1474-80» für «1474 bis 1480» und «von Zürich» für das Bürgerrecht sind
JA. Antworte nur mit diesen Zeilen."""
# Words a summary needs although the article does without them; the article's own nouns and names are checked.
ORDINARY = re.compile(
    r"^(?:jahr|zeit|amt|sitz|grad|titel|werk|schrift|seite|stadt|kanton|bürger|gemeinde|mitglied|einsatz|einsätz|doktor|"
    r"medizin|recht|theologie|universität|studium|anhänger|ehe|heirat|tod|geburt|taufe|sohn|tochter|vater|mutter|kind|"
    r"witwe|verwandt|flucht|rücktritt|kontrolle|laufbahn|rolle|dienst|ort|heimat|kloster|abt|pfarr|lehr|arzt|jurist|"
    r"richter|gesandt|vertret|hälfte|anfang|ende|beginn|verlauf|folge|rahmen|auftrag|besitz|traktat|breisgau)|"
    r"(?:ung|heit|keit|schaft|tion|tum|nis)(?:en|s)?$")


# ------------------------------------------------------------------ evidence

def load_index():
    recs = {r["id"]: r for s in SOURCES for r in read_jsonl(NORM / s / "persons.jsonl")}
    return recs, {j["jid"]: j for j in read_jsonl(LINKS / "persons.jsonl")}


def steckbrief(j: dict, recs: dict) -> str:
    members = [recs[m] for m in j["members"] if m in recs]
    parts = [j["label"]]
    life = next(((r.get("birth"), r.get("death")) for r in members if r.get("birth") or r.get("death")), None)
    if life:
        parts.append(f"({life[0] or '?'}–{life[1] or '?'})")
    occ = sorted({r["occupation"] for r in members if r.get("occupation")})
    if occ:
        parts.append("· " + ", ".join(occ))
    bits = []
    for r in members:
        ys = f" {r['years'][0]}–{r['years'][1]}" if r.get("years") and r["years"][0] != r["years"][1] else (
            f" {r['years'][0]}" if r.get("years") else "")
        role = f", {'/'.join(r['roles'])}" if r.get("roles") else ""
        what = ", ".join(x for x in (f"{r['docs']} Dok." if r.get("docs") else "", role.lstrip(", ")) if x)
        bits.append(f"{SHORT.get(r['source'], r['source'])}{ys}" + (f" ({what})" if what else ""))
    return " ".join(parts) + ". Belegt in: " + "; ".join(bits) + "."


def year(s: str | None) -> int | None:
    m = re.search(r"\d{3,4}", re.sub(r"\b\d{1,2}\.", " ", s or ""))
    return int(m[0]) if m else None


def attested(j: dict, recs: dict, birth: str | None = None, death: str | None = None) -> tuple[str, list[str]]:
    """Where the sources name the person, and what is doubtful about it. Built without a model."""
    b, d = year(birth), year(death)
    by_source, doubt = defaultdict(list), []
    for m in j["members"]:
        if m in recs:
            by_source[recs[m]["source"]].append(recs[m])
    parts, beyond = [], []
    for s in SOURCES:
        if s not in by_source:
            continue
        spans = []
        for r in by_source[s]:
            if not (ys := r.get("years")):
                continue
            if (b and ys[0] < b) or (d and ys[1] > d + 1):
                beyond.append(SHORT.get(s, s))
            else:
                spans.append(ys)
        when = f" ({min(y[0] for y in spans)}–{max(y[1] for y in spans)})" if spans else ""
        if spans and len({y for ys in spans for y in ys}) == 1:
            when = f" ({spans[0][0]})"
        parts.append(f"{SHORT.get(s, s)}{when}")
    doubt += [f"Im Register von {s} reichen Belegjahre über die Lebenszeit hinaus; sie können Namensvettern oder "
              "spätere Erwähnungen betreffen." for s in dict.fromkeys(beyond)]
    return ("Belegt in: " + "; ".join(parts) + "." if parts else ""), doubt


def evidence(j: dict) -> dict | None:
    """The article as the model gets it, or None without an article on this very person."""
    art = hls.article(j["ids"].get("hls"))
    if not art or not art.get("text") or not art["person"] or (year(art["birth"]) or 0) >= MODERN:
        return None
    return {"titel": art["title"], "text": art["text"][:6000]}


# ------------------------------------------------------------------ checks

def _words(s: str) -> list[str]:
    return re.findall(r"\w+", s.lower())


def _years(s: str) -> set[int]:
    """Every year of a text, short second years written out («1474-80» -> 1474, 1480)."""
    s = re.sub(r"\d+['’]\d{3}", "", s)  # sums of money
    out = {int(y) for y in re.findall(r"(?<!\d)\d{4}(?!\d)", s)}
    for a, b in re.findall(r"(?<!\d)(\d{4})\s*[-–/]\s*(\d{2})(?!\d)", s):
        out.add(int(a[:2] + b))
    for a, b, c in re.findall(r"(?<!\d)(\d{4})/(\d{2})-(\d{2})(?!\d)", s):
        out |= {int(a[:2] + b), int(a[:2] + c)}
    return out


def faults(bio: str, pack: dict) -> list[str]:
    """What can be seen without a model: years and names that are not in the article, and copied runs."""
    src = pack["titel"] + "\n" + pack["text"]
    if re.search(r"\\u[0-9a-f]{4}", bio) or len(re.findall(r"(?:f|[^aeoäq]|^)ue|[aA]e|oe", bio)) > len(
            re.findall(r"(?:f|[^aeoäq]|^)ue|[aA]e|oe", src)) + 1:
        return ["Schreibe ä, ö und ü, nicht ae, oe und ue."]
    out = [f"Das Jahr {y} steht nicht im Artikel." for y in sorted(_years(bio) - _years(src))]
    known = " " + " ".join(_words(src)) + " "
    for m in re.finditer(r"(?<=[a-zäöüß,;)\d] )(?:von |de |zu )?([A-ZÄÖÜ][\w-]{3,})", bio):
        w = m[1].lower()
        stem = re.sub(r"(?:ischen|ischer|isches|ische|isch|ens|en|er|es|s|n|e)$", "", w)
        if ORDINARY.search(w):
            continue
        if len(stem) > 3 and stem not in known and w[:5] not in known:
            out.append(f"«{m[1]}» steht nicht im Artikel.")
    if not re.search(r"geboren|getauft", pack["text"].split("Sohn")[0].split("Tochter")[0][:200]) and re.search(
            r"geboren|Geburt", bio.split(".")[0]):
        out.append("Der Artikel nennt keine Geburt, nur eine erste Erwähnung.")
    if re.search(r"\b(?:Ehe|Verheiratet)", pack["text"]) and (m := re.search(
            r"Sohn (?:des|von) [^.;]{2,80}? und (?:der|von|seiner \w+) ([A-ZÄÖÜ]\w+ (?:von |de )?\w+)", bio)):
        mates = " ".join(re.findall(r"Verheiratet[^:]*: (.{0,300})", pack["text"]))
        parents = pack["text"].split("Verheiratet")[0]
        if m[1] in mates and m[1] not in parents:
            out.append(f"{m[1]} war die Ehefrau, nicht die Mutter.")
    a, h = _words(bio), " " + " ".join(_words(src)) + " "
    i = 0
    while i + COPY < len(a):
        if f" {' '.join(a[i:i + COPY + 1])} " in h:
            out.append(f"Wörtlich übernommen: «{' '.join(a[i:i + COPY + 1])} …»")
            i += COPY
        i += 1
    return out


# ------------------------------------------------------------------ model

def slots_now() -> int:
    """Machine-wide cap, by day and by night (default 2, from 23:00 to 07:00 4), as on tei for gpt-oss."""
    h = datetime.now().hour
    start, end = (int(x) for x in env("VV_LLM_NIGHT", "23-7").split("-"))
    night = (start <= h or h < end) if start > end else (start <= h < end)
    return int(env("VV_LLM_SLOTS_NIGHT", "4") if night else env("VV_LLM_SLOTS_DAY", "2"))


@contextlib.contextmanager
def slot():
    """One of N lock files. VV_LLM_SLOT_DIR shares them with other pipelines on the same machine (on tei:
    ~/ssrq_print/data/llm_slots), so all of them together stay within the cap."""
    d = Path(env("VV_LLM_SLOT_DIR") or CACHE / "llm_slots")
    d.mkdir(parents=True, exist_ok=True)
    while True:
        for i in range(slots_now()):
            fh = open(d / f"{i}.lock", "w")  # noqa: SIM115 — held across the yield
            try:
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                fh.close()
                continue
            try:
                yield
            finally:
                fcntl.flock(fh, fcntl.LOCK_UN)
                fh.close()
            return
        time.sleep(0.5)


def ask(prompt: str, pack: dict, model: str | None = None) -> tuple[str, str]:
    """One call, (answer, model); cached by model, prompt and evidence. Plain text: in JSON mode the model writes
    umlauts as «ae» or as escapes (trial of 17.12.2026)."""
    base = (env("VV_LLM_BASE_URL") or env("GPUSTACK_BASE_URL") or "https://gpustack.unibe.ch/v1").rstrip("/")
    key = env("VV_LLM_API_KEY") or env("GPUSTACK_API_KEY")
    model = model or env("VV_LLM_MODEL", "gpt-oss-120b")
    text = json.dumps(pack, ensure_ascii=False, sort_keys=True)
    h = hashlib.sha1((model + prompt + text).encode()).hexdigest()
    p = CACHE / "bio" / f"{h}.txt"
    if p.exists():
        return p.read_text(), model
    extra = {"chat_template_kwargs": {"enable_thinking": False}} if model.startswith("qwen") else {}
    for budget in (4096, 10000):  # gpt-oss reasons first: a short budget ends before the answer (content None)
        body = json.dumps({"model": model, "temperature": 0, "max_tokens": budget, **extra,
                           "messages": [{"role": "system", "content": prompt}, {"role": "user", "content": text}]})
        req = urllib.request.Request(f"{base}/chat/completions", data=body.encode(),
                                     headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}",
                                              "User-Agent": "vernetzte-vormoderne"})
        with slot(), urllib.request.urlopen(req, timeout=300) as r:
            choice = json.loads(r.read())["choices"][0]
        content = (choice["message"].get("content") or "").strip()
        if content and choice.get("finish_reason") != "length":
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content)
            return content, model
    raise ValueError("no usable answer")


def review(bio: str, pack: dict) -> list[str]:
    """The statements the article does not bear out, by another model that has to quote it for each one. The model that
    wrote the text let 9 false texts of 47 pass; this one objected to all 9 (trial of 17.12.2026)."""
    answer, _ = ask(REVIEW, {**pack, "biografie": bio}, env("VV_REVIEW_MODEL", "qwen3.8-27b"))
    rows = [[c.strip() for c in line.strip("| ").split("|", 2)] for line in answer.splitlines() if "|" in line]
    rows = [r for r in rows if r[0].strip("*").upper() in ("JA", "NEIN")]
    if len(rows) < 3:
        return ["Die Prüfung gab keine brauchbare Antwort."]
    said = set(_words(bio))
    out = []
    for r in rows:
        w = _words(r[1])
        # now and then it lists what the article has and the text leaves out
        if r[0].strip("*").upper() == "NEIN" and sum(x in said for x in w) >= .8 * len(w):
            out.append(f"{r[1]} (Artikel: {r[-1]})")
    return out


def tidy(s: str) -> str:
    for a, b in (("ß", "ss"), ("\u2011", "-"), ("\u202f", " "), ("\u00a0", " "), ("**", "")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip().strip("«»\"")


def write(pack: dict) -> dict:
    """A biography without known faults, or {"bio": None} with the faults of the last try."""
    found, log = [], []
    for _ in range(TRIES):
        answer, model = ask(PROMPT, {**pack, **({"beanstandet": found} if found else {})})
        bio = tidy(answer)
        now = faults(bio, pack) or review(bio, pack)
        log.append({"bio": bio, "fehler": now})
        if not now:
            return {"bio": bio, "model": model, "log": log}
        found = found + [n for n in now if n not in found]
    return {"bio": None, "model": model, "log": log}


def priority(j: dict) -> tuple:
    return ("hls" in j["ids"], len(j["sources"]), len(j["members"]))


def biography(j: dict, recs: dict) -> dict:
    """The fields a biography adds to the row of a person; empty if there is no article or the checks fail."""
    pack = evidence(j)
    if pack is None:
        return {}
    ans = write(pack)
    if not ans["bio"]:
        return {"abgelehnt": ans["log"][-1]["fehler"]}
    art = hls.article(j["ids"]["hls"])
    where, doubt = attested(j, recs, art["birth"], art["death"])
    return {"bio": f"{ans['bio']} [HLS] {where}".strip(), "unsicher": doubt, "model": ans["model"], "belege": ["HLS"],
            "generated": date.today().isoformat(),
            "hls": {"url": art["url"], "author": art["author"], "version": art["version"], "licence": "CC BY-SA 4.0"}}


def run(limit: int | None, use_llm: bool, only: str | None = None) -> dict:
    recs, joint = load_index()
    old = {b["jid"]: b for b in read_jsonl(LINKS / "bios.jsonl")}
    todo = [joint[only]] if only else [j for j in joint.values() if "hls" in j["ids"] or len(j["sources"]) > 1]
    todo.sort(key=priority, reverse=True)
    st = defaultdict(int)
    for k, j in enumerate(todo):
        row = {"jid": j["jid"], "label": j["label"], "steckbrief": steckbrief(j, recs)}
        more = {}
        if use_llm and "hls" in j["ids"] and (limit is None or st["llm"] < limit):
            try:
                more = biography(j, recs)
                st["llm"] += bool(more)
                st["abgelehnt"] += "abgelehnt" in more
            except Exception as e:  # noqa: BLE001 — one person failing must not stop the run
                st[f"Fehler {type(e).__name__}"] += 1
        if not more and old.get(j["jid"], {}).get("bio"):
            more = {f: v for f, v in old[j["jid"]].items() if f not in row}
        old[j["jid"]] = {**row, **{f: v for f, v in more.items() if f != "abgelehnt"}}
        st["steckbrief"] += 1
        if k % 100 == 0:
            print(f"  {k}/{len(todo)} {dict(st)}", flush=True)
    with (LINKS / "bios.jsonl").open("w") as fh:
        for jid in sorted(old.keys() & joint.keys()):  # a person that got another id leaves no row behind
            fh.write(json.dumps(old[jid], ensure_ascii=False, sort_keys=True) + "\n")
    return dict(st)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, help="model biographies in this run")
    ap.add_argument("--no-llm", action="store_true")
    ap.add_argument("--jid")
    a = ap.parse_args()
    print(f"bios: {run(a.limit, not a.no_llm, a.jid)} -> {LINKS / 'bios.jsonl'}")


if __name__ == "__main__":
    main()
