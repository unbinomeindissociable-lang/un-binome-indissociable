# Iteration 8: 4 new INCENDIE GTO themes (ARI/MV, SMS, VENT, SAUV) as INC path levels + content checks
import json
import os
import uuid
from pathlib import Path

import pytest
import requests
from dotenv import load_dotenv

load_dotenv("/app/frontend/.env")
API = os.environ["EXPO_PUBLIC_BACKEND_URL"].rstrip("/") + "/api"
SEEDS = Path("/app/backend/seeds")

GUIDES = {
    "ARI": ("gto-mv", "gto_mv", "Engagement en milieu vicié", 15,
            "Guide de techniques opérationnelles « Engagement en milieu vicié », 2e édition, septembre 2023, DGSCGC"),
    "SMS": ("gto-sms", "gto_sms", "Sauvetages et mises en sécurité", 14,
            "Guide de techniques opérationnelles « Sauvetages et mises en sécurité », version 2, 2024, DGSCGC"),
    "VENT": ("gto-ven", "gto_ven", "Ventilation opérationnelle", 21,
             "Guide de techniques opérationnelles « Ventilation opérationnelle », avril 2019, DGSCGC"),
    "SAUV": ("gto-sop", "gto_sop", "Sauvegarde opérationnelle", 13,
             "Guide de techniques opérationnelles « Sauvegarde opérationnelle », 1re édition, février 2024, DGSCGC"),
}


def h(tok):
    return {"Authorization": f"Bearer {tok}"}


def flat(level):
    return [c for ch in level["chapters"] for c in ch["courses"]]


@pytest.fixture(scope="module")
def tok():
    email = f"test_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!", "pseudo": "TEST_gto8",
                                                     "statut": "civil", "avatar": "shield-account"})
    assert r.status_code == 200, r.text
    print("TEST USER", email)
    return r.json()["token"]


@pytest.fixture(scope="module")
def levels(tok):
    r = requests.get(f"{API}/me/path", params={"category": "INC"}, headers=h(tok))
    assert r.status_code == 200, r.text
    return {l["short"]: l for l in r.json()["levels"]}, [l["short"] for l in r.json()["levels"]]


class TestIncLevels:
    def test_order_and_counts(self, levels):
        by, order = levels
        assert order == ["ETE", "ARI", "SMS", "VENT", "SAUV"]
        counts = [len(flat(by[s])) for s in order]
        print(counts)
        assert counts == [19, 15, 14, 21, 13]

    def test_only_ete_unlocked(self, levels):
        by, order = levels
        assert by["ETE"]["unlocked"] is True
        for s in order[1:]:
            assert by[s]["unlocked"] is False, s
            assert not any(c["unlocked"] for c in flat(by[s])), s
            assert by[s]["exam_unlocked"] is False

    def test_titles(self, levels):
        by, _ = levels
        for s, g in GUIDES.items():
            assert by[s]["title"] == g[2]

    def test_ari_course_403(self, tok, levels):
        by, _ = levels
        for s in GUIDES:
            first = flat(by[s])[0]["id"]
            r = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": first}, headers=h(tok))
            assert r.status_code == 403, (s, r.status_code, r.text)

    def test_new_level_exam_403(self, tok, levels):
        by, _ = levels
        r = requests.post(f"{API}/attempts", json={"mode": "path_exam", "theme_id": by["ARI"]["theme_id"]}, headers=h(tok))
        assert r.status_code == 403, r.text

    def test_suap_regression(self, tok):
        r = requests.get(f"{API}/me/path", headers=h(tok))
        assert [l["short"] for l in r.json()["levels"]] == ["PSC 1", "PSE 1", "PSE 2"]


@pytest.mark.parametrize("short", list(GUIDES))
def test_theme_content(tok, levels, short):
    by, _ = levels
    pdir, seed, _title, n, src = GUIDES[short]
    cs = flat(by[short])
    problems, schemas, missing_pages = [], 0, []
    for c in cs:
        d = requests.get(f"{API}/content/courses/{c['id']}", headers=h(tok)).json()
        content = d.get("content") or ""
        if "# " not in content:
            problems.append((c["title"], "no # section"))
        if d.get("pages_dir") != pdir or not d.get("pages"):
            problems.append((c["title"], "pages", d.get("pages_dir")))
        if d.get("source_doc") != src:
            problems.append((c["title"], "source", d.get("source_doc")))
        if d.get("schema"):
            schemas += 1
        for p in d.get("pages") or []:
            if not Path(f"/app/backend/static/{pdir}/p-{p:03d}.jpg").exists():
                missing_pages.append((c["title"], p))
        q = requests.get(f"{API}/content/questions", params={"parent_id": c["id"]}, headers=h(tok)).json()
        if len(q) < 20:
            problems.append((c["title"], "questions", len(q)))
        if any(o.get("correct") for qq in q for o in qq["options"]):
            problems.append((c["title"], "answers leaked"))
        if any(len(qq["options"]) < 3 for qq in q):
            problems.append((c["title"], "question with <3 options"))
    print(short, "schemas", schemas, "/", len(cs), "problems", problems, "missing pages", missing_pages)
    assert not problems
    assert not missing_pages
    assert schemas >= len(cs) // 2  # "schema on most"


@pytest.mark.parametrize("short", list(GUIDES))
def test_static_page_served(tok, levels, short):
    by, _ = levels
    pdir = GUIDES[short][0]
    d = requests.get(f"{API}/content/courses/{flat(by[short])[0]['id']}", headers=h(tok)).json()
    p = d["pages"][0]
    r = requests.get(f"{API}/static/{pdir}/p-{p:03d}.jpg")
    assert r.status_code == 200 and r.headers["content-type"].startswith("image/"), (pdir, p, r.status_code)


def test_cours_tab_five_themes():
    specs = requests.get(f"{API}/content/specialties").json()
    inc = next(s for s in specs if s.get("code") == "INC")
    themes = requests.get(f"{API}/content/themes", params={"parent_id": inc["id"]}).json()
    titles = [t["title"] for t in themes]
    print(titles)
    assert titles == ["Établissements et techniques d'extinction", "Engagement en milieu vicié",
                      "Sauvetages et mises en sécurité", "Ventilation opérationnelle", "Sauvegarde opérationnelle"]


def test_seed_json_matches_db(levels):
    """chapters in DB must match seed json fiches per guide"""
    by, _ = levels
    for short, g in GUIDES.items():
        data = json.loads((SEEDS / f"{g[1]}.json").read_text(encoding="utf-8"))
        exp = [(ch["title"], len(ch["fiches"])) for ch in data["chapters"]]
        got = [(ch["title"], ch["total"]) for ch in by[short]["chapters"]]
        assert got == exp, (short, got, exp)
