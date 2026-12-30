"""Read the files of a source at its pinned commit straight from git, without a checkout.

The document lists need whole trees (50 000 piece pages of the SSRQ), too many for one request per file. Each
source with a [<source>.documents] table in config/sources.toml gets a bare repository in data/raw/git/<source>:
the commit comes without its blobs, then the blobs of the wanted paths in a few large packs.

VV_MIRRORS=<folder>: if <folder>/<repo name> is a clone that already holds the commit, its objects are used and
nothing is downloaded.
"""
from __future__ import annotations

import fnmatch
import os
import subprocess
import threading
from pathlib import Path

from .common import RAW, sources

GIT = RAW / "git"
BATCH = 20000


def _git(repo: Path, *args, stdin: bytes | None = None, lazy: bool = False, check: bool = True) -> bytes:
    env = {**os.environ, "GIT_NO_LAZY_FETCH": "0" if lazy else "1"}
    r = subprocess.run(["git", "-C", str(repo), *args], input=stdin, capture_output=True, env=env)
    if check and r.returncode:
        raise RuntimeError(f"git {' '.join(args[:3])}: {r.stderr.decode()[-400:]}")
    return r.stdout


def spec(source: str) -> dict:
    """The documents table of a source, with repo and commit inherited from the source itself."""
    cfg = sources()[source]
    return {"repo": cfg.get("repo"), "commit": cfg.get("commit"), **cfg["documents"]}


def _mirror(repo_name: str, sha: str) -> Path | None:
    base = os.environ.get("VV_MIRRORS")
    clone = Path(base).expanduser() / repo_name if base else None
    if clone and clone.exists() and _git(clone, "cat-file", "-t", sha, check=False).strip() == b"commit":
        return Path(_git(clone, "rev-parse", "--path-format=absolute", "--git-common-dir").decode().strip())
    return None


def tree(source: str) -> dict[str, str]:
    """path -> blob id of the wanted files. Fetches the commit if it is not there yet."""
    s = spec(source)
    repo = GIT / source
    if not (repo / "HEAD").exists():
        repo.mkdir(parents=True, exist_ok=True)
        _git(repo, "init", "-q", "--bare")
    if _git(repo, "cat-file", "-t", s["commit"], check=False).strip() != b"commit":
        if m := _mirror(s["repo"].split("/")[1], s["commit"]):
            (repo / "objects" / "info").mkdir(parents=True, exist_ok=True)
            (repo / "objects" / "info" / "alternates").write_text(f"{m}/objects\n")
        else:
            _git(repo, "config", "remote.origin.url", f"https://github.com/{s['repo']}.git")
            _git(repo, "config", "remote.origin.promisor", "true")
            _git(repo, "config", "remote.origin.partialclonefilter", "blob:none")
            _git(repo, "fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", s["commit"], lazy=True)
    out = {}
    base = f"{s['root']}/" if s.get("root") else ""  # a site in a folder of the repository: its paths count from there
    roots = sorted({base + (p.split("*")[0].rsplit("/", 1)[0] if "*" in p else p) for p in s["paths"]})
    for line in _git(repo, "ls-tree", "-r", "-z", s["commit"], "--", *roots).decode().split("\0"):
        if line:
            meta, path = line.split("\t", 1)
            path = path.removeprefix(base)
            if any(fnmatch.fnmatchcase(path, p) for p in s["paths"]):
                out[path] = meta.split()[2]
    return out


def _complete(repo: Path, oids: list[str]) -> None:
    ask = "".join(f"{o}\n" for o in oids).encode()
    have = _git(repo, "cat-file", "--batch-check", stdin=ask).decode().splitlines()
    miss = [x.split()[0] for x in have if x.endswith(" missing")]
    for i in range(0, len(miss), BATCH):
        _git(repo, "-c", "fetch.negotiationAlgorithm=noop", "fetch", "-q", "origin", "--no-tags",
             "--no-write-fetch-head", "--recurse-submodules=no", "--filter=blob:none", "--stdin",
             stdin="".join(f"{o}\n" for o in miss[i:i + BATCH]).encode(), lazy=True)


def files(source: str, pattern: str = "*"):
    """(path, bytes) of every wanted file that matches the pattern, in path order."""
    want = sorted((p, o) for p, o in tree(source).items() if fnmatch.fnmatchcase(p, pattern))
    repo = GIT / source
    _complete(repo, [o for _, o in want])
    proc = subprocess.Popen(["git", "-C", str(repo), "cat-file", "--batch"], stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, env={**os.environ, "GIT_NO_LAZY_FETCH": "1"})

    def feed():
        for _, o in want:
            proc.stdin.write(f"{o}\n".encode())
        proc.stdin.close()
    threading.Thread(target=feed, daemon=True).start()
    for path, _ in want:
        head = proc.stdout.readline().split()
        if head[-1] == b"missing":
            raise RuntimeError(f"{source}: {path} missing")
        data = proc.stdout.read(int(head[2]))
        proc.stdout.read(1)
        yield path, data
    proc.wait()


def one(source: str, path: str) -> bytes:
    return next(data for _, data in files(source, path))
