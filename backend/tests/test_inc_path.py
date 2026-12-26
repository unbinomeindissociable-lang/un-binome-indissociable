# Iteration 7: INCENDIE GTO « Établissements et techniques d'extinction » as INC theme + INC path level + SUAP regression
import os
import uuid
import pytest
import requests
from dotenv import load_dotenv
load_dotenv("/app/frontend/.env")

BASE = os.environ["EXPO_PUBLIC_BACKEND_URL"].rstrip("/")
API = BASE + "/api"
SRC = "Guide de techniques opérationnelles « Établissements et techniques d'extinction », 29 août 2018, DGSCGC"


def h(tok):
    return {"Authorization": f"Bearer {tok}"}


@pytest.fixture(scope="module")
def tok():
    email = f"test_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!", "pseudo": "TEST_inc",
                                                     "statut": "civil", "avatar": "shield-account"})
    assert r.status_code == 200, r.text
    print("TEST USER", email)
    return r.json()["token"]


@pytest.fixture(scope="module")
def inc_level(tok):
    r = requests.get(f"{API}/me/path", params={"category": "INC"}, headers=h(tok))
    assert r.status_code == 200, r.text
    return r.json()["levels"]


def flat(level):
    return [c for ch in level["chapters"] for c in ch["courses"]]


class TestIncPath:
    def test_inc_one_level_structure(self, inc_level):
        assert len(inc_level) == 5  # iteration 8: 5 GTO guides
        lv = inc_level[0]
        assert lv["short"] == "ETE" and lv["unlocked"] is True and lv["validated"] is False
        got = [(c["title"], c["total"]) for c in lv["chapters"]]
        print(got)
        assert got == [("Ressources en eau", 3), ("Les établissements", 7), ("Les techniques d'extinction", 9)]

    def test_inc_lock_states(self, inc_level):
        cs = flat(inc_level[0])
        assert len(cs) == 19
        assert cs[0]["unlocked"] is True
        assert all(not c["unlocked"] for c in cs[1:])
        assert inc_level[0]["exam_unlocked"] is False

    def test_lowercase_category(self, tok):
        r = requests.get(f"{API}/me/path", params={"category": "inc"}, headers=h(tok))
        assert r.status_code == 200 and len(r.json()["levels"]) == 5

    def test_suap_default_unchanged(self, tok):
        r = requests.get(f"{API}/me/path", headers=h(tok))
        assert r.status_code == 200
        assert [l["short"] for l in r.json()["levels"]] == ["PSC 1", "PSE 1", "PSE 2"]

    def test_second_course_403(self, tok, inc_level):
        cs = flat(inc_level[0])
        r = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": cs[1]["id"]}, headers=h(tok))
        assert r.status_code == 403, r.text

    def test_inc_exam_locked_403(self, tok, inc_level):
        r = requests.post(f"{API}/attempts", json={"mode": "path_exam", "theme_id": inc_level[0]["theme_id"]}, headers=h(tok))
        assert r.status_code == 403, r.text

    def test_first_course_200_stakes_heart(self, tok, inc_level):
        before = requests.get(f"{API}/me/hearts", headers=h(tok)).json()["hearts"]
        cs = flat(inc_level[0])
        r = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": cs[0]["id"]}, headers=h(tok))
        assert r.status_code == 200, r.text
        s = r.json()
        assert len(s["questions"]) >= 5
        after = requests.get(f"{API}/me/hearts", headers=h(tok)).json()["hearts"]
        assert after == before - 1


class TestIncContent:
    def test_all_courses_content(self, tok, inc_level):
        cs = flat(inc_level[0])
        schemas, problems = 0, []
        for c in cs:
            d = requests.get(f"{API}/content/courses/{c['id']}", headers=h(tok)).json()
            if "# " not in (d.get("content") or ""):
                problems.append((c["title"], "no # section"))
            if d.get("pages_dir") != "gto-ete" or not d.get("pages"):
                problems.append((c["title"], "pages", d.get("pages_dir")))
            if d.get("source_doc") != SRC:
                problems.append((c["title"], "source", d.get("source_doc")))
            if d.get("schema"):
                schemas += 1
            q = requests.get(f"{API}/content/questions", params={"parent_id": c["id"]}, headers=h(tok)).json()
            if len(q) < 20:
                problems.append((c["title"], "questions", len(q)))
            if any(o.get("correct") for qq in q for o in qq["options"]):
                problems.append((c["title"], "answers leaked"))
        print("schemas", schemas, "problems", problems)
        assert not problems
        assert schemas >= 16

    def test_static_page(self):
        r = requests.get(f"{API}/static/gto-ete/p-055.jpg")
        assert r.status_code == 200 and r.headers["content-type"].startswith("image/")

    def test_cours_tab_hierarchy(self, tok):
        specs = requests.get(f"{API}/content/specialties").json()
        inc = next(s for s in specs if s.get("code") == "INC")
        themes = requests.get(f"{API}/content/themes", params={"parent_id": inc["id"]}).json()
        assert any(t["title"] == "Établissements et techniques d'extinction" for t in themes)
        t = next(t for t in themes if t["title"] == "Établissements et techniques d'extinction")
        chs = requests.get(f"{API}/content/chapters", params={"parent_id": t["id"]}).json()
        assert len(chs) == 3
        subs = requests.get(f"{API}/content/subchapters", params={"parent_id": chs[0]["id"]}).json()
        print([s["title"] for s in subs])
        assert {s["title"] for s in subs} <= {"Généralités", "Fiches techniques"}


ADMIN = {"email": "admin@binome-indissociable.fr", "password": "Binome-87IOw5xSBmaX0lI"}


class TestIncProgress:
    """Pass the 1st INC course with all-correct answers -> validated, heart refunded, 2nd unlocked; SUAP untouched"""

    def test_pass_first_unlocks_second(self):
        adm = requests.post(f"{API}/auth/login", json=ADMIN).json()["token"]
        email = f"test_{uuid.uuid4().hex[:8]}@example.com"
        t = requests.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!", "pseudo": "TEST_incp",
                                                         "statut": "civil", "avatar": "shield-account"}).json()["token"]
        lv = requests.get(f"{API}/me/path", params={"category": "INC"}, headers=h(t)).json()["levels"][0]
        first = flat(lv)[0]["id"]
        s = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": first}, headers=h(t)).json()
        for q in s["questions"]:
            full = requests.get(f"{API}/content/questions/{q['id']}", headers=h(adm)).json()
            flags = {o["text"]: o["correct"] for o in full["options"]}
            sel = sorted(i for i, o in enumerate(q["options"]) if flags[o["text"]])
            assert requests.post(f"{API}/attempts/{s['attempt_id']}/answer", json={"question_id": q["id"], "selected": sel}, headers=h(t)).status_code == 200
        f = requests.post(f"{API}/attempts/{s['attempt_id']}/finish", headers=h(t)).json()
        print(f.get("path_passed"), f.get("score"), f.get("total"))
        assert requests.get(f"{API}/me/hearts", headers=h(t)).json()["hearts"] == 5
        cs = flat(requests.get(f"{API}/me/path", params={"category": "INC"}, headers=h(t)).json()["levels"][0])
        assert cs[0]["done"] and cs[1]["unlocked"] and not cs[2]["unlocked"]
        suap = requests.get(f"{API}/me/path", headers=h(t)).json()["levels"]
        assert sum(ch["done"] for l in suap for ch in l["chapters"]) == 0
