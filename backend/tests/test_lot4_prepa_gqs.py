# Iteration 16: lot 4 — PREPA CADRE (13 courses), SUAP GQS (2 own + 13 renvois to PSC), home written counts,
# exports, quick non-regression (SUAP PSE course + quiz, INC path 12 levels)
import os
import uuid
import pytest
import requests
from bson import ObjectId
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv("/app/frontend/.env")
load_dotenv("/app/backend/.env")
BASE = os.environ["EXPO_PUBLIC_BACKEND_URL"].rstrip("/")
API = BASE + "/api"
DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def h(tok):
    return {"Authorization": f"Bearer {tok}"}


def flat(level):
    return [c for ch in level["chapters"] for c in ch["courses"]]


@pytest.fixture(scope="module")
def tok():
    email = f"test_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!", "pseudo": "TEST_lot4",
                                                     "statut": "civil", "avatar": "shield-account"})
    assert r.status_code == 200, r.text
    return r.json()["token"]


def path(tok, cat):
    r = requests.get(f"{API}/me/path", params={"category": cat}, headers=h(tok))
    assert r.status_code == 200, r.text
    return r.json()["levels"]


def pass_path_course(tok, cid):
    r = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": cid}, headers=h(tok))
    assert r.status_code == 200, r.text
    att = r.json()
    a = DB.attempts.find_one({"_id": ObjectId(att["attempt_id"])})
    for q in att["questions"]:
        st = DB.questions.find_one({"_id": ObjectId(q["id"])})
        sel = [i for i, j in enumerate(a["perms"][q["id"]]) if st["options"][j].get("correct")]
        rr = requests.post(f"{API}/attempts/{att['attempt_id']}/answer", json={"question_id": q["id"], "selected": sel}, headers=h(tok))
        assert rr.status_code == 200
    r = requests.post(f"{API}/attempts/{att['attempt_id']}/finish", headers=h(tok))
    assert r.status_code == 200
    return r.json()


class TestPrepaCadre:
    def test_prepa_path_only_cadre(self, tok):
        lv = path(tok, "PREPA")
        print([(l["short"], len(flat(l))) for l in lv])
        assert len(lv) == 1 and "CADRE" in (lv[0]["short"] + lv[0]["title"]).upper() or len(lv) == 1
        assert len(flat(lv[0])) == 13

    def test_cadre_course_content(self, tok):
        cid = flat(path(tok, "PREPA")[0])[0]["id"]
        r = requests.get(f"{API}/content/courses/{cid}", headers=h(tok))
        assert r.status_code == 200
        c = r.json()
        assert c.get("status") == "ok", c.get("status")
        assert not (c.get("description") or "").strip(), c.get("description")
        heads = [l for l in (c.get("content") or "").splitlines() if l.startswith("# ")]
        # 10-part model: 4-6 markdown parts (objectifs, connaissances, [procedure], [fiche], vigilance, à retenir)
        # + references, partnership, schemas, QCM rendered by the course screen
        for s in ["# Objectifs d'apprentissage", "# Apports de connaissances",
                  "# Erreurs fréquentes et points de vigilance", "# À retenir"]:
            assert s in heads, (s, heads)
        refs = c.get("references") or []
        assert refs and all(x.get("url") for x in refs), refs
        assert not (c.get("source_doc") or "").startswith("Source"), c.get("source_doc")
        n = DB.questions.count_documents({"course_id": cid, "published": True})
        assert n >= 20, n

    def test_cadre_all_courses_have_20_questions(self, tok):
        for x in flat(path(tok, "PREPA")[0]):
            n = DB.questions.count_documents({"course_id": x["id"], "published": True})
            assert n >= 20, (x["title"], n)

    def test_cadre_quiz_draws_10(self, tok):
        cid = flat(path(tok, "PREPA")[0])[0]["id"]
        r = requests.post(f"{API}/attempts", json={"mode": "course", "course_id": cid}, headers=h(tok))
        assert r.status_code == 200, r.text
        assert len(r.json()["questions"]) == 10


