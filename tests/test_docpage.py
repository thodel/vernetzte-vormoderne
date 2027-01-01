"""dokumente.js counts the pairs of a cell itself: the list behind a number must be as long as the number says."""

import json
import subprocess
from collections import Counter
from pathlib import Path

import numpy as np

from vv.docmap import GRADES, KINDS
from vv.refs.site import file_name

DOK = Path(__file__).resolve().parents[1] / "site" / "data" / "dok"


def test_the_links_of_each_pair_of_sources_are_as_many_as_the_matrix_says():
    stand = json.loads((DOK / "stand.json").read_text())
    ids = [s["id"] for s in stand["sources"]]
    source = np.fromfile(DOK / "punkte.bin", np.uint8).reshape(-1, 6)[:, 0]
    small = [(name, "u1") for name in "kpeo"]
    line = np.fromfile(DOK / "linien.bin", [("a", "<u4"), ("b", "<u4"), *small, ("rest", "u1", 4)])
    got = Counter()
    for a, b, k, e, o in zip(line["a"], line["b"], line["k"], line["e"], line["o"], strict=True):
        pair = "|".join(ids[i] for i in sorted((source[a], source[b])))
        got[pair, k] += 1
        if o:
            got[pair, len(KINDS) + o - 1] += 1
        got[pair, len(KINDS) + len(GRADES)] += int(k not in (3, 4, 5, 7) and not e)
    for pair, numbers in stand["matrix"].items():
        assert numbers == [got[pair, k] for k in range(len(numbers))], pair


def test_every_volume_with_references_has_its_own_file_whatever_the_case():
    data = DOK.parent / "verweise"
    net = json.loads((data / "netz.json").read_text())
    volumes = net["baende"]
    # the names as git has them: a Mac finds JUSTINGER.json under justinger.json too, the website does not
    tracked = subprocess.run(["git", "ls-files"], cwd=data, capture_output=True, text=True, check=True).stdout.split(
        "\n"
    )
    for folder, end in (("von", 0), ("nach", 1)):
        count = Counter()
        for row in net["zahlen"]:
            count[row[end]] += row[-1]
        names = {v: file_name(volumes[v][0], volumes[v][1]) for v in count}
        assert len({n.lower() for n in names.values()}) == len(names)
        for v, n in count.items():
            got = json.loads((data / folder / f"{names[v]}.json").read_text())
            found = got["verweise"] if folder == "von" else [x for s in got.values() for r in s.values() for x in r]
            assert n == len(found), names[v]
            assert f"{folder}/{names[v]}.json" in tracked, names[v]
