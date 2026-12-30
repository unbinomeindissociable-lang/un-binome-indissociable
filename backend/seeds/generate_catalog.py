"""Write catalogue courses (lots): merge duplicate subjects, then generate each kept course in the 10-part model.
Usage: python generate_catalog.py merge INC          -> seeds/catalog_merge.json  (duplicate subjects of a category)
       python generate_catalog.py write INC          -> seeds/catalog_ai.json     ("<source>:<code>", resumable)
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
DOCS = json.loads((ROOT / "catalog_docs.json").read_text(encoding="utf-8"))
PLAN = json.loads((ROOT / "catalog_plan.json").read_text(encoding="utf-8"))
MERGE = ROOT / "catalog_merge.json"
OUT = ROOT / "catalog_ai.json"
MODEL = ("anthropic", "claude-sonnet-4-5-20250929")
ICONS = json.loads((ROOT / "schema_icons.json").read_text(encoding="utf-8"))


def courses_of(cat):
    for t in THEMES:
        if t[0] != cat or not t[5]:
            continue
        for ch in PLAN.get(f"{t[0]}-{t[1]}", {}).get("chapters", []):
            for sc in ch["subchapters"]:
                for co in sc["courses"]:
                    yield f"CAT-{t[0]}-{t[1]}:{ch['code']}-{sc['code']}-{co['code']}", t, ch, sc, co


def pages(d):
    o = PDF / f"{d}_ocr.json"
    if o.exists():
        return {int(k): v for k, v in json.loads(o.read_text(encoding="utf-8")).items() if v != "VIDE"}
    p = PDF / f"{d}.txt"
    return {i + 1: x for i, x in enumerate(p.read_text(encoding="utf-8", errors="ignore").split("\f"))} if p.exists() else {}


def source_text(co):
    parts = []
    for d in co.get("docs", []):
        pt = pages(d)
        if not pt:
            continue
        rng = (co.get("pages") or {}).get(d)
        keep = [p for p in pt if rng and rng[0] - 1 <= p <= rng[-1] + 2] or list(pt)
        txt = "\n".join(f"[p. {p}] {re.sub(r'[ ]{2,}', ' ', pt[p])}" for p in sorted(keep))
        parts.append(f"===== {d} — {DOCS[d]['type']} — {DOCS[d]['title']} =====\n{txt[:26000]}")
    return "\n\n".join(parts)[:48000]


MERGE_SYS = """Tu repères les cours qui traitent EXACTEMENT du même sujet d'apprentissage dans une catégorie d'une application de
révision sapeurs-pompiers (nouveaux cours planifiés + cours existants de TOUTES les catégories). Si un nouveau cours traite
exactement d'un sujet déjà couvert par un cours existant (même d'une autre catégorie, ex. PSC), garde le cours existant
("keep") : le nouveau deviendra un renvoi vers lui. Ne regroupe PAS des cours de niveaux ou d'emplois
différents dont les compétences diffèrent. Réponds UNIQUEMENT en JSON valide :
{"merges": [{"keep": "<clé du cours gardé (un cours existant si l'un d'eux existe déjà)>", "absorb": ["<clés absorbées>"], "reason": "..."}],
 "kept_apart": [{"courses": ["<clé>", "<clé>"], "reason": "même thème mais niveaux / compétences différents"}]}"""

WRITE_SYS = f"""Tu es concepteur pédagogique pour « Un binôme indissociable » (révision sapeurs-pompiers, DGSCGC).
À partir UNIQUEMENT des extraits officiels fournis, rédige UN cours en français, reformulé avec tes mots (jamais de longs
copier-coller), fidèle aux documents : n'invente AUCUN chiffre, procédure ni référence ; si les extraits ne couvrent pas une
partie, écris-le simplement (« non précisé par les documents »). Croise les documents : signale toute contradiction.
Réponds UNIQUEMENT en JSON valide :
{{"objectifs": ["3 à 5 objectifs d'apprentissage"],
 "connaissances": "markdown : apports de connaissances détaillés (sous-titres ## , listes - , **gras**, tableaux | a | b |)",
 "procedure": "markdown : procédures et conduites à tenir étape par étape (listes numérotées 1. 2.) ou \\"\\" si sans objet",
 "fiche_technique": "markdown : gestes, matériels, données techniques ou \\"\\" si sans objet",
 "vigilance": ["erreurs fréquentes et points de vigilance / sécurité"],
 "a_retenir": ["4 à 6 points à retenir"],
 "schemas": [{{"titre": "nom de la manœuvre ou procédure", "materiel": [], "roles": [], "etapes": [{{"titre": "max 6 mots", "detail": "1 phrase", "icone": "pictogramme"}}], "vigilance": []}}],
 "questions": [{{"prompt": "...", "options": [{{"text": "...", "correct": true}}, {{"text": "...", "correct": false}}], "explanation": "correction expliquée, d'après le document"}}],
 "contradictions": ["document A vs document B : ... (liste vide si aucune)"]}}
