"""Propose the chapter -> fiche page ranges of a DGSCGC guide (GDO/GTO) from its table of contents and page headers.
Usage: python make_spec.py <name> <pdf> <static dir> [ocr.json]   -> seeds/specs/<name>.json (read by build_gto.py)
"""
import asyncio
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv
from emergentintegrations.llm.chat import LlmChat, UserMessage

ROOT = Path(__file__).parent
load_dotenv(ROOT.parent / ".env")
NAME, PDF, SDIR = sys.argv[1:4]
OCR = json.loads(Path(sys.argv[4]).read_text(encoding="utf-8")) if len(sys.argv) > 4 else None

SYSTEM = """Tu structures un guide officiel de sapeurs-pompiers (DGSCGC) en cours de révision.
On te donne, pour chaque page du PDF (numéro de page PDF), ses premières lignes, ainsi que la table des matières.
Produis le découpage : chapitres du guide -> fiches (= cours). Règles :
- une fiche par grande section (niveau 1 « 1. », « 2. »…) d'un chapitre ; regroupe les sections de moins d'1 page, AUCUNE fiche ne doit dépasser
  8 pages : découpe les sections longues en sous-fiches selon leurs sous-parties « 1.1 », « 1.2 »… (titre = celui de la sous-partie),
- utilise les numéros de PAGE PDF (ceux fournis, pas ceux de la table des matières) ; first/last inclus, sans chevauchement,
  dans l'ordre, couvrant tout le contenu utile,
- ignore couverture, préface, sommaire, mode d'emploi du corpus, glossaire, bibliographie et pages vides ;
  les annexes utiles (fiches pratiques, tableaux) deviennent un dernier chapitre « Annexes »,
- titres en français tels que dans le guide (sans numérotation), codes courts en MAJUSCULES (3 à 4 lettres) uniques par niveau.
Réponds UNIQUEMENT avec un JSON valide :
[{"code": "CON", "title": "Connaissances générales", "fiches": [{"code": "ENV", "title": "L'environnement", "first": 12, "last": 15}]}]"""


def page(p):
    if OCR is not None:
        t = OCR.get(str(p), "")
        return "" if t == "VIDE" else t
    return subprocess.run(["pdftotext", "-layout", "-f", str(p), "-l", str(p), PDF, "-"], capture_output=True, text=True).stdout


async def main():
    n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", PDF], capture_output=True, text=True).stdout).group(1))
    texts = {p: page(p) for p in range(1, n + 1)}
    toc = "\n".join(re.sub(r"\s+", " ", l) for p in range(1, min(n, 14) + 1) for l in texts[p].split("\n")
                    if re.search(r"(\.{4,}|…{2,})\s*\d+\s*$", l))
    heads = "\n".join(f"[p{p}] " + " / ".join([re.sub(r"\s+", " ", l).strip() for l in texts[p].split("\n") if l.strip()][:5])[:260]
                      for p in range(1, n + 1))
    chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=f"spec-{NAME}", system_message=SYSTEM) \
        .with_model("anthropic", "claude-sonnet-4-5-20250929")
    txt = await chat.send_message(UserMessage(text=f"TABLE DES MATIÈRES :\n{toc[:15000]}\n\nPAGES :\n{heads}"))
    chapters = json.loads(re.search(r"\[.*\]", txt, re.S).group(0))
    spec = {"pdf": PDF, "dir": SDIR, "ocr": sys.argv[4] if len(sys.argv) > 4 else None,
            "chapters": [[c["code"], c["title"], [[f["code"], f["title"], int(f["first"]), int(f["last"])] for f in c["fiches"]]]
                         for c in chapters]}
    (ROOT / "specs").mkdir(exist_ok=True)
    (ROOT / "specs" / f"{NAME}.json").write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
    for c in spec["chapters"]:
        print(c[0], c[1], [(f[0], f[2], f[3]) for f in c[2]])


asyncio.run(main())
