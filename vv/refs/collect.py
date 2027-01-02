"""All explicit references between the editions and beyond them -> links/verweise/*.csv.

  python -m vv.refs.collect      (VV_REPOS: the checkouts; VV_AUSWERTUNGEN: the files of [auswertungen])

Two origins: `projekt`, a link the edition's own project has set (or its evaluation, config/verweise.toml), and
`muster`, a citation read here by pattern. A place both have counts once, with the project's link. Every target is
checked against the pieces and pages of the sites; what does not exist there is not an edge (counted in stand.json).

Levels: stueck (this piece), seite (a printed page with several pieces, or none), band (only the volume), stelle (a
place in a work that is not online piece by piece)."""

from __future__ import annotations

import csv
import hashlib
import json
import multiprocessing as mp
import os
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from ..common import LINKS, read_jsonl
from . import read, text
from .pieces import CONFIG, EDITIONS, REPOS, Edition, Piece, load, year

OUT = LINKS / "verweise"
COLS = ("von", "nach", "stufe", "art", "herkunft", "zitat", "seite", "anker", "von_anker")
VCOLS = ("id", "sammlung", "kurz", "titel", "art", "url")
PCOLS = ("id", "nr", "titel", "jahr", "pfad")
SITE_OF = {c["site"].rstrip("/"): ed for ed, c in CONFIG["editionen"].items()}
HREF = re.compile(
    r"(?P<t>v|e)/(?P<vol>[^/]+)/(?:d/(?P<slug>[^/#]+)\.html(?:#(?P<a>.+))?|p\.html(?:#(?P<i>\d+))?|index\.html.*)?$"
)
EDS: dict[str, Edition] = {}
RUNNING_HEAD = re.compile(r"\s*[–-]\s*\d+\w*\s+\d{1,4}\s*¶")
LABELS: dict[str, str] = {}


def source(name: str) -> Path:
    pfad = Path(CONFIG["auswertungen"][name]["pfad"])
    over = os.environ.get("VV_AUSWERTUNGEN")
    if over and (Path(over) / pfad.name).exists():
        return Path(over) / pfad.name
    return pfad if pfad.is_absolute() else REPOS / pfad


# ---------------------------------------------------------------- one piece: what its text refers to
def _raw(t: str, c: read.Cite) -> str:
    return " ".join(t[c.start : c.end].replace("¶", " ").split()).strip(" ,;(")


def scan(arg: tuple[str, str]) -> tuple[str, dict, list[dict], Counter]:
    ed, pid = arg
    e = EDS[ed]
    p = e.pieces[pid]
    page = text.parse((e.root / p.path).read_text())
    miss: Counter = Counter()
    info = {"pages": page.pages, "when": page.when, "h1": page.h1}
    rows = []
    for a, b, href, title in page.links:
        rows.append(
            {"s": a, "e": b, "href": href, "title": title, "raw": page.text[a:b], "art": read.role(page.text, a)}
        )
    cites = []
    if ed != "ea":
        cites += read.qw(page.text)
    if ed in ("ssrq", "qw", "qsg", "smr"):
        cites += read.qsg(page.text)
        cites += read.ssrq(page.text, LABELS, p.vol)
    if ed in ("qw", "qsg") or p.vol == "STECK_TOBLER" or (p.vol.startswith("HIDBER_") and p.slug.isdigit()):
        cites += read.own(page.text, p.vol)  # Anshelm's chapters have no printed number; Studer's notes cite pages
    cites += read.steck(page.text)
    solved = read.singles(page.text, ed, p.vol)
    cites += solved
    cites += (c for c in read.works(page.text, p.vol) if not any(c.start == x.start for x in solved))
    for c in cites:
        at = c.start
        if any(c.start == x.start and x.end < c.end for x in solved):  # «Anshelm V 137. 180»: the link covers 137
            at = max(x.end for x in solved if x.start == c.start and x.end < c.end)
        hit = next((r for r in rows if r.get("href") and r["s"] < c.end and r["e"] > at), None)
        if hit and c.ed != "werk":
            continue  # the project has linked this place
        if hit and not re.search(r"thodel\.github|^\.\./|^[^h]", hit["href"]):
            hit["key"], hit["place"] = c.key, c.place  # its link leads to a digital copy of the work
            hit["raw"] = _raw(page.text, c)  # the link may stop before the number: «Stettlers Reg. Nr.» 513
            continue
        if hit:
            continue
        if c.ed == "ssrq" and c.vols == (p.vol,) and RUNNING_HEAD.match(page.text, c.end):
            miss["Kolumnentitel"] += 1  # «SSRQ SG III/3 Nr. 266–267 1177»
            continue
        rows.append(
            {
                "s": c.start,
                "e": c.end,
                "cite": c,
                "raw": _raw(page.text, c),
                "art": read.role(page.text, c.start),
            }
        )
    return pid, info, rows, miss


