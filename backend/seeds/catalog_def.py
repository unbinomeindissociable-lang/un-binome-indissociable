"""Full training catalogue (inventory DGSCGC, 30/12/2026): categories -> themes with their associated documents.
Each theme is then split into chapters -> sub-chapters -> courses by plan_catalog.py (one course = one subject,
several documents). Doc ids refer to /tmp/inv/manifest.json (dNNN) and are stored with title/url in catalog_docs.json.
"""

# category code, name, description (display order = list order; SUAP / INC / SR / FDF already exist)
CATEGORIES = [
    ("SUAP", None, None),
    ("INC", None, None),
    ("JSP", "JSP", "Jeunes sapeurs-pompiers : cycles de formation JSP 1 à JSP 4 et animateurs."),
    ("SPE", "SPÉCIALITÉS", "Les formations spécialisées : secours routier, feux de forêt, spécialités opérationnelles, encadrement et management."),
]

# (category, theme code, short label for the path, title, description, [doc ids], link sources)
# link sources: existing theme sources whose courses are reused (linked, never duplicated) in this theme
THEMES = [
    ("SUAP", "GQS", "GQS", "GQS — Gestes qui sauvent", "Sensibilisation aux gestes qui sauvent (références techniques nationales).", ["d093"], []),
    ("INC", "TOX", "TOX", "Toxicité des fumées", "Prévenir les risques liés à la toxicité des fumées (GDO).", ["d111"], []),
    ("INC", "GAZ", "GAZ", "Interventions en présence de gaz", "Doctrine gaz et gaz naturel liquéfié (GDO, PIO GNL).", ["d109", "d128"], []),
    ("INC", "ELEC", "ÉLEC", "Opérations en présence d'électricité", "Risque électrique en intervention (GDO).", ["d103"], []),
    ("INC", "AGRI", "AGRI", "Milieu agricole et silos", "Interventions en milieu agricole et dans les silos (GDO).", ["d108", "d110"], []),
    ("INC", "PATR", "PATR", "Patrimoine culturel et églises", "Protection et sauvegarde du patrimoine culturel, feux d'églises (GDO, PIO).", ["d112", "d125"], []),
    ("INC", "BATI", "BÂTI", "Bâtiments et stockages : cas particuliers", "Compléments PIO : façades ITE, ouate de cellulose, murs porteurs, planchers bois, stockages, amiante, diphasique.",
     ["d122", "d120", "d127", "d129", "d119", "d124", "d126", "d118", "d123"], []),
    ("JSP", "JSP", "JSP", "Formation des jeunes sapeurs-pompiers", "Référentiels nationaux de formation et d'évaluation JSP / JMP (cycles 1 à 4).", ["d092", "d091"], []),
    ("JSP", "ANIM", "ANIM", "Animateurs JSP", "Activités, compétences et évaluation des animateurs.", ["d089", "d090"], []),
    ("JSP", "JSEC", "PSC", "Secourisme du JSP (PSC)", "Les cours PSC de l'application, repris pour les JSP.", [], ["RTN-PSC"]),
    ("SR", "VEA", "VE", "Véhicules à énergies alternatives", "Feux de packs batteries sur véhicules électriques (PIO).", ["d130"], []),
    ("SR", "SCOND", "COND", "Conduite des véhicules d'incendie", "Les cours de conduite repris pour le secours routier.", [], ["CAT-SPE-COND"]),
    ("FDF", "NIV", "FDF 1-5", "Formation feux de forêt FDF 1 à 5", "GNR feux de forêt et progression par niveau (scénarios FDF 1 à 5).",
     ["d024", "d025", "d026", "d027", "d028", "d029"], []),
    ("FDF", "AER", "AER", "Appui aérien (AER 1 à 4)", "Emploi des moyens aériens en feux de forêt (scénarios AER).", ["d030", "d031", "d032", "d033", "d024"], []),
    ("FDF", "DIH", "DIH", "Hélicoptères bombardiers d'eau (DIH)", "Scénario DIH 1 et GNR feux de forêt.", ["d034", "d024"], []),
    ("FDF", "RDV", "RDV", "Points de rencontre des secours en forêt", "PIO points de rencontre.", ["d036"], []),
    ("SPE", "FDC", "FDC", "Formation et développement des compétences", "Référentiels compétences, formation et certification FDC.", ["d000", "d001", "d002"], []),
    ("SPE", "IBNB", "IBNB", "Navires et bateaux (IBNB)", "Interventions à bord des navires et bateaux : référentiels et GDO.", ["d004", "d005", "d003", "d006", "d007", "d128"], []),
    ("SPE", "CAN", "CAN", "Secours en canyon", "GNR canyon et scénarios CAN 1 / CAN 2.", ["d008", "d009", "d010"], []),
    ("SPE", "COND", "COND", "Conduite des véhicules d'incendie et de secours", "Référentiels activités-compétences et évaluation.", ["d011", "d012"], []),
    ("SPE", "CYN", "CYN", "Cynotechnie", "GNR, scénarios CYN 1 à 3 et modules, GDO équipes cynotechniques.", ["d013", "d014", "d015", "d016", "d017", "d018", "d019", "d020"], []),
    ("SPE", "EAP", "EAP", "Encadrement des activités physiques", "Référentiels compétences, formation et évaluation EAP.", ["d021", "d022", "d023"], []),
    ("SPE", "ISS", "ISS", "Interventions en site souterrain", "GNR et scénario ISS 1.", ["d037", "d038"], []),
    ("SPE", "IMP", "IMP", "Milieu périlleux / GRIMP", "GNR GRIMP, scénarios IMP 1 / IMP 2, GDO milieu périlleux et montagne.", ["d039", "d040", "d041", "d042"], []),
    ("SPE", "PREV", "PRÉV", "Prévention", "GNR prévention.", ["d043"], []),
    ("SPE", "RCH", "RCH", "Risques chimiques et biologiques", "Scénarios RCH 1 à 4.", ["d044", "d045", "d046", "d047"], []),
    ("SPE", "RAD", "RAD", "Risques radiologiques", "GNR RAD et scénarios RAD 2 à 4.", ["d048", "d049", "d050", "d051", "d052"], []),
    ("SPE", "SDE", "SDE", "Sauvetage-déblaiement", "GNR sauvetage-déblaiement et GDO milieux effondrés ou instables.", ["d053", "d054"], []),
    ("SPE", "SMO", "SMO", "Secours en montagne", "GNR, scénarios SMO 1 à 3, modules glace et neige.", ["d055", "d056", "d057", "d058", "d059", "d060", "d061", "d062"], []),
    ("SPE", "SAV", "SAV", "Sauvetage aquatique", "GNR, référentiel emplois, scénarios SAV 1 à 3 et références techniques SSA.", ["d063", "d064", "d065", "d066", "d067", "d098"], []),
    ("SPE", "SIC", "SIC", "Systèmes d'information et de communication", "Référentiels compétences, formation et certification SIC.", ["d069", "d070", "d068"], []),
    ("EMP", "CMD", "CMD", "Exercice du commandement", "GDO exercice du commandement et conduite des opérations (tous emplois).", ["d105"], []),
    ("EMP", "EQU", "ÉQU", "Équipier", "Emploi d'équipier (référentiel à fournir).", [], []),
    ("EMP", "CEQ", "CE", "Chef d'équipe", "Emploi de chef d'équipe (référentiel à fournir).", [], []),
    ("EMP", "CA1", "CA 1E", "Chef d'agrès un engin une équipe", "Référentiels activités-compétences et évaluation SPP / SPV.", ["d071", "d072", "d073", "d074"], []),
    ("EMP", "CATE", "CATE", "Chef d'agrès tout engin", "Emploi de chef d'agrès tout engin (référentiel à fournir).", [], []),
    ("EMP", "SOG", "SOG", "Sous-officier de garde", "Emploi de sous-officier de garde (référentiel à fournir).", [], []),
    ("EMP", "OFG", "OFG", "Officier de garde", "Référentiels activités-compétences et évaluation.", ["d075", "d076"], []),
    ("EMP", "OFE", "OFE", "Officier d'encadrement", "Référentiels activités-compétences et évaluation.", ["d077", "d078"], []),
    ("EMP", "MRSC", "MRSC", "Manageur des risques de sécurité civile", "Référentiels activités-compétences et évaluation.", ["d079", "d080"], []),
    ("EMP", "CDG", "CDG", "Chef de groupe", "Référentiels activités-compétences et évaluation.", ["d081", "d082"], []),
    ("EMP", "CDC", "CDC", "Chef de colonne", "Référentiels activités-compétences et évaluation.", ["d083", "d084"], []),
    ("EMP", "CDS", "CDS", "Chef de site", "Référentiels activités-compétences et évaluation.", ["d085", "d086"], []),
    ("EMP", "DIR", "DIR", "Direction", "Formation initiale de colonel SPP et cycle supérieur de professionnalisation.", ["d087", "d088"], []),
    ("DOC", "CORP", "CORPUS", "Architecture du corpus doctrinal", "Vadémécum doctrine, architecture du corpus, croquis opérationnel.", ["d133", "d131", "d132"], []),
    ("DOC", "SOUT", "SOUT", "Préparation et soutien de l'intervenant", "GDO préparation et soutien de l'intervenant en opération.", ["d101"], []),
    ("DOC", "DRON", "DRONE", "Drones et aéronefs ULM", "GDO appareils télépilotés et GDO interventions sur des aéronefs ULM.", ["d104", "d106"], []),
    ("DOC", "PIOT", "PIO", "PIO transverses", "Gestion des appels de détresse, interventions relatives au tronçonnage.", ["d117", "d121"], []),
]


