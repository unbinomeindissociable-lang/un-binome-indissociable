"""Generate one step-by-step schema per manoeuvre (with pictograms, equipment, roles, vigilance points) for every
SUAP (PSE, PSC) and INCENDIE (GTO) course.  Existing course schemas are kept: only the manoeuvres they do not
cover are added.  Usage: python generate_schemas.py   (resumable, writes seeds/schemas_extra.json "<SOURCE>:<code>")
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
OUT = ROOT / "schemas_extra.json"
ICONS = ("account-group account-hard-hat account-voice account-alert phone radio-handheld bullhorn eye hand-back-right "
         "hand-heart heart-pulse lungs stethoscope bandage medical-bag needle thermometer timer-outline clock-outline alert "
         "alert-octagon shield-check check-circle close-octagon fire fire-extinguisher fire-hydrant water water-pump "
         "pipe-valve fan weather-windy door door-open door-closed stairs ladder elevator-passenger car car-emergency "
         "ambulance human-handsdown human-male-height human-greeting walk run rotate-3d-variant arrow-up-bold "
         "arrow-down-bold swap-vertical gas-cylinder air-filter smoke smoke-detector molecule-co lightbulb-on flashlight "
         "camera map-marker crosshairs-gps link-variant anchor hook hand-saw toolbox wrench hammer gauge thermometer-high "
         "snowflake bed baby-face-outline human-pregnant spray-bottle hand-wash lock-open-variant clipboard-check-outline "
         "account-tie heart-flash pill face-mask head-cog shower-head cursor-move").split()

SYSTEM = f"""Tu es formateur (secourisme PSC/PSE et sapeurs-pompiers incendie). À partir d'une fiche officielle (DGSCGC),
tu identifies CHAQUE manœuvre, geste ou technique opérationnelle qu'elle décrit concrètement (ex. : une technique de
désobstruction, un relevage, un établissement de tuyaux, une technique d'engagement, un nœud…) et tu fais pour chacune
un schéma étape par étape FIDÈLE au texte (n'invente rien). Les notions purement théoriques (définitions, signes,
réglementation) ne sont PAS des manœuvres.
Réponds UNIQUEMENT avec un tableau JSON valide (tableau vide [] si la fiche ne décrit aucune manœuvre), max 6 éléments :
[{{"titre": "nom de la manœuvre (max 8 mots)",
  "materiel": ["matériel nécessaire", ...] (liste vide si aucun),
  "roles": ["rôle : action principale", ...] (qui fait quoi si plusieurs intervenants, sinon liste vide),
  "etapes": [{{"titre": "étape courte (max 6 mots)", "detail": "précision en 1 phrase", "icone": "pictogramme"}}] (3 à 8 étapes dans l'ordre),
  "vigilance": ["point de vigilance / erreur à éviter", ...] (1 à 3)}}]
"icone" doit être choisi EXACTEMENT dans cette liste : {' '.join(ICONS)}"""


def parse(text):
    m = re.search(r"\[.*\]", text, re.S)
    out = []
    for s in json.loads(m.group(0)) if m else []:
        steps = [{"titre": e["titre"].strip(), "detail": (e.get("detail") or "").strip(),
                  "icone": e.get("icone") if e.get("icone") in ICONS else "check-circle"}
                 for e in s.get("etapes", []) if str(e.get("titre", "")).strip()]
        if s.get("titre") and len(steps) >= 2:
            out.append({"titre": s["titre"].strip(), "type": "etapes", "etapes": steps,
                        "materiel": [x for x in s.get("materiel", []) if x][:10],
                        "roles": [x for x in s.get("roles", []) if x][:6],
                        "vigilance": [x for x in s.get("vigilance", []) if x][:4]})
    return out


def jobs():
    out = []
    pse_ai = json.loads((ROOT / "pse_ai.json").read_text(encoding="utf-8"))
    for f in json.loads((ROOT / "pse_rtn.json").read_text(encoding="utf-8"))["fiches"]:
        out.append((f"RTN-PSE:{f['code']}", f["title"], f["content"], (pse_ai.get(f["code"]) or {}).get("schema")))
    psc_ai = json.loads((ROOT / "psc_ai.json").read_text(encoding="utf-8"))
    for f in json.loads((ROOT / "psc_rtn.json").read_text(encoding="utf-8"))["fiches"]:
        out.append((f"RTN-PSC:{f['code']}", f["title"], f.get("content") or "", (psc_ai.get(f["code"]) or {}).get("schema")))
    for name, src in [("gto_ete", "GTO-ETE"), ("gto_mv", "GTO-MV"), ("gto_sms", "GTO-SMS"), ("gto_ven", "GTO-VEN"), ("gto_sop", "GTO-SOP"),
                      ("gdo_str", "GDO-STR"), ("gdo_ssuap", "GDO-SSUAP"), ("gdo_sr", "GDO-SR"), ("gdo_fdf", "GDO-FDF")]:
        ai = json.loads((ROOT / f"{name}_ai.json").read_text(encoding="utf-8"))
        for ch in json.loads((ROOT / f"{name}.json").read_text(encoding="utf-8"))["chapters"]:
            for f in ch["fiches"]:
                out.append((f"{src}:{f['code']}", f["title"], f["content"], (ai.get(f["code"]) or {}).get("schema")))
    return out


async def gen(key, title, content, existing, sem, results):
    have = (f"Un schéma existe déjà pour « {existing['titre']} » (étapes : "
            + "; ".join(e["titre"] for e in existing.get("etapes", [])) + "). NE refais PAS cette manœuvre-là, "
            "ajoute seulement les AUTRES manœuvres de la fiche.") if existing else "Aucun schéma n'existe encore pour cette fiche."
    async with sem:
        for attempt in range(3):
            try:
                chat = LlmChat(api_key=KEY, session_id=f"sch-{key}-{attempt}", system_message=SYSTEM) \
                    .with_model("anthropic", "claude-sonnet-4-5-20250929")
                txt = await chat.send_message(UserMessage(text=f"Fiche « {title} »\n{have}\n\nTEXTE DE LA FICHE :\n{content[:22000]}"))
                results[key] = parse(txt)
                print("ok", key, len(results[key]), flush=True)
                return
            except Exception as e:
                print("retry", key, attempt, repr(e)[:150], flush=True)
        print("FAILED", key, flush=True)


async def main():
    results = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    todo = [j for j in jobs() if j[0] not in results and len(j[2].strip()) > 80]
    sem = asyncio.Semaphore(8)
    tasks = [asyncio.create_task(gen(*j, sem, results)) for j in todo]
    for i, t in enumerate(asyncio.as_completed(tasks)):
        await t
        if i % 5 == 0:
            OUT.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    OUT.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print("DONE", len(results), "/", len(jobs()))


asyncio.run(main())
