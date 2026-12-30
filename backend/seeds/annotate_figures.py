"""Mark every sensitive figure that could not be checked against the sources with « (à vérifier) » in the course text.
Usage: python annotate_figures.py FDF   (reads chiffres_non_verifies / chiffres_scan of seeds/catalog_ai.json)
"""
import asyncio
import json
import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

ROOT = Path(__file__).parent
load_dotenv(ROOT.parent / ".env")
db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
MARK = " (à vérifier)"


def pattern(fig):
    num, unit = re.match(r"([\d.]+)\s?(.*)", fig).groups()
    whole, _, dec = num.partition(".")
    groups = re.sub(r"(?<=\d)(?=(\d{3})+$)", "#", whole).split("#")  # 10000 -> 10#000
    n = r"[ \u202f\u00a0.]?".join(groups) + (rf"[.,]{dec}" if dec else "")
    return re.compile(rf"(?<![\d.,]){n}\s?{re.escape(unit)}(?!{re.escape(MARK)})")


async def main(cat):
    ai = json.loads((ROOT / "catalog_ai.json").read_text(encoding="utf-8"))
    total = 0
    for k, r in ai.items():
        if not k.startswith(f"CAT-{cat}-"):
            continue
        figs = sorted(set(r.get("chiffres_non_verifies", [])) | set(r.get("chiffres_scan", [])), key=len, reverse=True)
        if not figs:
            continue
        source, code = k.split(":", 1)
        c = await db.courses.find_one({"source": source, "code": code, "link_of": {"$exists": False}})
        if not c:
            continue
        text, n = c["content"], 0
        for f in figs:
            text, k_n = pattern(f).subn(lambda m: m.group(0) + MARK, text)
            n += k_n
        await db.courses.update_one({"_id": c["_id"]}, {"$set": {"content": text, "a_verifier": figs}})
        total += n
        print(code, n, figs)
    print("marked", total)
    os._exit(0)


asyncio.run(main(sys.argv[1]))