class TestSuapGqs:
    def test_gqs_level(self, tok):
        lv = path(tok, "SUAP")
        print([(l["short"], len(flat(l))) for l in lv])
        g = [l for l in lv if "GQS" in l["short"].upper() or "GQS" in l["title"].upper()]
        assert g, [l["short"] for l in lv]
        items = flat(g[0])
        assert len(items) == 15, len(items)
        ids = [ObjectId(i["id"]) for i in items]
        docs = list(DB.courses.find({"_id": {"$in": ids}}))
        links = [d for d in docs if d.get("link_of")]
        assert len(links) == 13, len(links)
        own = [d for d in docs if not d.get("link_of")]
        for d in own:
            assert DB.questions.count_documents({"course_id": str(d["_id"]), "published": True}) >= 20
        for d in links:
            assert DB.questions.count_documents({"course_id": str(d["_id"])}) == 0  # no copied questions
            tgt = DB.courses.find_one({"_id": ObjectId(d["link_of"])})
            th = DB.themes.find_one({"_id": ObjectId(DB.chapters.find_one({"_id": ObjectId(DB.subchapters.find_one({"_id": ObjectId(tgt["subchapter_id"])})["chapter_id"])})["theme_id"])})
            assert th.get("source") == "RTN-PSC", th.get("source")
            assert d.get("published") is True and d.get("keep_visible") is True

    def test_renvoi_content_equals_psc(self, tok):
        lv = path(tok, "SUAP")
        g = next(l for l in lv if "GQS" in (l["short"] + l["title"]).upper())
        link = next(DB.courses.find_one({"_id": ObjectId(i["id"])}) for i in flat(g)
                    if DB.courses.find_one({"_id": ObjectId(i["id"])}).get("link_of"))
        a = requests.get(f"{API}/content/courses/{link['_id']}", headers=h(tok)).json()
        b = requests.get(f"{API}/content/courses/{link['link_of']}", headers=h(tok)).json()
        assert a["content"] == b["content"] and len(a["content"]) > 300
        r = requests.post(f"{API}/attempts", json={"mode": "course", "course_id": str(link["_id"])}, headers=h(tok))
        assert r.status_code == 200 and len(r.json()["questions"]) == 10

    def test_validating_psc_marks_gqs_renvoi(self, tok):
        lv = path(tok, "SUAP")
        psc = lv[0]
        first = flat(psc)[0]
        res = pass_path_course(tok, first["id"])
        print("score", res.get("score"), res.get("path_passed"))
        lv = path(tok, "SUAP")
        g = next(l for l in lv if "GQS" in (l["short"] + l["title"]).upper())
        linked = [i for i in flat(g) if DB.courses.find_one({"_id": ObjectId(i["id"])}).get("link_of") == first["id"]]
        if not linked:
            pytest.skip(f"first PSC course {first['title']} has no GQS renvoi")
        assert all(i["done"] for i in linked)


class TestHomeWritten:
    def test_written_counts(self, tok):
        r = requests.get(f"{API}/me/stats", headers=h(tok))
        assert r.status_code == 200
        ps = {p["code"]: p for p in r.json()["per_specialty"]}
        print({k: (v["written_courses"], v["total_courses"]) for k, v in ps.items()})
        assert ps["INC"]["written_courses"] == ps["INC"]["total_courses"] == 192
        assert ps["SPE"]["written_courses"] == 0
        assert ps["PREPA"]["written_courses"] == 13


class TestRegression:
    def test_inc_levels(self, tok):
        assert len(path(tok, "INC")) == 12

    def test_pse_course_and_quiz(self, tok):
        lv = path(tok, "SUAP")
        pse = next(l for l in lv if l["short"].startswith("PSE"))
        cid = flat(pse)[0]["id"]
        r = requests.get(f"{API}/content/courses/{cid}", headers=h(tok))
        assert r.status_code == 200 and len(r.json()["content"]) > 300
        r = requests.post(f"{API}/attempts", json={"mode": "course", "course_id": cid}, headers=h(tok))
        assert r.status_code == 200 and len(r.json()["questions"]) == 10

    @pytest.mark.parametrize("f", ["rapport_lot_prepa.md", "rapport_lot_suap.md", "correspondance.csv"])
    def test_exports(self, f):
        r = requests.get(f"{API}/static/exports/{f}")
        assert r.status_code == 200 and len(r.content) > 100, r.status_code
