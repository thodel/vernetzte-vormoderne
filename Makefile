PY ?= .venv/bin/python

.PHONY: venv fetch norm docs textlinks mentions docmap samedoc cases gegenstuecke metagrid qlever link bio checkids site ehen verweise serve test all
venv:
	python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt
fetch:
	$(PY) -m vv.fetch
norm:
	$(PY) -m vv.adapters
docs:
	$(PY) -m vv.adapters --docs
textlinks:
	$(PY) -m vv.textlinks
mentions:
	$(PY) -m vv.mentions
docmap: mentions
	$(PY) -m vv.docmap site
samedoc:
	$(PY) -m vv.samedoc
cases:
	$(PY) -m vv.cases
gegenstuecke:
	$(PY) -m vv.gegenstuecke
metagrid:
	$(PY) -m vv.metagrid --limit 3000
qlever:
	$(PY) -m vv.qlever
link:
	$(PY) -m vv.link
checkids:
	$(PY) -m vv.checkids
bio:
	$(PY) -m vv.bio
site:
	$(PY) -m vv.site
ehen:
	$(PY) -m vv.ehen
verweise:
	$(PY) -m vv.refs.collect
	$(PY) -m vv.refs.site
serve:
	$(PY) -m http.server 8000 --directory site
test:
	$(PY) -m pytest -q tests
all: norm link bio site
