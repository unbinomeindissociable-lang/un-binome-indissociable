# Iteration 10: INCENDIE specialty mock exam (mode exam + specialty_id) + regression of theme exams
import os
import uuid

import pytest
import requests
from dotenv import load_dotenv

load_dotenv("/app/frontend/.env")
API = os.environ["EXPO_PUBLIC_BACKEND_URL"].rstrip("/") + "/api"
INC_ID = "6b19992f13cdc9152fd3052f"


def h(tok):
    return {"Authorization": f"Bearer {tok}"}


@pytest.fixture(scope="module")
def tok():
    email = f"test_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!", "pseudo": "TEST_exam10",
                                                     "statut": "civil", "avatar": "shield-account"})
    assert r.status_code == 200, r.text
    return r.json()["token"]


@pytest.fixture(scope="module")
def specs():
    return requests.get(f"{API}/content/specialties").json()


@pytest.fixture(scope="module")
def inc_themes():
    r = requests.get(f"{API}/content/themes", params={"parent_id": INC_ID})
    assert r.status_code == 200
    return r.json()


@pytest.fixture(scope="module")
def spec_exam(tok):
    r = requests.post(f"{API}/attempts", json={"mode": "exam", "specialty_id": INC_ID}, headers=h(tok))
    assert r.status_code == 200, r.text
    return r.json()


class TestIncSpecialtyExam:
    def test_inc_specialty_exists(self, specs, inc_themes):
        inc = [s for s in specs if s["id"] == INC_ID]
        assert inc and inc[0]["code"] == "INC"
        assert len(inc_themes) == 5, [t["title"] for t in inc_themes]

    def test_spec_exam_shape(self, spec_exam):
        assert spec_exam["mode"] == "exam"
        assert spec_exam["time_limit"] == 1800
        assert spec_exam["course_title"] == "Examen blanc · INCENDIE complet"
        assert len(spec_exam["questions"]) == 30
        assert len({q["id"] for q in spec_exam["questions"]}) == 30
        for q in spec_exam["questions"]:
            assert q["options"] and all(o.get("correct") is False for o in q["options"])  # answers masked

    def test_spec_exam_multiple_guides(self, spec_exam, inc_themes):
        # map question -> course -> theme straight from Mongo (question payload has no course_id)
        from bson import ObjectId
        from pymongo import MongoClient
        load_dotenv("/app/backend/.env")
        db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
        qids = [ObjectId(q["id"]) for q in spec_exam["questions"]]
        cids = {q["course_id"] for q in db.questions.find({"_id": {"$in": qids}}, {"course_id": 1})}
        courses = list(db.courses.find({"_id": {"$in": [ObjectId(c) for c in cids]}}, {"subchapter_id": 1, "specialty_id": 1}))
        assert all(c.get("specialty_id") == INC_ID for c in courses)
        subs = list(db.subchapters.find({"_id": {"$in": [ObjectId(c["subchapter_id"]) for c in courses]}}, {"chapter_id": 1}))
        chs = list(db.chapters.find({"_id": {"$in": [ObjectId(s["chapter_id"]) for s in subs]}}, {"theme_id": 1}))
        themes = {c["theme_id"] for c in chs}
        print("distinct INC guides in exam:", len(themes))
        assert themes <= {t["id"] for t in inc_themes}
        assert len(themes) >= 3

    def test_spec_exam_answer_finish_results(self, tok, spec_exam):
        aid = spec_exam["attempt_id"]
        for q in spec_exam["questions"][:3]:
            r = requests.post(f"{API}/attempts/{aid}/answer", json={"question_id": q["id"], "selected": [0]}, headers=h(tok))
            assert r.status_code == 200, r.text
        f = requests.post(f"{API}/attempts/{aid}/finish", headers=h(tok))
        assert f.status_code == 200, f.text
        g = requests.get(f"{API}/attempts/{aid}", headers=h(tok))
        assert g.status_code == 200
        d = g.json()
        assert d["course_title"] == "Examen blanc · INCENDIE complet"
        assert d.get("finished") is True
        assert d["total"] == 30

    def test_inc_theme_exam_still_works(self, tok, inc_themes):
        r = requests.post(f"{API}/attempts", json={"mode": "exam", "theme_id": inc_themes[0]["id"]}, headers=h(tok))
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["time_limit"] == 1800 and d["course_title"].startswith("Examen blanc · ")
        assert 5 <= len(d["questions"]) <= 30

    def test_suap_theme_exams_unchanged(self, tok, specs):
        suap = [s for s in specs if s["code"] == "SUAP"][0]
        themes = requests.get(f"{API}/content/themes", params={"parent_id": suap["id"]}).json()
        assert len(themes) == 3
        for t in themes:
            r = requests.post(f"{API}/attempts", json={"mode": "exam", "theme_id": t["id"]}, headers=h(tok))
            assert r.status_code == 200, r.text
            d = r.json()
            assert d["course_title"] == f"Examen blanc · {t['title'].split(' — ')[0]}"
            assert len(d["questions"]) == 30 and d["time_limit"] == 1800

    def test_invalid_specialty(self, tok):
        r = requests.post(f"{API}/attempts", json={"mode": "exam", "specialty_id": "000000000000000000000000"}, headers=h(tok))
        assert r.status_code == 404
        r = requests.post(f"{API}/attempts", json={"mode": "exam", "specialty_id": "bad"}, headers=h(tok))
        assert r.status_code == 404

    def test_exam_requires_auth(self):
        r = requests.post(f"{API}/attempts", json={"mode": "exam", "specialty_id": INC_ID})
        assert r.status_code in (401, 403)
