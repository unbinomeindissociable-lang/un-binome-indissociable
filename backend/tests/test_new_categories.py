# Iteration 11: new categories/guides — SUAP+SSUAP, INC+GDO, SR (GDO-SR), FDF (GDO-FDF): path, lock, content, pages, exams
import os
import re
import uuid
import pytest
import requests
from dotenv import load_dotenv
load_dotenv("/app/frontend/.env")

BASE = os.environ["EXPO_PUBLIC_BACKEND_URL"].rstrip("/")
API = BASE + "/api"
EXPECTED = {"SUAP": ["PSC 1", "PSE 1", "PSE 2", "SSUAP"],
            "INC": None, "SR": ["SR"], "FDF": ["FDF"]}
NEW = {"SUAP": ("SSUAP", "gdo-ssuap", 15), "INC": ("GDO", "gdo-str", 29),
       "SR": ("SR", "gdo-sr", 26), "FDF": ("FDF", "gdo-fdf", 23)}
GARBLED = re.compile(r"(Ã[\x80-\xbf©¨ ]|â€|\ufffd|�)")


def h(tok):
    return {"Authorization": f"Bearer {tok}"}


def flat(level):
    return [c for ch in level["chapters"] for c in ch["courses"]]


@pytest.fixture(scope="module")
def tok():
    email = f"test_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!", "pseudo": "TEST_cat",
                                                     "statut": "civil", "avatar": "shield-account"})
    assert r.status_code == 200, r.text
    return r.json()["token"]


@pytest.fixture(scope="module")
def paths(tok):
    out = {}
    for cat in ("SUAP", "INC", "SR", "FDF"):
        r = requests.get(f"{API}/me/path", params={"category": cat}, headers=h(tok))
        assert r.status_code == 200, r.text
        out[cat] = r.json()["levels"]
    return out


@pytest.fixture(scope="module")
def specs():
    r = requests.get(f"{API}/content/specialties")
    assert r.status_code == 200
    return {s["code"]: s for s in r.json()}


class TestPathLevels:
    def test_suap_levels(self, paths):
        lv = paths["SUAP"]
        assert [x["short"] for x in lv] == EXPECTED["SUAP"]
        assert [x["unlocked"] for x in lv] == [True, False, False, False]

    def test_inc_levels(self, paths):
        lv = paths["INC"]
        assert len(lv) == 6, [x["short"] for x in lv]
        assert lv[-1]["short"] == "GDO"
        assert lv[0]["unlocked"] and not any(x["unlocked"] for x in lv[1:])

    @pytest.mark.parametrize("cat", ["SR", "FDF"])
    def test_single_levels(self, paths, cat):
        lv = paths[cat]
        assert [x["short"] for x in lv] == EXPECTED[cat]
        assert lv[0]["unlocked"] is True and lv[0]["validated"] is False

    @pytest.mark.parametrize("cat", ["SUAP", "INC", "SR", "FDF"])
    def test_new_level_course_count(self, paths, cat):
        short, _, n = NEW[cat]
        lv = next(x for x in paths[cat] if x["short"] == short)
        assert len(flat(lv)) == n, len(flat(lv))


class TestPathLock:
    @pytest.mark.parametrize("cat", ["SUAP", "INC"])
    def test_locked_new_level_403(self, tok, paths, cat):
        short = NEW[cat][0]
        lv = next(x for x in paths[cat] if x["short"] == short)
        r = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": flat(lv)[0]["id"]}, headers=h(tok))
        assert r.status_code == 403, r.text
        r = requests.post(f"{API}/attempts", json={"mode": "path_exam", "theme_id": lv["theme_id"]}, headers=h(tok))
        assert r.status_code == 403, r.text

    @pytest.mark.parametrize("cat", ["SR", "FDF"])
    def test_second_course_locked_and_exam_locked(self, tok, paths, cat):
        lv = paths[cat][0]
        r = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": flat(lv)[1]["id"]}, headers=h(tok))
        assert r.status_code == 403, r.text
        r = requests.post(f"{API}/attempts", json={"mode": "path_exam", "theme_id": lv["theme_id"]}, headers=h(tok))
        assert r.status_code == 403, r.text

    @pytest.mark.parametrize("cat", ["SR", "FDF"])
    def test_first_course_startable(self, tok, paths, cat):
        lv = paths[cat][0]
        r = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": flat(lv)[0]["id"]}, headers=h(tok))
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["mode"] == "path" and len(d["questions"]) == 10