Cite au début de "connaissances" la source principale et sa date (édition, année) telles qu'indiquées dans les extraits ;
si la date n'y figure pas, écris « date non précisée par le document ».
Les chiffres sensibles (seuils, distances, températures, durées, pressions, âges, effectifs) sont repris tels qu'écrits dans les extraits.
Contraintes : "schemas" = 0 à 3 (seulement pour de vraies procédures / manœuvres), icône choisie dans : {' '.join(ICONS)} ;
"questions" = AU MOINS 20 questions distinctes, sans doublon, 3 ou 4 options, 1 ou 2 bonnes réponses, uniquement sur le contenu du cours ;
les mauvaises réponses sont plausibles et de MÊME longueur que la bonne (la bonne réponse ne doit jamais se repérer à sa longueur)."""


async def llm(sys_msg, msg, sid):
    chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=sid, system_message=sys_msg).with_model(*MODEL)
    return json.loads(re.search(r"\{.*\}", await chat.send_message(UserMessage(text=msg)), re.S).group(0))


async def merge(cat):
    items = list(courses_of(cat))
    ex = [line for line in Path("/tmp/inv/existing.txt").read_text(encoding="utf-8").split("\n") if line.strip()]
    msg = ("NOUVEAUX COURS (clé | thème | titre | niveau | documents) :\n"
           + "\n".join(f"{k} | {t[3]} | {co['title']} | {co.get('level', '')} | {','.join(co.get('docs', []))}" for k, t, ch, sc, co in items)
           + "\n\nCOURS EXISTANTS (clé | catégorie | thème | titre) :\n" + "\n".join(sorted(set(ex))))
    res = await llm(MERGE_SYS, msg, f"merge-{cat}")
    allm = json.loads(MERGE.read_text(encoding="utf-8")) if MERGE.exists() else {}
    allm[cat] = res
    MERGE.write_text(json.dumps(allm, ensure_ascii=False, indent=1), encoding="utf-8")
    print("merges", len(res["merges"]), "absorbed", sum(len(m["absorb"]) for m in res["merges"]), "kept apart", len(res.get("kept_apart", [])))


async def write(cat):
    done = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    merges = json.loads(MERGE.read_text(encoding="utf-8")).get(cat, {"merges": []}) if MERGE.exists() else {"merges": []}
    absorbed = {a for m in merges["merges"] for a in m["absorb"]}
    items = {k: (t, co) for k, t, ch, sc, co in courses_of(cat)}
    extra_docs = {m["keep"]: [d for a in m["absorb"] if a in items for d in items[a][1].get("docs", [])] for m in merges["merges"]}
    todo = [(k, t, co) for k, (t, co) in items.items() if k not in absorbed and k not in done and co.get("docs")]
    sem = asyncio.Semaphore(8)

    async def one(k, t, co):
        co = {**co, "docs": list(dict.fromkeys(co.get("docs", []) + extra_docs.get(k, [])))}
        src = source_text(co)
        if len(src) < 400:
            print("skip (no readable source)", k, flush=True)
            return
        async with sem:
            for attempt in range(3):
                try:
                    r = await llm(WRITE_SYS, f"COURS : {co['title']} (thème « {t[3]} », niveau {co.get('level') or '—'})\n\nEXTRAITS OFFICIELS :\n{src}", f"w-{k}-{attempt}")
                    if len(r.get("questions", [])) < 20:
                        raise ValueError(f"only {len(r.get('questions', []))} questions")
                    done[k] = {**r, "docs": co["docs"]}
                    OUT.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
                    print("ok", k, len(r["questions"]), flush=True)
                    return
                except Exception as e:
                    print("retry", k, attempt, repr(e)[:120], flush=True)
    await asyncio.gather(*[one(*x) for x in todo])
    print("DONE", sum(1 for k in items if k in done), "/", len(items) - len(absorbed))


UNIT = r"(?:°\s?C|km/h|km|mm|cm|m²|m³|m|bars?|%|minutes?|min|secondes?|s|heures?|h|ans|kg|litres?|L|kV|V|ppm|personnes|JSP)"
NUM = re.compile(rf"(\d+(?:[.,]\d+)?)\s?{UNIT}\b")


def digits(t):
    """Normalise numbers for comparison: '20 000' -> '20000', '1,5' -> '1.5'."""
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r"(?<=\d)[ \u202f\u00a0.](?=\d{3}\b)", "", t)
    return re.sub(r"(?<=\d),(?=\d)", ".", t)


def verify(cat):
    """Sensitive figures (number + unit) of each written course must be found in its source extracts; the others are listed."""
    done = json.loads(OUT.read_text(encoding="utf-8"))
    plan = {k: co for k, t, ch, sc, co in courses_of(cat)}
    for k, r in done.items():
        if not k.startswith(f"CAT-{cat}-"):
            continue
        src = digits(source_text({**plan.get(k, {}), "docs": r["docs"]}))
        text = " ".join([r.get("connaissances", ""), r.get("procedure", ""), r.get("fiche_technique", ""), *r.get("vigilance", []), *r.get("a_retenir", [])])
        text = digits(text)
        miss = sorted({m.group(0) for m in NUM.finditer(text) if m.group(1) not in src})
        r["chiffres_non_verifies"] = miss
        # scanned documents: a figure counts as checked only if a second, independent reading of the pages finds it too
        scanned = [d for d in r["docs"] if DOCS[d]["status"] == "scan"]
        second = digits(" ".join(" ".join(json.loads((PDF / f"{d}_ocr2.json").read_text(encoding="utf-8")).values())
                                 for d in scanned if (PDF / f"{d}_ocr2.json").exists()))
        r["chiffres_scan"] = sorted({m.group(0) for m in NUM.finditer(text) if m.group(1) not in second}) if scanned else []
    OUT.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
    ks = [k for k in done if k.startswith(f"CAT-{cat}-")]
    print("verified", len(ks), "with unverified figures", sum(1 for k in ks if done[k]["chiffres_non_verifies"]))


if sys.argv[1] == "verify":
    verify(sys.argv[2])
else:
    asyncio.run(merge(sys.argv[2]) if sys.argv[1] == "merge" else write(sys.argv[2]))
    os._exit(0)  # LLM client threads keep the process alive otherwise