# ---------------------------------------------------------------- targets
def by_nr(e: Edition, vol: str, nr: str) -> list[Piece]:
    hits = e.by_nr.get((vol, nr.lower()), [])
    if not hits and re.search(r"[a-z]$", nr):  # «Nr. 103a» where the site has only 103
        hits = e.by_nr.get((vol, nr[:-1]), [])
    return hits


def locate(ed: str, vols: tuple[str, ...], page: int | None, nrs: tuple[str, ...]) -> list[tuple[str, str, int | None]]:
    """(target id, level, printed page) for a citation; several for «Nr. 12 und 14»."""
    e = EDS[ed]
    vols = tuple(v for v in vols if v in e.labels)
    out = []
    for nr in nrs:
        hits = [p for v in vols for p in by_nr(e, v, nr)]
        if page is not None and hits:
            near = [p for p in hits if not p.pages or any(abs(page - n) <= 1 for n in p.pages)]
            if not near:
                continue  # number and page contradict each other: the page decides
            hits = near
        if len(hits) == 1:
            out.append((hits[0].id, "stueck", page))
    if out:
        return out
    if page is not None:
        vs = [v for v in vols if page not in e.twice(v) and ((v, page) in e.by_page or page in e.page_index(v))]
        if len(vs) == 1:
            on = e.by_page.get((vs[0], page), [])
            if len(on) == 1 and not nrs:
                return [(on[0].id, "stueck", page)]
            return [(vs[0], "seite", page)]
    if len(vols) == 1:
        return [(vols[0], "band", None)]
    return []


def confirmed(c: read.Cite, hits: list[tuple[str, str, int | None]]) -> bool:
    """Page and number both lead to this one piece."""
    if not (c.page and c.nrs and len(hits) == 1 and hits[0][1] == "stueck"):
        return False
    return any(abs(c.page - n) <= 1 for n in EDS[c.ed].pieces[hits[0][0]].pages)


def from_href(ed: str, vol: str, href: str) -> tuple[str, str, int | None, str] | None:
    """A project's link -> (target id, level, page, anchor); None: leads out of the four editions; target '': dead."""
    if href.startswith("http"):
        ed = next((x for s, x in SITE_OF.items() if href.startswith(s)), "")
        if not ed:
            return None
        href = href.split(".io/", 1)[1].split("/", 1)[1]
    else:
        href = re.sub(r"^(?:\.\./)+", "", href)
        if not href.startswith(("v/", "e/")):
            href = f"v/{vol}/d/{href}" if re.match(r"[^/]+\.html", href) else f"v/{href}"
    m = HREF.search(href)
    if not m or m["vol"] not in EDS[ed].labels:
        return ("", "", None, "")
    e = EDS[ed]
    if m["slug"]:
        pid = f"{m['vol']}/{m['slug']}"
        return (pid, "stueck", None, m["a"] or "") if pid in e.pieces else ("", "", None, "")
    if m["i"]:
        back = {i: n for n, i in e.page_index(m["vol"]).items()}
        n = back.get(int(m["i"]))
        on = e.by_page.get((m["vol"], n), []) if ed in ("qw", "smr") else []
        if len(on) == 1:  # as for the citations read here: the only piece on the page
            return on[0].id, "stueck", n, ""
        return m["vol"], "seite", n, m["i"]
    return m["vol"], "band", None, ""