# Categories reorganised (Dec 2026): Secours routier and Feux de forêt become groups of Spécialités; the former
# "Emplois et encadrement" and "Doctrine et références" themes are filed by subject. Sources never change, so
# courses, questions and progress keep their identity. theme source -> (category, path group)
RECLASS = {
    **{s: ("SPE", "SR") for s in ("GDO-SR", "CAT-SR-VEA", "CAT-SR-SCOND")},
    **{s: ("SPE", "FDF") for s in ("GDO-FDF", "CAT-FDF-NIV", "CAT-FDF-AER", "CAT-FDF-DIH", "CAT-FDF-RDV")},
    **{f"CAT-EMP-{c}": ("INC", "INC") for c in ("CMD", "EQU", "CEQ", "CA1", "CATE", "SOG", "OFG", "CDG", "CDC", "CDS")},
    **{f"CAT-EMP-{c}": ("SPE", "ENC") for c in ("OFE", "MRSC", "DIR")},
    "CAT-DOC-CORP": ("INC", "INC"), "CAT-DOC-PIOT": ("INC", "INC"),
    "CAT-DOC-SOUT": ("SUAP", "SUAP"), "CAT-DOC-DRON": ("SPE", "CAT-DOC-DRON"),
}
GROUP_TITLES = {"SR": "Secours routier", "FDF": "Feux de forêt", "ENC": "Encadrement et management"}