class TestNewContent:
    @pytest.mark.parametrize("cat", ["SUAP", "INC", "SR", "FDF"])
    def test_courses_content_pages_questions(self, paths, cat):
        short, pdir, _ = NEW[cat]
        lv = next(x for x in paths[cat] if x["short"] == short)
        problems = []
        checked_imgs = 0
        for i, c in enumerate(flat(lv)):
            d = requests.get(f"{API}/content/courses/{c['id']}").json()
            txt = (d.get("content") or "")
            if len(txt) < 300:
                problems.append(f"{c['title']}: short content {len(txt)}")
            if GARBLED.search(txt) or GARBLED.search(d.get("title") or ""):
                problems.append(f"{c['title']}: garbled text {GARBLED.search(txt + (d.get('title') or '')).group(0)!r}")
            if d.get("pages_dir") != pdir or not d.get("pages"):
                problems.append(f"{c['title']}: pages_dir={d.get('pages_dir')} pages={d.get('pages')}")
            if not d.get("source_doc"):
                problems.append(f"{c['title']}: no source_doc")
            qs = requests.get(f"{API}/content/questions", params={"parent_id": c["id"]}).json()
            if len(qs) < 20:
                problems.append(f"{c['title']}: {len(qs)} questions")
            for q in qs:
                if GARBLED.search(q.get("prompt") or ""):
                    problems.append(f"{c['title']}: garbled question {q['prompt'][:60]}")
                    break
            pages = d.get("pages") or []
            # check first + last image of every course
            for p in {pages[0], pages[-1]} if pages else []:
                r = requests.get(f"{API}/static/{pdir}/p-{p:03d}.jpg")
                checked_imgs += 1
                if r.status_code != 200 or "image" not in r.headers.get("content-type", ""):
                    problems.append(f"{c['title']}: image p-{p:03d} -> {r.status_code}")
        print(cat, "images checked", checked_imgs)
        assert not problems, problems[:15]


class TestExams:
    def test_inc_specialty_exam(self, tok, specs):
        r = requests.post(f"{API}/attempts", json={"mode": "exam", "specialty_id": specs["INC"]["id"]}, headers=h(tok))
        assert r.status_code == 200, r.text
        d = r.json()
        assert len(d["questions"]) == 30 and d["time_limit"] == 1800
        assert "complet" in d["course_title"]

    @pytest.mark.parametrize("cat", ["SR", "FDF", "SUAP"])
    def test_theme_exam_new_guides(self, tok, paths, cat):
        short = NEW[cat][0]
        lv = next(x for x in paths[cat] if x["short"] == short)
        r = requests.post(f"{API}/attempts", json={"mode": "exam", "theme_id": lv["theme_id"]}, headers=h(tok))
        assert r.status_code == 200, r.text
        d = r.json()
        assert len(d["questions"]) == 30 and d["time_limit"] == 1800
        aid = d["attempt_id"]
        q = d["questions"][0]
        r = requests.post(f"{API}/attempts/{aid}/answer", json={"question_id": q["id"], "selected": [0]}, headers=h(tok))
        assert r.status_code == 200, r.text
        r = requests.post(f"{API}/attempts/{aid}/finish", headers=h(tok))
        assert r.status_code == 200, r.text

    @pytest.mark.parametrize("cat", ["SR", "FDF"])
    def test_specialties_active_and_tree(self, specs, cat):
        s = specs[cat]
        tree = requests.get(f"{API}/specialties/{s['id']}/tree").json()
        assert len(tree) == 1
        n = sum(len(sc["courses"]) for ch in tree[0]["chapters"] for sc in ch["subchapters"])
        assert n == NEW[cat][2]
