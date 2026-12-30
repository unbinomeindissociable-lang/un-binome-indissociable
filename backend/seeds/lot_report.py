"""Lot report: courses written, merges, documents used, scanned docs transcribed, contradictions, remaining.
Usage: python lot_report.py INC  -> prints markdown and writes static/exports/rapport_lot_<cat>.md
"""
import json
import sys
from pathlib import Path

from catalog_def import THEMES

ROOT = Path(__file__).parent
cat = sys.argv[1]
plan = json.loads((ROOT / "catalog_plan.json").read_text(encoding="utf-8"))
docs = json.loads((ROOT / "catalog_docs.json").read_text(encoding="utf-8"))
ai = json.loads((ROOT / "catalog_ai.json").read_text(encoding="utf-8"))
merges = json.loads((ROOT / "catalog_merge.json").read_text(encoding="utf-8")).get(cat, {})
titles, theme_of = {}, {}
for t in THEMES:
    if t[0] != cat:
        continue
    for ch in plan.get(f"{t[0]}-{t[1]}", {}).get("chapters", []):
        for sc in ch["subchapters"]:
            for co in sc["courses"]:
                k = f"CAT-{t[0]}-{t[1]}:{ch['code']}-{sc['code']}-{co['code']}"
                titles[k], theme_of[k] = co["title"], t[3]
absorbed = {a for m in merges.get("merges", []) for a in m["absorb"]}
written = [k for k in titles if k in ai]
todo = [k for k in titles if k not in ai and k not in absorbed]
used = sorted({d for k in written for d in ai[k]["docs"]})
L = [f"# Rapport de lot — {cat}", "",
     f"- Cours planifiés : {len(titles)} · rédigés : {len(written)} · absorbés par fusion : {len(absorbed)} · restant à compléter : {len(todo)}",
     f"- Questions rédigées : {sum(len(ai[k]['questions']) for k in written)} · schémas étape par étape : {sum(len(ai[k].get('schemas', [])) for k in written)}", "",
     "## Cours rédigés", *[f"- {theme_of[k]} › {titles[k]} ({len(ai[k]['questions'])} questions)" for k in written], "",
     "## Cours fusionnés (gardé ← absorbés)"]
for m in merges.get("merges", []):
    L.append(f"- **{titles.get(m['keep'], m['keep'])}** ← " + ", ".join(titles.get(a, a) for a in m["absorb"]) + f" — {m['reason']}")
L += ["", "## Gardés séparés (niveaux ou compétences différents)",
      *[f"- " + " / ".join(titles.get(c, c) for c in x["courses"]) + f" — {x['reason']}" for x in merges.get("kept_apart", [])], "",
      "## Documents utilisés", *[f"- {d} · {docs[d]['type']} · {docs[d]['title']} · {docs[d]['status']} · {docs[d]['url']}" for d in used], "",
      "## Documents scannés transcrits (lecture automatique)", *[f"- {d} · {docs[d]['title']}" for d in used if docs[d]["status"] == "scan"], "",
      "## Contradictions relevées entre documents"]
contra = [(k, c) for k in written for c in ai[k].get("contradictions", []) if c]
L += [f"- {titles[k]} : {c}" for k, c in contra] or ["- Aucune contradiction relevée."]
L += ["", "## Reste à faire"] + ([f"- {theme_of[k]} › {titles[k]} (aucun extrait lisible)" for k in todo] or ["- Rien pour ce lot."])
out = "\n".join(L)
(ROOT.parent / "static" / "exports" / f"rapport_lot_{cat.lower()}.md").write_text(out, encoding="utf-8")
print(out[:3000])
print("...", len(written), len(absorbed), len(todo), len(contra))
