"""Build seeds/<name>.json (chapters -> fiches with page ranges and source text) for a GTO guide and render its
pages to static/<dir>/p-NNN.jpg.  Text comes from pdftotext, or from an OCR json ({"page": "text"}) for scanned PDFs.

Usage: python build_gto.py <name>   (specs below)
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
# name: (pdf, static dir, ocr json or None, [(chapter code, chapter title, [(fiche code, title, first, last)])])
SPECS = {
    "gto_ven": ("/tmp/gto/vent.pdf", "gto-ven", None, [
        ("GEN", "Généralités sur la ventilation", [("GEN", "Lexique et généralités sur la ventilation opérationnelle", 11, 20)]),
        ("PRO", "Ventiler pour protéger", [("GEN", "Ventiler pour protéger : principes", 21, 22),
                                           ("PRO1", "Recloisonnement du feu", 23, 28),
                                           ("PRO2", "Mise en dépression d'un local en feu", 29, 32),
                                           ("PRO3", "Mise en surpression d'un volume", 33, 34)]),
        ("DEF", "Ventiler pour désenfumer", [("GEN", "Ventiler pour désenfumer : principes", 35, 36),
                                             ("DEF1", "Désenfumage d'un volume non touché par le feu", 37, 40),
                                             ("DEF2", "Désenfumage d'un volume compartimenté", 41, 44)]),
        ("ATT", "Ventiler pour attaquer le feu", [("GEN", "Ventiler pour attaquer : principes", 45, 46),
                                                  ("ATT1", "Ventilation d'attaque", 47, 52),
                                                  ("ATT2", "Antiventilation", 53, 60)]),
        ("PAR", "Situations particulières", [("GEN", "Situations particulières : principes", 61, 62),
                                             ("PAR1", "Ventilation des gros volumes", 63, 64),
                                             ("PAR2", "Incendie de parking souterrain", 65, 68),
                                             ("PAR3", "Les locaux borgnes", 69, 72),
                                             ("PAR4", "Optimisation du dispositif de ventilation", 73, 82),
                                             ("PAR5", "Usage de stoppeur de fumée", 83, 86),
                                             ("PAR6", "Utilisation des stoppeurs de vent", 87, 88),
                                             ("PAR7", "Ventilateurs thermiques et risques liés au monoxyde de carbone", 89, 92),
                                             ("PAR8", "Ventilation par entraînement d'air aux lances", 93, 96),
                                             ("PAR9", "Évaluation du risque lié à la localisation du sortant", 97, 100)]),
    ]),
    "gto_mv": ("/tmp/gto/mv2.pdf", "gto-mv", "/tmp/gto/mv2_ocr.json", [
        ("CON", "Connaissances générales", [("MAT", "Les matériels de protection respiratoire", 11, 22),
                                            ("ROL", "Les rôles et missions des intervenants", 23, 25),
                                            ("LGD", "Les engagements de longue durée", 26, 26),
                                            ("RET", "Le retour d'opération", 27, 30)]),
        ("ENG", "Les techniques d'engagement", [("EQU", "Les phases d'équipement et de contrôle", 31, 33),
                                                ("ENG", "L'engagement", 34, 34),
                                                ("TEC", "Les différentes techniques d'engagement", 35, 42),
                                                ("RET", "Le retour d'engagement", 43, 43),
                                                ("REE", "Le réengagement et les groupes d'exploration de longue durée", 44, 46)]),
        ("REC", "Les techniques de recherche", [("TPS", "Les temps de recherche", 47, 48),
                                                ("CON", "La conduite des recherches", 49, 50),
                                                ("VIC", "La découverte de victime", 51, 53)]),
        ("ANX", "Annexes", [("CTR", "Les contraintes liées à l'utilisation d'un ARI", 55, 60),
                            ("AUT", "Calcul théorique de l'autonomie", 61, 62),
                            ("PAR", "Parcours d'accoutumance et d'entraînement", 63, 64)]),
    ]),
    "gto_sms": ("/tmp/gto/sms2.pdf", "gto-sms", "/tmp/gto/sms2_ocr.json", [
        ("CON", "Connaissances générales", [("PRI", "Les grands principes des sauvetages et mises en sécurité", 13, 15),
                                            ("MAT", "Les matériels de sauvetage", 16, 35),
                                            ("RET", "Le retour d'opération", 36, 38)]),
        ("DEG", "Dégagements d'urgence et mises en sécurité", [("DEG", "Les dégagements d'urgence", 39, 41),
                                                               ("MES", "Les mises en sécurité", 42, 43),
                                                               ("BAR", "Les interventions à caractère bariatrique", 44, 44)]),
        ("ECH", "L'emploi des échelles à mains", [("CRO", "L'utilisation de l'échelle à crochets", 45, 49),
                                                  ("COU", "L'utilisation de l'échelle à coulisse deux plans", 50, 56)]),
        ("LSP", "Le lot de sauvetage et de protection contre les chutes", [("PRI", "Les principes de mise en œuvre du LSPCC", 57, 59),
                                                                           ("TEC", "Les techniques de mise en œuvre du LSPCC", 60, 66),
                                                                           ("NOE", "L'école des nœuds", 75, 76)]),
        ("MEA", "L'emploi des moyens aériens", [("PAN", "Le moyen élévateur aérien doté d'un panier de secours", 67, 69),
                                                ("SPA", "Le moyen élévateur aérien sans panier de secours", 70, 70),
                                                ("PAR", "Les utilisations particulières des moyens élévateurs aériens", 71, 73)]),
    ]),
    "gto_sop": ("/tmp/gto/sauv.pdf", "gto-sop", "/tmp/gto/sauv_ocr.json", [
        ("CON", "Connaissances générales", [("PRI", "Les grands principes de la sécurité en opération", 11, 12),
                                            ("ENV", "L'environnement", 13, 16),
                                            ("SIG", "Le signal d'évacuation d'urgence", 17, 18)]),
        ("AUT", "Les techniques d'auto-sauvetage", [("ANA", "Analyser la situation et attendre les secours (AAALEERTER)", 19, 21),
                                                    ("FIL", "Le passage dans des fils ou des câbles", 22, 22),
                                                    ("ETR", "Le franchissement d'un passage étroit", 23, 23),
                                                    ("ARI", "Le retrait de l'appareil respiratoire isolant", 24, 24),
                                                    ("AIR", "La gestion de l'air", 25, 27),
                                                    ("EVA", "L'évacuation d'urgence de dernier recours", 28, 30)]),
        ("SAU", "Les techniques de sauvetage du sauveteur", [("EQU", "Le sauvetage par un équipier", 31, 35),
                                                             ("BIN", "Le sauvetage par un binôme", 36, 37),
                                                             ("DER", "Les techniques de sauvetage de dernier recours", 38, 41),
                                                             ("DES", "Le déshabillage d'un sauveteur inconscient en tenue de feu", 45, 46)]),
    ]),
}


def page_text(pdf, ocr, p):
    if ocr is not None:
        t = ocr.get(str(p), "")
        return "" if t == "VIDE" else t
    return subprocess.run(["pdftotext", "-f", str(p), "-l", str(p), pdf, "-"], capture_output=True, text=True).stdout


def main(name):
    if name in SPECS:
        pdf, sdir, ocr_path, chapters = SPECS[name]
    else:  # proposed by make_spec.py
        spec = json.loads((ROOT / "specs" / f"{name}.json").read_text(encoding="utf-8"))
        pdf, sdir, ocr_path, chapters = spec["pdf"], spec["dir"], spec["ocr"], spec["chapters"]
    ocr = json.loads(Path(ocr_path).read_text(encoding="utf-8")) if ocr_path else None
    prefix = name.split("_", 1)[1].upper()
    out = {"chapters": []}
    pages = set()
    for cc, ct, fiches in chapters:
        ch = {"code": cc, "title": ct, "fiches": []}
        for fc, ft, a, b in fiches:
            rng = list(range(a, b + 1))
            pages.update(rng)
            ch["fiches"].append({"code": f"{prefix}-{cc}-{fc}", "title": ft, "pages": rng,
                                 "content": "\n".join(page_text(pdf, ocr, p) for p in rng)})
        out["chapters"].append(ch)
    (ROOT / f"{name}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    dst = ROOT.parent / "static" / sdir
    dst.mkdir(parents=True, exist_ok=True)
    for p in sorted(pages):
        if not (dst / f"p-{p:03d}.jpg").exists():
            subprocess.run(["pdftoppm", "-f", str(p), "-l", str(p), "-r", "100", "-jpeg", "-jpegopt", "quality=70",
                            "-singlefile", pdf, str(dst / f"p-{p:03d}")], check=True)
    print(name, sum(len(c["fiches"]) for c in out["chapters"]), "fiches,", len(pages), "pages")


if __name__ == "__main__":
    main(sys.argv[1])
