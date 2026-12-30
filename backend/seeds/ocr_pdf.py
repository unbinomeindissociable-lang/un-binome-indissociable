"""Transcribe an image-only PDF (scanned GTO) page by page with a vision model.

Usage: python ocr_pdf.py <pdf> <out.json> [first] [last]   (resumable; out = {"<page>": "text"})
"""
import asyncio
import base64
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from dotenv import load_dotenv
from emergentintegrations.llm.chat import ImageContent, LlmChat, UserMessage

load_dotenv(Path(__file__).parent.parent / ".env")
KEY = os.environ["EMERGENT_LLM_KEY"]
PDF, OUT = sys.argv[1], Path(sys.argv[2])
PROMPT = ("Transcris fidèlement en français TOUT le texte de cette page d'un guide de sapeurs-pompiers (titres, "
          "paragraphes, listes, légendes). Reproduis les tableaux en lignes '| a | b |'. Pour un schéma ou une photo, "
          "écris une ligne [Figure : description courte]. Aucun commentaire. Si la page est vide, réponds VIDE.")


async def page(n, sem, res, tmp):
    async with sem:
        img = f"{tmp}/p-{n:03d}.jpg"
        if not os.path.exists(img):
            subprocess.run(["pdftoppm", "-f", str(n), "-l", str(n), "-r", "110", "-jpeg", "-singlefile", PDF, img[:-4]], check=True)
        b64 = base64.b64encode(open(img, "rb").read()).decode()
        for attempt in range(3):
            try:
                chat = LlmChat(api_key=KEY, session_id=f"ocr-{OUT.stem}-{n}-{attempt}", system_message="Tu es un outil d'OCR précis.") \
                    .with_model(*os.environ.get("OCR_MODEL", "gemini/gemini-2.5-flash").split("/", 1))
                res[str(n)] = (await chat.send_message(UserMessage(text=PROMPT, file_contents=[ImageContent(b64)]))).strip()
                print("ok", n, len(res[str(n)]), flush=True)
                return
            except Exception as e:
                print("retry", n, repr(e)[:120], flush=True)


async def main():
    pages = int(next(ln.split()[-1] for ln in subprocess.run(["pdfinfo", PDF], capture_output=True, text=True).stdout.splitlines() if ln.startswith("Pages")))
    first = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    last = int(sys.argv[4]) if len(sys.argv) > 4 else pages
    res = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    tmp = tempfile.mkdtemp()
    sem = asyncio.Semaphore(8)
    todo = [n for n in range(first, last + 1) if str(n) not in res]
    tasks = [asyncio.create_task(page(n, sem, res, tmp)) for n in todo]
    for t in asyncio.as_completed(tasks):
        await t
        OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("DONE", len(res), "/", last - first + 1)


asyncio.run(main())
