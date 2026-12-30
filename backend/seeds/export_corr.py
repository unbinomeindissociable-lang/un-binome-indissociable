"""Correspondence table (official documents -> courses), regenerated from the database after each lot.
Writes static/exports/correspondance.csv and .md. Usage: python export_corr.py
"""
import asyncio
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

ROOT = Path(__file__).parent
load_dotenv(ROOT.parent / ".env")
db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
DOCS = json.loads((ROOT / "catalog_docs.json").read_text(encoding="utf-8"))
ETAT = {"ok": "lisible", "scan": "scanné (lecture automatique)", "absent": "inaccessible"}
OUT = ROOT.parent / "static" / "exports"


async def main():
    spec = {str(s["_id"]): s["code"] for s in await db.specialties.find().to_list(50)}
    themes = {t["source"]: t["title"] for t in await db.themes.find({}, {"source": 1, "title": 1}).to_list(500)}
    courses = await db.courses.find({"references.0": {"$exists": True}},
                                    {"title": 1, "source": 1, "specialty_id": 1, "references": 1, "link_of": 1,
                                     "published": 1, "merged_into": 1, "content": 1}).to_list(10000)
    by_doc = {}
    for c in courses:
        if c.get("merged_into"):
            state = "fusionné (renvoi)"
        elif c.get("link_of"):
            state = "renvoi"
        else:
            state = "rédigé" if len(c.get("content") or "") > 300 else "à rédiger"
        for r in c["references"]:
            by_doc.setdefault(r["doc"], []).append((spec.get(c.get("specialty_id"), ""), themes.get(c["source"], c["source"]), c["title"], state))
    head = ["Document", "Type", "Titre", "État", "Lien", "Catégorie", "Thème", "Cours", "Statut du cours"]
    rows = []
    for d, info in sorted(DOCS.items()):
        base = [d, info["type"], info["title"], ETAT.get(info["status"], info["status"]), info.get("url", "")]
        for cat, th, title, state in by_doc.get(d, [("", "", "aucun cours rattaché", "")]):
            rows.append(base + [cat, th, title, state])
    (OUT / "correspondance.csv").write_text("\ufeff" + "\n".join(";".join(str(x).replace(";", ",") for x in r) for r in [head] + rows), encoding="utf-8")
    md = ["# Tableau de correspondance — documents officiels → cours", "",
          f"{len(DOCS)} documents · {sum(1 for v in DOCS.values() if v['status'] == 'ok')} lisibles · "
          f"{sum(1 for v in DOCS.values() if v['status'] == 'scan')} scannés · {sum(1 for v in DOCS.values() if v['status'] == 'absent')} inaccessibles", "",
          "| " + " | ".join(h for h in head if h != "Lien") + " |", "|" + "---|" * (len(head) - 1)]
    md += ["| " + " | ".join(str(x).replace("|", "/") for i, x in enumerate(r) if i != 4) + " |" for r in rows]
    (OUT / "correspondance.md").write_text("\n".join(md), encoding="utf-8")
    print("docs", len(DOCS), "rows", len(rows), "docs without course", sum(1 for d in DOCS if d not in by_doc))
    os._exit(0)


asyncio.run(main())