# ---------------------------------------------------------------- everything
def collect() -> dict:
    stand: dict = {"erzeugt": date.today().isoformat(), "editionen": {}, "auswertungen": {}, "verworfen": Counter()}
    for ed in EDITIONS:
        EDS[ed] = load(ed)
        stand["editionen"][ed] = CONFIG["editionen"][ed]["commit"]
    LABELS.update({read.label_key(v): k for k, v in EDS["ssrq"].labels.items()})
    for e in EDS.values():
        for v in e.labels:
            e.page_index(v)
    jobs = [(ed, p) for ed in EDITIONS for p, x in EDS[ed].pieces.items() if not x.path.startswith("e/")]
    found = {}
    with mp.get_context("fork").Pool() as pool:
        for pid, info, rows, _ in pool.imap_unordered(scan, jobs, 100):
            found[pid] = (info, rows)
    for ed in EDITIONS:
        e = EDS[ed]
        for p in e.pieces.values():
            info = found.get(p.id, ({}, []))[0]
            p.pages = info.get("pages") or []
            if ed == "qw":
                p.year = year(info.get("when"))
                p.title = " ".join((info.get("when") or "").split()).rstrip(" .") or info.get("h1", "")
        for k in ("by_nr", "by_page", "by_vol"):
            e.__dict__.pop(k, None)

    werke = {w["key"]: w for w in read.work_list()}
    vols: dict[str, dict] = {}
    for ed in EDITIONS:
        cfg = CONFIG["editionen"][ed]
        for v, lab in EDS[ed].labels.items():
            some = next(iter(EDS[ed].by_vol.get(v, [])), None)
            t = "e" if some and some.path.startswith("e/") else "v"
            vols[v] = {
                "id": v,
                "sammlung": ed,
                "kurz": lab,
                "titel": lab,
                "art": "edition",
                "url": f"{cfg['site']}{t}/{v}/index.html",
            }
    for w in werke.values():
        vols[w["key"]] = {
            "id": w["key"],
            "sammlung": "zeitschrift" if w["art"] == "zeitschrift" else "werk",
            "kurz": w["siglum"],
            "titel": w["titel"],
            "art": w["art"],
            "url": w["url"],
        }
    journal = {w["eperiodica"]: w["key"] for w in werke.values() if w["eperiodica"]}

    edges: list[dict] = []
    ed_of = {v: ed for ed in EDITIONS for v in EDS[ed].labels}

    def page_view(vol, page):
        i = EDS[ed_of[vol]].page_index(vol).get(page)
        return "" if i is None else str(i)

    drop = stand["verworfen"]

    def add(von, nach, stufe, art, herkunft, zitat, seite=None, anker="", von_anker=""):
        if von == nach:
            drop["auf sich selbst"] += 1
            return
        if stufe == "seite" and seite and not anker:  # the page view of the site: p.html#<index>
            anker = page_view(nach, int(seite))
        edges.append(
            {
                "von": von,
                "nach": nach,
                "stufe": stufe,
                "art": art,
                "herkunft": herkunft,
                "zitat": " ".join(zitat.split())[:120],
                "seite": seite or "",
                "anker": anker,
                "von_anker": von_anker,
            }
        )

    f = source("ssrq_ea")
    evaluated = {ssrq_id(r["ssrq_page"]) for r in read_jsonl(f) if r["volume"]} if f.exists() else set()
    for ed in EDITIONS:
        for p in EDS[ed].pieces.values():
            for r in found.get(p.id, ({}, []))[1]:
                if "cite" in r:
                    c = r["cite"]
                    if c.ed == "werk":
                        add(
                            p.id,
                            c.key,
                            "stelle",
                            r["art"],
                            "muster",
                            r["raw"],
                            None,
                            band_url(werke.get(c.key), c.place),
                        )
                        continue
                    anker = ""
                    if c.part and c.page and (i := EDS["qsg"].page_index(c.vols[0], c.part).get(c.page)) is not None:
                        hits, anker = [(c.vols[0], "seite", c.page)], str(i)
                    else:
                        hits = locate(c.ed, c.vols, c.page, c.nrs)
                        if c.older and not confirmed(c, hits):
                            hits = [(c.vols[0], "band", None)]
                    if not hits:
                        drop[f"{ed} → {c.ed}: Ziel nicht gefunden"] += 1
                    for nach, stufe, seite in hits:
                        if nach == p.vol and stufe == "band" or nach == p.id:
                            drop["auf den eigenen Band"] += (
                                1  # the signature of the sheet, the running head, or a number the site does not have
                            )
                            continue
                        add(p.id, nach, stufe, r["art"], "muster", r["raw"], seite, anker)
                    continue
                t = from_href(ed, p.vol, r["href"])
                if t is None:
                    if not r.get("key") and BARE.match(r["raw"]):
                        drop["Link des Projekts ohne Namen («Nr.», «S.»)"] += 1
                        continue
                    key = r.get("key") or _extern(r["title"] or r["raw"], werke, vols, r["href"])
                    if not key:
                        drop["Link auf einen Katalog oder eine Gesamtausgabe"] += 1
                        continue
                    add(p.id, key, "stelle", r["art"], "projekt", r["raw"], None, r["href"])
                elif not t[0]:
                    drop[f"{ed}: Link des Projekts ohne Ziel"] += 1
                elif ed == "ssrq" and t[0].startswith("EA_") and p.id in evaluated:
                    drop["SSRQ → EA: aus der Auswertung von ea_print übernommen"] += 1
                else:
                    add(p.id, t[0], t[1], r["art"], "projekt", r["raw"], t[2], t[3])
    _evaluations(add, drop, vols, journal, stand, found)

    seen, uniq = set(), []
    for x in edges:
        k = (
            x["von"],
            x["nach"],
            x["stufe"],
            x["art"],
            x["seite"],
            x["anker"] if x["stufe"] != "seite" else "",
            x["von_anker"],
            x["zitat"] if x["stufe"] in ("band", "stelle") else "",
        )
        if k in seen:
            drop["doppelt"] += 1
            continue
        seen.add(k)
        uniq.append(x)
    write(uniq, vols, stand)
    return stand


