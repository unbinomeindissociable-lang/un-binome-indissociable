"""Generate extra QCM so every PSE / PSC course reaches at least 20 questions.

Usage: python generate_qcm_more.py   (resumable, writes seeds/qcm_extra.json keyed "PSE:<code>" / "PSC:<code>")
"""
import asyncio
import json
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from emergentintegrations.llm.chat import LlmChat, UserMessage

ROOT = Path(__file__).parent
load_dotenv(ROOT.parent / ".env")
KEY = os.environ["EMERGENT_LLM_KEY"]
OUT = ROOT / "qcm_extra.json"
TARGET = 20

SYSTEM = """Tu es formateur de secourisme français (PSC, PSE 1, PSE 2) et tu rédiges des QCM de révision FIDÈLES aux
Références techniques nationales (DGSCGC). N'invente aucune information absente de la fiche fournie.
Réponds UNIQUEMENT avec un tableau JSON valide, sans texte autour :
[{"prompt": "question", "options": [{"text": "...", "correct": true/false}], "explanation": "explication courte (1-2 phrases) basée sur la fiche"}]
Règles : questions variées (définition, signes, conduite à tenir, ordre des gestes, valeurs chiffrées, erreurs à éviter,
mise en situation courte), 3 ou 4 options, environ un quart des questions avec 2 bonnes réponses, distracteurs
plausibles, pas de "toutes les réponses" ni "aucune", pas de doublon avec les questions existantes."""


def parse(text: str):
    m = re.search(r"\[.*\]", text, re.S)
    out = []
    for q in json.loads(m.group(0)):
        opts = [o for o in q.get("options", []) if str(o.get("text", "")).strip()]
        if len(opts) >= 2 and any(o.get("correct") for o in opts) and q.get("prompt"):
            out.append({"prompt": q["prompt"].strip(), "explanation": (q.get("explanation") or "").strip(),
                        "options": [{"text": o["text"].strip(), "correct": bool(o.get("correct"))} for o in opts]})
    return out


async def gen(key, f, existing, sem, results):
    need = TARGET - len(existing) + 2  # small margin for invalid items
    async with sem:
        for attempt in range(3):
            try:
                chat = LlmChat(api_key=KEY, session_id=f"qx-{key}-{attempt}", system_message=SYSTEM) \
                    .with_model("anthropic", "claude-sonnet-5-5")
                txt = await chat.send_message(UserMessage(
                    text=f"Fiche {f['code']} — {f['title']}\nRédige {need} NOUVELLES questions.\n"
                         f"Questions déjà existantes (à ne pas répéter) :\n- " + "\n- ".join(existing)
                         + f"\n\nTEXTE DE LA FICHE :\n{f['content'][:20000]}"))
                qs = parse(txt)
                if len(qs) < need - 4:
                    raise ValueError(f"only {len(qs)}")
                results[key] = qs
                print("ok", key, len(qs), flush=True)
                return
            except Exception as e:
                print("retry", key, attempt, repr(e)[:120], flush=True)
        print("FAILED", key, flush=True)


async def main():
    results = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    jobs = []
    pse_ai = json.loads((ROOT / "pse_ai.json").read_text(encoding="utf-8"))
    for f in json.loads((ROOT / "pse_rtn.json").read_text(encoding="utf-8"))["fiches"]:
        if f["code"] in pse_ai and len(f["content"]) > 50:
            jobs.append((f"PSE:{f['code']}", f, [q["prompt"] for q in pse_ai[f["code"]]["questions"]]))
    psc_ai = json.loads((ROOT / "psc_ai.json").read_text(encoding="utf-8"))
    for f in json.loads((ROOT / "psc_rtn.json").read_text(encoding="utf-8"))["fiches"]:
        item = psc_ai.get(f["code"], {})
        f = {**f, "content": (f.get("content") or "") + "\n\n" + item.get("essentiel", "")}
        jobs.append((f"PSC:{f['code']}", f, [q["prompt"] for q in item.get("questions", [])]))
    todo = [j for j in jobs if j[0] not in results]
    sem = asyncio.Semaphore(6)
    tasks = [asyncio.create_task(gen(k, f, ex, sem, results)) for k, f, ex in todo]
    for i in range(0, len(tasks), 12):
        await asyncio.gather(*tasks[i:i + 12])
        OUT.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    OUT.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print("DONE", len(results), "/", len(jobs))


asyncio.run(main())
