"""Rewrite wrong options so the correct answer cannot be spotted by its length (catalogue courses).
Updates MongoDB questions and seeds/catalog_ai.json. Usage: python rebalance_qcm.py INC
"""
import asyncio
import json
import os
import sys
import uuid
from pathlib import Path

from dotenv import load_dotenv
from emergentintegrations.llm.chat import LlmChat, UserMessage
from motor.motor_asyncio import AsyncIOMotorClient

ROOT = Path(__file__).parent
load_dotenv(ROOT.parent / ".env")
db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
SYS = ("Tu reçois des QCM de sécurité civile en JSON. Pour chaque question, réécris UNIQUEMENT les options fausses pour "
       "qu'elles aient à peu près la même longueur et le même niveau de détail que la bonne réponse, tout en restant "
       "clairement fausses et plausibles. Ne modifie jamais la bonne réponse ni l'énoncé. Réponds en JSON : "
       '[{"i": index, "options": [{"text": "...", "correct": bool}, ...]}] dans le même ordre d\'options.')


def biased(q):
    good = [o for o in q["options"] if o.get("correct")]
    if len(good) != 1:
        return False
    return len(good[0]["text"]) > max(len(o["text"]) for o in q["options"] if not o.get("correct"))


async def fix(batch):
    chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=str(uuid.uuid4()), system_message=SYS) \
        .with_model("anthropic", "claude-sonnet-4-5-20250929")
    payload = [{"i": i, "prompt": q["prompt"], "options": q["options"]} for i, q in enumerate(batch)]
    raw = await chat.send_message(UserMessage(text=json.dumps(payload, ensure_ascii=False)))
    raw = raw[raw.find("["): raw.rfind("]") + 1]
    return json.loads(raw)


async def main(cat):
    ai_path = ROOT / "catalog_ai.json"
    ai = json.loads(ai_path.read_text(encoding="utf-8"))
    courses = await db.courses.find({"ai_written": True, "source": {"$regex": f"^CAT-{cat}-"}}, {"_id": 1, "source": 1, "code": 1}).to_list(5000)
    sem = asyncio.Semaphore(6)
    done = 0

    async def one(c):
        nonlocal done
        qs = [q for q in await db.questions.find({"course_id": str(c["_id"])}).to_list(200) if biased(q)]
        if not qs:
            return
        async with sem:
            for attempt in range(3):
                try:
                    res = await fix([{"prompt": q["prompt"], "options": [{"text": o["text"], "correct": bool(o.get("correct"))} for o in q["options"]]} for q in qs])
                    break
                except Exception as e:  # noqa: BLE001
                    print("retry", c["code"], attempt, str(e)[:80])
            else:
                return
        entry = ai.get(f"{c['source']}:{c['code']}", {})
        for r in res:
            q = qs[r["i"]]
            new = r["options"]
            if len(new) != len(q["options"]) or [o["correct"] for o in new] != [bool(o.get("correct")) for o in q["options"]]:
                continue
            await db.questions.update_one({"_id": q["_id"]}, {"$set": {"options": new}})
            for eq in entry.get("questions", []):
                if eq["prompt"] == q["prompt"]:
                    eq["options"] = new
        done += 1
        print("ok", c["code"], len(qs), flush=True)

    await asyncio.gather(*(one(c) for c in courses))
    ai_path.write_text(json.dumps(ai, ensure_ascii=False, indent=1), encoding="utf-8")
    left = sum(biased(q) for q in await db.questions.find({"source": {"$regex": f"^CAT-{cat}-"}}).to_list(10000))
    print("DONE", done, "still biased", left)


asyncio.run(main(sys.argv[1]))
