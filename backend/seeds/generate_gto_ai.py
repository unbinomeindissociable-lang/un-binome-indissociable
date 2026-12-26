"""Generate course content (essentiel), a step schema and >= 20 QCM for each fiche of a GTO guide (INCENDIE).

Usage: python generate_gto_ai.py gto_ete   (resumable, reads seeds/<name>.json, writes seeds/<name>_ai.json)
The output style mirrors the SUAP (PSE/PSC) courses: '# ' section titles, '- ' bullets, short paragraphs,
markdown tables '| a | b |' for key values, a 3-7 step schema, QCM with 3-4 options and short explanations.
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
NAME = sys.argv[1] if len(sys.argv) > 1 else "gto_ete"
SRC = ROOT / f"{NAME}.json"
OUT = ROOT / f"{NAME}_ai.json"
TARGET = 22

SYSTEM_COURSE = """Tu es formateur sapeur-pompier (incendie) expert des guides de techniques opérationnelles (GTO) de la DGSCGC.
À partir d'une fiche officielle, tu produis un support de révision CONCIS et FIDÈLE au texte (n'invente rien, aucune
information absente de la fiche), exactement dans le style des cours SUAP de l'application :
- le cours s'ouvre par une ligne '# Définition' (ou '# Objectif') suivie d'1 à 2 phrases,
- CHAQUE section commence par une ligne '# Titre' (dièse + espace), au moins 4 sections au total,
- puis des sections '# Titre' courtes avec des puces '- ' (une idée par puce, phrases brèves, vocabulaire opérationnel),
- les valeurs chiffrées, critères ou comparaisons importants sont mis en TABLEAU markdown '| col1 | col2 |' (1re ligne = en-têtes),
- le cours se conclut toujours par '# Points clés' (3 à 5 puces à retenir),
- 200 à 450 mots, ton neutre et pédagogique, tutoiement interdit.
Réponds UNIQUEMENT avec un objet JSON valide, sans texte autour :
{"essentiel": "...", "schema": {"titre": "titre court", "type": "etapes", "etapes": [{"titre": "étape courte (max 6 mots)", "detail": "précision en 1 phrase"}]} ou null si la fiche ne décrit aucune manœuvre/procédure (3 à 7 étapes dans l'ordre de réalisation ou de décision)}"""

SYSTEM_QCM = """Tu es formateur sapeur-pompier et tu rédiges des QCM de révision FIDÈLES au guide de techniques opérationnelles
fourni (DGSCGC). N'invente aucune information absente de la fiche. Style identique aux QCM SUAP de l'application.
Réponds UNIQUEMENT avec un tableau JSON valide, sans texte autour :
[{"prompt": "question", "options": [{"text": "...", "correct": true/false}], "explanation": "explication courte (1-2 phrases) basée sur la fiche"}]
Règles : questions variées (définitions, rôles, matériels, ordre des actions, valeurs chiffrées, dangers, erreurs à éviter,
courtes mises en situation), 3 ou 4 options courtes, environ un quart des questions avec 2 bonnes réponses, distracteurs
plausibles, pas de "toutes les réponses" ni "aucune", pas de doublon."""


def obj(text: str, kind: str):
    m = re.search(r"\{.*\}" if kind == "obj" else r"\[.*\]", text, re.S)
    return json.loads(m.group(0))


def clean_qs(raw):
    out = []
    for q in raw:
        opts = [o for o in q.get("options", []) if str(o.get("text", "")).strip()]
        if len(opts) >= 2 and any(o.get("correct") for o in opts) and q.get("prompt"):
            out.append({"prompt": q["prompt"].strip(), "explanation": (q.get("explanation") or "").strip(),
                        "options": [{"text": o["text"].strip(), "correct": bool(o.get("correct"))} for o in opts]})
    return out


async def ask(session, system, text):
    chat = LlmChat(api_key=KEY, session_id=session, system_message=system).with_model("anthropic", "claude-sonnet-4-5-20250929")
    return await chat.send_message(UserMessage(text=text))


async def gen(f, sem, results):
    src = f"Fiche « {f['title']} » (GTO {SRC.stem})\n\nTEXTE DE LA FICHE :\n{f['content'][:24000]}"
    async with sem:
        for attempt in range(3):
            try:
                course = obj(await ask(f"gto-c-{f['code']}-{attempt}", SYSTEM_COURSE, src), "obj")
                assert course["essentiel"].strip()
                qs = []
                for part in range(2):
                    have = "\n- ".join(q["prompt"] for q in qs)
                    qs += clean_qs(obj(await ask(f"gto-q-{f['code']}-{attempt}-{part}", SYSTEM_QCM,
                                                 f"Rédige {TARGET // 2} questions.\nQuestions déjà rédigées (à ne pas répéter) :\n- {have}\n\n{src}"), "arr"))
                if len(qs) < 20:
                    raise ValueError(f"only {len(qs)} questions")
                results[f["code"]] = {**course, "questions": qs}
                print("ok", f["code"], len(qs), flush=True)
                return
            except Exception as e:
                print("retry", f["code"], attempt, repr(e)[:150], flush=True)
        print("FAILED", f["code"], flush=True)


async def fix_format(results, fiches):
    """Regenerate only the course text of fiches whose essentiel misses the '# ' section layout."""
    async def one(f):
        for attempt in range(3):
            course = obj(await ask(f"gto-fix-{f['code']}-{attempt}", SYSTEM_COURSE,
                                   f"Fiche « {f['title']} »\n\nTEXTE DE LA FICHE :\n{f['content'][:24000]}"), "obj")
            if sum(ln.startswith("# ") for ln in course["essentiel"].splitlines()) >= 3:
                results[f["code"]].update(course)
                print("fixed", f["code"], flush=True)
                return
        print("FAILED fix", f["code"], flush=True)
    bad = [f for f in fiches if f["code"] in results
           and sum(ln.startswith("# ") for ln in results[f["code"]]["essentiel"].splitlines()) < 3]
    await asyncio.gather(*[one(f) for f in bad])
    OUT.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")


async def main():
    results = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    fiches = [f for c in json.loads(SRC.read_text(encoding="utf-8"))["chapters"] for f in c["fiches"]]
    if "--fix-format" in sys.argv:
        await fix_format(results, fiches)
        return
    todo = [f for f in fiches if f["code"] not in results]
    sem = asyncio.Semaphore(5)
    tasks = [asyncio.create_task(gen(f, sem, results)) for f in todo]
    for t in asyncio.as_completed(tasks):
        await t
        OUT.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print("DONE", len(results), "/", len(fiches))


asyncio.run(main())
