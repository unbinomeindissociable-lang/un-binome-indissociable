"""One-off reorganisation (Dec 2026): move themes to their new category (catalog_def.RECLASS), delete the emptied
categories SR, FDF, EMP, DOC, and keep only the JSP public in the JSP category texts. Ids never change, so progress,
attempts and validations are kept. Idempotent. Usage: python reorg_categories.py
"""
import asyncio
import os
import re
from pathlib import Path

from bson import ObjectId
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

from catalog_def import RECLASS

load_dotenv(Path(__file__).parent.parent / ".env")
db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
SPE_ORDER = {"SR": 0, "FDF": 1}

JSP_SUBS = [  # most specific first
    (r"jeunes sapeurs-pompiers et (de )?jeunes marins-pompiers", "jeunes sapeurs-pompiers"),
    (r"jeune sapeur-pompier et (de )?jeune marin-pompier", "jeune sapeur-pompier"),
    (r"jeunes sapeurs-pompiers ou (de )?jeunes marins-pompiers", "jeunes sapeurs-pompiers"),
    (r"jeune sapeur-pompier ou (de )?jeune marin-pompier", "jeune sapeur-pompier"),
    (r"\b(BN|A)?JSP ?/ ?(BN|A)?JMP\b", r"\1JSP"), (r"\bJMP ?/ ?JSP\b", "JSP"),
    (r"JSP ?/ ?JMP", "JSP"), (r"JSP et JMP", "JSP"), (r"JSP ou JMP", "JSP"), (r"JSP-JMP", "JSP"),
    (r"\s?\((?:et |ou )?JMP\)", ""), (r"(,| et| ou) (les |des |aux )?JMP\b", ""),
    (r"(,| et| ou) (les |des |aux )?jeunes marins-pompiers", ""), (r"(,| et| ou) (le |du |au )?jeune marin-pompier", ""),
]


def jsp(text):
    if not isinstance(text, str):
        return text
    for a, b in JSP_SUBS:
        text = re.sub(a, b, text, flags=re.I)
    return text


async def main():
    spec = {s["code"]: str(s["_id"]) for s in await db.specialties.find().to_list(50)}
    moved = []
    for t in await db.themes.find({"source": {"$in": list(RECLASS)}}).to_list(200):
        cat, group = RECLASS[t["source"]]
        sid = spec[cat]
        old = next((c for c, i in spec.items() if i == t["specialty_id"]), "?")
        if t["specialty_id"] != sid:
            tid = str(t["_id"])
            chs = [str(c["_id"]) for c in await db.chapters.find({"theme_id": tid}, {"_id": 1}).to_list(1000)]
            scs = [str(c["_id"]) for c in await db.subchapters.find({"chapter_id": {"$in": chs}}, {"_id": 1}).to_list(5000)]
            cids = [str(c["_id"]) for c in await db.courses.find({"subchapter_id": {"$in": scs}}, {"_id": 1}).to_list(10000)]
            await db.themes.update_one({"_id": t["_id"]}, {"$set": {"specialty_id": sid, "moved_from": old}})
            await db.chapters.update_many({"theme_id": tid}, {"$set": {"specialty_id": sid}})
            await db.subchapters.update_many({"_id": {"$in": [ObjectId(x) for x in scs]}}, {"$set": {"specialty_id": sid}})
            await db.courses.update_many({"_id": {"$in": [ObjectId(x) for x in cids]}}, {"$set": {"specialty_id": sid}})
            for col in ("questions", "attempts", "mistakes"):
                await db[col].update_many({"course_id": {"$in": cids}}, {"$set": {"specialty_id": sid}})
            await db.attempts.update_many({"theme_id": tid}, {"$set": {"specialty_id": sid}})
            moved.append((old, cat, t["title"], len(cids)))
        if cat == "SPE":
            await db.themes.update_one({"_id": t["_id"]}, {"$set": {"order": SPE_ORDER.get(group, 2) * 10 + (t.get("order") or 0) % 10 - 30}})
    for old, cat, title, n in moved:
        print(f"{old} -> {cat} | {title} | {n} cours")
    for code in ("SR", "FDF", "EMP", "DOC"):
        if code in spec:
            left = await db.themes.count_documents({"specialty_id": spec[code]})
            if left == 0:
                await db.attempts.update_many({"specialty_id": spec[code]}, {"$set": {"specialty_id": spec["SPE"]}})
                await db.specialties.delete_one({"_id": ObjectId(spec[code])})
                print("deleted category", code)
            else:
                print("NOT deleted (themes left)", code, left)
    # JSP only: specialty, themes, chapters, subchapters, courses (text, references), questions
    sid = spec["JSP"]
    await db.specialties.update_one({"_id": ObjectId(sid)}, {"$set": {"title": "JSP", "description": "Jeunes sapeurs-pompiers : cycles de formation JSP 1 à JSP 4 et animateurs."}})
    n = 0
    for col, fields in (("themes", ["title", "description"]), ("chapters", ["title", "description"]), ("subchapters", ["title", "description"]),
                        ("courses", ["title", "description", "content", "source_doc"])):
        for d in await db[col].find({"specialty_id": sid}).to_list(10000):
            upd = {f: jsp(d.get(f)) for f in fields if d.get(f) and jsp(d.get(f)) != d.get(f)}
            if col == "courses":
                refs = [{**r, "title": jsp(r["title"])} for r in d.get("references") or []]
                if refs != (d.get("references") or []):
                    upd["references"] = refs
                if d.get("schemas"):
                    sch = eval_schemas(d["schemas"])
                    if sch != d["schemas"]:
                        upd["schemas"] = sch
            if upd:
                await db[col].update_one({"_id": d["_id"]}, {"$set": upd})
                n += 1
    for q in await db.questions.find({"specialty_id": sid}).to_list(20000):
        upd = {"prompt": jsp(q["prompt"]), "explanation": jsp(q.get("explanation", "")),
               "options": [{**o, "text": jsp(o["text"])} for o in q["options"]]}
        if any(upd[k] != q.get(k) for k in upd):
            await db.questions.update_one({"_id": q["_id"]}, {"$set": upd})
            n += 1
    print("JSP texts updated", n)
    os._exit(0)


def eval_schemas(schemas):
    import json
    return json.loads(jsp(json.dumps(schemas, ensure_ascii=False)))


asyncio.run(main())
