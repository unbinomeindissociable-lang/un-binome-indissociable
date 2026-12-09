"""Generate concise course content, a step schema and QCM for each RTN PSE fiche with Claude.

Usage: python generate_pse_ai.py   (resumable, writes seeds/pse_ai.json)
"""
import asyncio
import json
import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv
from emergentintegrations.llm.chat import LlmChat, UserMessage

ROOT = Path(__file__).parent
load_dotenv(ROOT.parent / ".env")
KEY = os.environ["EMERGENT_LLM_KEY"]
SRC = ROOT / "pse_rtn.json"
OUT = ROOT / "pse_ai.json"

SYSTEM = """Tu es formateur PSE (premiers secours en équipe) expert des Références techniques nationales françaises.
À partir d'une fiche officielle, tu produis un support de révision CONCIS et FIDÈLE au texte (n'invente rien, aucune
information absente de la fiche). Réponds UNIQUEMENT avec un objet JSON valide, sans texte autour, au format :
{
 "essentiel": "texte du cours ne gardant que l'essentiel (150 à 400 mots). Format : lignes commençant par '# ' pour les titres de section, '- ' pour les puces, sinon paragraphe court. Sections typiques : Définition / Signes / Risques / Conduite à tenir / Points clés (selon la fiche). Si la fiche contient un TABLEAU important (valeurs, conduites à tenir, critères…), reproduis-le en lignes markdown '| col1 | col2 |' (première ligne = en-têtes).",
 "schema": {"titre": "titre court du schéma", "type": "etapes" ou "arbre", "etapes": [{"titre": "étape courte (max 6 mots)", "detail": "précision en 1 phrase"}]} ou null si la fiche ne se prête pas à un schéma (3 à 7 étapes, dans l'ordre de réalisation ou de décision),
 "questions": [ {"prompt": "question", "options": [{"text": "...", "correct": true/false}], "explanation": "explication courte basée sur la fiche"} ]
}
Règles QCM : 4 questions, 3 ou 4 options chacune, au moins une question avec 2 bonnes réponses, distracteurs plausibles,
vocabulaire du secourisme, pas de "toutes les réponses" ni "aucune"."""


def parse(text: str):
    m = re.search(r"\{.*\}", text, re.S)
    data = json.loads(m.group(0))
    assert data["essentiel"].strip()
    qs = []
    for q in data.get("questions", []):
        opts = [o for o in q.get("options", []) if str(o.get("text", "")).strip()]
        if len(opts) >= 2 and any(o.get("correct") for o in opts) and q.get("prompt"):
            qs.append({"prompt": q["prompt"].strip(), "explanation": (q.get("explanation") or "").strip(),
                       "options": [{"text": o["text"].strip(), "correct": bool(o.get("correct"))} for o in opts]})
    data["questions"] = qs
    s = data.get("schema")
    if not (isinstance(s, dict) and isinstance(s.get("etapes"), list) and len(s["etapes"]) >= 2):
        data["schema"] = None
    return data


async def gen(f, sem, results):
    async with sem:
        for attempt in range(3):
            try:
                chat = LlmChat(api_key=KEY, session_id=f"pse-{f['code']}-{attempt}", system_message=SYSTEM) \
                    .with_model("anthropic", "claude-sonnet-5-5")
                txt = await chat.send_message(UserMessage(
                    text=f"Fiche {f['code']} — {f['title']}\n"
                         + ("C'est une FICHE TECHNIQUE / MANŒUVRE : le schéma est OBLIGATOIRE (type 'etapes', 4 à 8 étapes "
                            "décrivant précisément la réalisation du geste, rôle de chaque secouriste si plusieurs).\n"
                            if f["type"] == "FT" else
                            "C'est une PROCÉDURE : fournis un schéma de la conduite à tenir (type 'arbre' si décisionnel).\n"
                            if f["type"] == "PR" else "")
                         + f"\n{f['content'][:24000]}"))
                results[f["code"]] = parse(txt)
                print("ok", f["code"], len(results[f["code"]]["questions"]), flush=True)
                return
            except Exception as e:  # retry on bad JSON / transient errors
                print("retry", f["code"], attempt, repr(e)[:120], flush=True)
        print("FAILED", f["code"], flush=True)


async def main():
    fiches = json.loads(SRC.read_text(encoding="utf-8"))["fiches"]
    results = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    todo = [f for f in fiches if f["code"] not in results and len(f["content"]) > 50]
    only = sys.argv[1:]
    if only:
        todo = [f for f in todo if f["code"] in only]
    sem = asyncio.Semaphore(8)
    tasks = [asyncio.create_task(gen(f, sem, results)) for f in todo]
    for i in range(0, len(tasks), 16):
        await asyncio.gather(*tasks[i:i + 16])
        OUT.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    OUT.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print("DONE", len(results), "/", len(fiches))


asyncio.run(main())
