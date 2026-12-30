"""Step 2 — split each catalogue theme (catalog_def.THEMES) into chapters -> sub-chapters -> courses.
One course = one learning subject associating every theme document that covers it (no course per document).
Usage: python plan_catalog.py [THEME_KEY ...]   -> seeds/catalog_plan.json  (key "<CAT>-<THEME>", resumable)
"""
import asyncio
import json
import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv
from emergentintegrations.llm.chat import LlmChat, UserMessage

from catalog_def import THEMES

ROOT = Path(__file__).parent
load_dotenv(ROOT.parent / ".env")
PDF = Path("/tmp/inv/pdf")
OUT = ROOT / "catalog_plan.json"
DOCS = json.loads((ROOT / "catalog_docs.json").read_text(encoding="utf-8"))

SYSTEM = """Tu es concepteur pédagogique pour l'application « Un binôme indissociable » (révision sapeurs-pompiers).
On te donne UN thème et ses documents officiels DGSCGC (type, titre, sommaire ou début du texte).
Découpe le thème en chapitres -> sous-chapitres -> cours, dans l'ordre de progression. Règles :
- un cours = UN sujet d'apprentissage ; il associe TOUS les documents du thème qui en parlent (le référentiel fixe les
  compétences, le GDO la doctrine, le GTO les techniques, le GNR le cadre, le PIO / mémento / vadémécum les compléments ;
  le scénario pédagogique sert seulement à l'ordre et aux niveaux) ; jamais un cours par document ni de doublon ;
- 2 à 5 chapitres, 1 à 3 sous-chapitres par chapitre, 2 à 6 cours par sous-chapitre (moins si les documents sont courts) ;
- "docs" ne contient que des id fournis ; "level" = niveau si pertinent (ex. "FDF 2", "CAN 1", "JSP 3"), sinon "" ;
- "pages" : pour chaque doc du cours, la plage de pages PDF utile si tu la connais d'après le sommaire, sinon omets-la ;
- n'invente rien : si un sujet est annoncé mais qu'aucun document lisible ne le couvre, "status": "a_completer" ;
- signale dans "note" toute contradiction ou redite entre documents (sinon "") ;
- codes courts en MAJUSCULES, uniques dans le thème.
Réponds UNIQUEMENT en JSON valide :
{"chapters": [{"code": "BASE", "title": "...", "subchapters": [{"code": "GEN", "title": "...", "courses": [
  {"code": "ENV", "title": "...", "level": "", "docs": ["d013"], "pages": {"d013": [5, 9]}, "status": "ok", "note": ""}]}]}]}"""


def doc_text(d: str) -> str:
    info = DOCS[d]
    ocr = PDF / f"{d}_ocr.json"
    if ocr.exists():
        o = json.loads(ocr.read_text(encoding="utf-8"))
        t = "\n".join(f"[page {k}] {v}" for k, v in sorted(o.items(), key=lambda x: int(x[0])))
    elif (PDF / f"{d}.txt").exists() and info["status"] == "ok":
        pages = (PDF / f"{d}.txt").read_text(encoding="utf-8", errors="ignore").split("\f")
        t = "\n".join(f"[page {i + 1}] {re.sub(r'[ ]{2,}', ' ', p)}" for i, p in enumerate(pages[:10]))
    else:
        t = "(document illisible ou inaccessible)"
    return f"### {d} — {info['type']} — {info['title']} ({info['pages']} pages, état : {info['status']})\n{t[:9000]}"


async def plan(theme):
    cat, code, _short, title, desc, docs, _links = theme
    chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=f"plan2-{cat}-{code}", system_message=SYSTEM) \
        .with_model("anthropic", "claude-sonnet-4-5-20250929")
    msg = f"THÈME : {title} (catégorie {cat}). {desc}\n\nDOCUMENTS :\n" + "\n\n".join(doc_text(d) for d in docs)
    txt = await chat.send_message(UserMessage(text=msg))
    return json.loads(re.search(r"\{.*\}", txt, re.S).group(0))


async def main():
    done = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    only = set(sys.argv[1:])
    todo = [t for t in THEMES if t[5] and f"{t[0]}-{t[1]}" not in done and (not only or f"{t[0]}-{t[1]}" in only)]
    sem = asyncio.Semaphore(8)

    async def one(t):
        async with sem:
            for attempt in range(3):
                try:
                    done[f"{t[0]}-{t[1]}"] = await plan(t)
                    print("ok", t[0], t[1], flush=True)
                    OUT.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
                    return
                except Exception as e:
                    print("retry", t[1], attempt, repr(e)[:120], flush=True)
    await asyncio.gather(*[one(t) for t in todo])
    OUT.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
    print("DONE", len(done))


asyncio.run(main())