VOLUME = re.compile(r"(?:Bd\.? ?|Band )?([IVX]+)\b")


def band_url(work: dict | None, place: str) -> str:
    """The digital copy of the volume cited («UB TG VI, Nr. 2606» → volume VI), from the column baende of werke.tsv."""
    m = VOLUME.match(place or "")
    if not work or not m:
        return ""
    urls = dict(x.split("=", 1) for x in (work.get("baende") or "").split("|") if "=" in x)
    return urls.get(m[1], "")


def ssrq_id(page: str) -> str:
    return re.sub(r"^[ve]/(.+?)/d/(.+)\.html$", r"\1/\2", page)


def _extern(title: str, werke: dict, vols: dict, href: str) -> str:
    """A linked work that config/werke.tsv does not have: a node of its own, named by the title of the link."""
    for start, key in LINKED.items():
        if title.startswith(start):
            return key
    hit = next(read.works(title + " I 1"), None)
    if hit:
        return hit.key
    name = re.split(r", (?:S\.|Bd\.|n\.)|, Argovia| \(e-rara| : ", title)[0].strip()
    key = "x-" + re.sub(r"[^a-z0-9]+", "-", name.lower())[:40].strip("-")
    vols.setdefault(
        key, {"id": key, "sammlung": "werk", "kurz": name[:40], "titel": title[:160], "art": "literatur", "url": href}
    )
    return key


