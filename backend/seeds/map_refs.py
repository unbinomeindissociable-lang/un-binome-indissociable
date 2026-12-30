"""Attach complementary official references to EXISTING courses (nothing deleted, content untouched):
- logigrammes PSC (d096) / PSE (d097): each logigramme page -> the PSC/PSE courses whose procedure it summarises
  (reference + page image shown with the course),
- PIO incendie (d118-d129) -> the "incendies de structures" (GDO-STR) courses whose subject matches (reference only).
Usage: python map_refs.py  -> seeds/refs_extra.json {"<source>:<code>": {"references": [...], "extra_pages": [...]}}
"""
import asyncio
import json
import os
import re
import subprocess
from pathlib import Path

from dotenv import load_dotenv
from emergentintegrations.llm.chat import LlmChat, UserMessage

ROOT = Path(__file__).parent
load_dotenv(ROOT.parent / ".env")
PDF = Path("/tmp/inv/pdf")
DOCS = json.loads((ROOT / "catalog_docs.json").read_text(encoding="utf-8"))
OUT = ROOT / "refs_extra.json"
PIOS = ["d118", "d119", "d120", "d122", "d123", "d124", "d125", "d126", "d127", "d129"]

SYSTEM = """Tu relies des documents officiels complémentaires DGSCGC à des cours existants d'une application de révision.
Ne relie un document (ou une page) à un cours QUE si le sujet correspond réellement. Réponds UNIQUEMENT en JSON valide :
{"links": [{"item": "<page ou document>", "courses": ["<code cours>", ...]}]}"""


def pages_text(d):
    o = PDF / f"{d}_ocr.json"
    if o.exists():
        return {int(k): v for k, v in json.loads(o.read_text(encoding="utf-8")).items()}
    return {i + 1: p for i, p in enumerate((PDF / f"{d}.txt").read_text(encoding="utf-8", errors="ignore").split("\f"))}


async def ask(msg):
    chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=f"refs-{hash(msg) % 10**8}", system_message=SYSTEM) \
        .with_model("anthropic", "claude-sonnet-4-5-20250929")
    return json.loads(re.search(r"\{.*\}", await chat.send_message(UserMessage(text=msg)), re.S).group(0))["links"]


def ref(d, pages=None):
    i = DOCS[d]
    return {"doc": d, "title": i["title"], "type": i["type"], "url": i["url"], "status": i["status"], "pages": pages}


async def main():
    out = {}
    psc = json.loads((ROOT / "psc_rtn.json").read_text(encoding="utf-8"))["fiches"]
    pse = json.loads((ROOT / "pse_rtn.json").read_text(encoding="utf-8"))["fiches"]
    str_ = [f for ch in json.loads((ROOT / "gdo_str.json").read_text(encoding="utf-8"))["chapters"] for f in ch["fiches"]]
    jobs = []
    for d, src, fiches, sdir in [("d096", "RTN-PSC", psc, "logi-psc"), ("d097", "RTN-PSE", pse, "logi-pse")]:
        pt = pages_text(d)
        msg = ("COURS (code | titre) :\n" + "\n".join(f"{f['code']} | {f['title']}" for f in fiches)
               + "\n\nPAGES DU DOCUMENT « " + DOCS[d]["title"] + " » (item = numéro de page) :\n"
               + "\n".join("[page %d] %s" % (p, re.sub(r'\s+', ' ', t)[:500]) for p, t in pt.items()))
        jobs.append(("logi", d, src, sdir, msg))
    msg = ("COURS (code | titre) :\n" + "\n".join(f"{f['code']} | {f['title']}" for f in str_) + "\n\nDOCUMENTS PIO (item = id) :\n"
           + "\n".join(f"{d} | {DOCS[d]['title']} | " + re.sub(r"\s+", " ", " ".join(pages_text(d).values()))[:1200] for d in PIOS))
    jobs.append(("pio", None, "GDO-STR", None, msg))
    res = await asyncio.gather(*[ask(j[4]) for j in jobs])
    for (kind, d, src, sdir, _), links in zip(jobs, res):
        for ln in links:
            for code in ln["courses"]:
                e = out.setdefault(f"{src}:{code}", {"references": [], "extra_pages": []})
                if kind == "logi":
                    p = int(re.sub(r"\D", "", str(ln["item"])) or 0)
                    if not p:
                        continue
                    if not any(r["doc"] == d for r in e["references"]):
                        e["references"].append(ref(d, []))
                    next(r for r in e["references"] if r["doc"] == d)["pages"].append(p)
                    e["extra_pages"].append({"dir": sdir, "page": p, "title": DOCS[d]["title"]})
                else:
                    did = str(ln["item"]).split()[0]
                    if did in DOCS and not any(r["doc"] == did for r in e["references"]):
                        e["references"].append(ref(did))
    for d, sdir in [("d096", "logi-psc"), ("d097", "logi-pse")]:
        target = ROOT.parent / "static" / sdir
        target.mkdir(parents=True, exist_ok=True)
        need = sorted({x["page"] for e in out.values() for x in e["extra_pages"] if x["dir"] == sdir})
        for p in need:
            subprocess.run(["pdftoppm", "-f", str(p), "-l", str(p), "-r", "100", "-jpeg", "-jpegopt", "quality=70",
                            "-singlefile", str(PDF / f"{d}.pdf"), str(target / f"p-{p:03d}")], check=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(out), "courses;", sum(len(e["extra_pages"]) for e in out.values()), "logigramme pages;",
          sum(1 for k in out if k.startswith("GDO-STR")), "STR courses with PIO")


asyncio.run(main())