def _evaluations(add, drop, vols, journal, stand, found) -> None:
    ea, sq = EDS["ea"], EDS["ssrq"]

    def rows(name):
        f = source(name)
        cfg = CONFIG["auswertungen"][name]
        sha = hashlib.sha256(f.read_bytes()).hexdigest()[:16] if f.exists() else "fehlt"
        if sha != cfg["sha256"]:
            raise SystemExit(f"{f}: {sha}, config/verweise.toml verlangt {cfg['sha256']}")
        stand["auswertungen"][name] = {"datei": cfg["pfad"], "sha256": sha}
        return list(csv.DictReader(f.open(), delimiter="\t")) if f.suffix == ".tsv" else read_jsonl(f)

    def pid(s: str) -> str:  # EA_6_1_II-H02#art-385 -> EA_6_1_II/H02
        return s.split("#")[0].replace("-", "/", 1)

    for r in rows("ea_intern"):
        if not r["to"] or pid(r["to"]) not in ea.pieces or pid(r["from"]) not in ea.pieces:
            drop["EA intern: ohne Ziel"] += 1
            continue
        art = "artikel" if r["kind"] == "absch" else "abschied"
        add(
            pid(r["from"]),
            pid(r["to"]),
            "stueck",
            art,
            "projekt",
            r["label"],
            None,
            r["anchor"] or "",
            r["from"].partition("#")[2],
        )
    for r in rows("ssrq_ea"):
        von = ssrq_id(r["ssrq_page"])
        if von not in sq.pieces or not r["volume"]:
            drop["SSRQ → EA: ohne Band oder Stück"] += 1
            continue
        nach, stufe = (
            (pid(r["piece"]), "stueck") if r["piece"] and r["level"] == "stueck" else (r["volume"], r["level"])
        )
        add(
            von,
            nach,
            stufe if stufe in ("stueck", "seite") else "band",
            r.get("art_verweis") or _role_of(found, von, r["raw"]),
            "projekt",
            r["raw"],
            r["page"] if stufe == "seite" else None,
            r["anchor"] or "",
        )
    for r in rows("ea_gleich"):
        t = from_href("ea", "", r["ziel"])
        if t and t[0] and pid(r["id"]) in ea.pieces:
            add(pid(r["id"]), t[0], t[1], "gleicher Text", "projekt", r["edition"])
    arts = {r["pid"]: r for r in rows("eperiodica_artikel")}
    names = {}
    for r in arts.values():
        if r["journal"] not in journal:
            journal[r["journal"]] = r["journal"]
            names[r["journal"]] = JOURNALS.get(r["journal"], r["journal"])
            vols[r["journal"]] = {
                "id": r["journal"],
                "sammlung": "zeitschrift",
                "kurz": names[r["journal"]][1],
                "titel": names[r["journal"]][0],
                "art": "zeitschrift",
                "url": f"https://www.e-periodica.ch/digbib/volumes?UID={r['journal']}",
            }
        ARTICLES[r["pid"]] = {
            "id": f"{journal[r['journal']]}/{r['pid']}",
            "nr": str(r["volume"] or ""),
            "titel": r["title"],
            "jahr": r["year"],
            "pfad": r["url"],
        }
    for r in rows("eperiodica"):
        if r["pid"] not in ARTICLES or not r["volume"]:
            drop["e-periodica → EA: ohne Band"] += 1
            continue
        stueck = r["level"] == "stueck" and r["piece"]
        add(
            ARTICLES[r["pid"]]["id"],
            pid(r["piece"]) if stueck else r["volume"],
            "stueck" if stueck else "seite" if r["level"] == "seite" else "band",
            "verweis",
            "projekt",
            r["raw"],
            r["page"] if r["level"] == "seite" else None,
            r["anchor"] or "",
        )
    have = defaultdict(set)
    for r in rows("eperiodica_apparat"):
        if r["pid"] in ARTICLES and pid(r["piece"]) in ea.pieces:
            add(pid(r["piece"]), ARTICLES[r["pid"]]["id"], "stueck", "druck", "projekt", r["raw"], r["page"])
            have[pid(r["piece"])].add(r["raw"])


def _role_of(found: dict, von: str, raw: str) -> str:
    """What the SSRQ piece cites the Abschied for, from the project's link with the same text, else «verweis»."""
    for r in found.get(von, ({}, []))[1]:
        if "ea_print" in r.get("href", "") and (raw[:12] in r["raw"] or r["raw"][-12:] in raw):
            return r["art"]
    return "verweis"


ARTICLES: dict[str, dict] = {}
# a link on these words alone stands in the SSRQ at another citation («StadtARap, Bd. A 20, Nr.» 8, «Ambühl, Geschichte, S.»)
BARE = re.compile(r"(?:Geschichte,? ?)?(?:N?r|S|Bd)\.?$")
LINKED = {
    "Fontes rerum Bernensium": "frb",
    "Amtliche Sammlung": "",
    "Katalogeintrag": "",
    "Staatsarchiv": "",
    "A. Ph. von Segesser": "segesser",
    "Aegidius Tschudi": "tschudi",
    "Die Regesten der Archive": "stettler",  # Rickenmann's part is always cited with its number, so read by pattern
    "Dierauer": "dierauer",
    "Emil Krüger": "krueger",
    "Feller": "feller",
    "Flavian Egger": "egger",
    "H. Wartmann, Der Hof Widnau": "widnau",
    "Jacob Grimm": "grimm",
    "Th. von Mohr, Codex": "mohr",
    "Thurgauisches Urkundenbuch": "tub",
}  # titles of links; "": no work of its own
JOURNALS = {
    r["uid"]: (r["name"], r["kurz"])
    for r in csv.DictReader((Path(__file__).parents[2] / "config/zeitschriften.tsv").open(), delimiter="\t")
}


def write(edges: list[dict], vols: dict, stand: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*.csv"):
        f.unlink()
    used = {x[k] for x in edges for k in ("von", "nach")}
    vol_of = {v: r["sammlung"] for v, r in vols.items()}
    by = defaultdict(list)
    for x in edges:
        by[vol_of[x["von"].split("/")[0]]].append(x)
    for coll, rows in by.items():
        _csv(
            OUT / f"von_{coll}.csv",
            COLS,
            sorted(rows, key=lambda x: (x["von"], x["nach"], x["zitat"], x["seite"] or 0)),
        )
    used_vols = {u.split("/")[0] for u in used}
    _csv(OUT / "baende.csv", VCOLS, [r for v, r in sorted(vols.items()) if v in used_vols or r["art"] == "edition"])
    pieces = [
        {"id": p.id, "nr": p.nr, "titel": p.title[:140], "jahr": p.year or "", "pfad": p.path}
        for e in EDS.values()
        for p in e.pieces.values()
        if p.id in used
    ]
    pieces += [a for a in ARTICLES.values() if a["id"] in used]
    _csv(OUT / "stuecke.csv", PCOLS, sorted(pieces, key=lambda r: r["id"]))
    stand["verweise"] = len(edges)
    stand["nach_paar"] = dict(
        sorted(Counter(f"{vol_of[x['von'].split('/')[0]]} → {vol_of[x['nach'].split('/')[0]]}" for x in edges).items())
    )
    stand["nach_stufe"] = dict(Counter(x["stufe"] for x in edges))
    stand["nach_art"] = dict(Counter(x["art"] for x in edges))
    stand["nach_herkunft"] = dict(Counter(x["herkunft"] for x in edges))
    stand["verworfen"] = dict(stand["verworfen"].most_common())
    (OUT / "stand.json").write_text(json.dumps(stand, ensure_ascii=False, indent=1) + "\n")


def _csv(path: Path, cols: tuple[str, ...], rows: list[dict]) -> None:
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    print(json.dumps(collect(), ensure_ascii=False, indent=1))
