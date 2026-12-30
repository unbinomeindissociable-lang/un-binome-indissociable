# Iteration 19: lot 6 Feux de forêt (CAT-FDF-NIV/AER/DIH/RDV) inside SPE — path order/locks, written courses,
# renvois to GDO-FDF, (à vérifier) figures, written counters, exports, quick non-regression SUAP/INC/JSP
import os
import re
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
CREATED = []
SECTIONS = ["# Objectifs d'apprentissage", "# Apports de connaissances",
            "# Erreurs fréquentes et points de vigilance", "# À retenir"]
FDF_ORDER = ["FDF", "FDF 1", "FDF 2", "FDF 3", "FDF 4", "FDF 5"]


def h(tok):
    return {"Authorization": f"Bearer {tok}"}


def flat(level):
    return [c for ch in level["chapters"] for c in ch["courses"]]


def register():
    email = f"test_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!", "pseudo": "TEST_lot6",
                                                     "statut": "civil", "avatar": "shield-account"})
    assert r.status_code == 200, r.text
    CREATED.append(email)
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


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    yield
    for email in CREATED:
        u = DB.users.find_one({"email": email})
        if u:
            uid = str(u["_id"])
            for coll in ("attempts", "path_progress", "path_levels"):
                DB[coll].delete_many({"user_id": uid})
            DB.users.delete_one({"_id": u["_id"]})


@pytest.fixture(scope="module")
def tok():
    return register()


@pytest.fixture(scope="module")
def written_course():
    return DB.courses.find_one({"source": "CAT-FDF-AER", "status": "ok", "link_of": {"$exists": False}, "published": True})


@pytest.fixture(scope="module")
def link_course():
    return DB.courses.find_one({"source": {"$regex": "^CAT-FDF"}, "link_of": {"$exists": True}, "published": True})


class TestSpePath:
    def test_order_groups_and_locks(self, tok):
        lv = path(tok, "SPE")
        shorts = [l["short"] for l in lv]
        groups = [l["group"] for l in lv]
        print(list(zip(shorts, groups, [l["unlocked"] for l in lv], [len(flat(l)) for l in lv])))
        assert shorts[:2] == ["SR", "VE"] and groups[:2] == ["Secours routier"] * 2
        fdf = [l for l in lv if l["group"] == "Feux de forêt"]
        assert [l["short"] for l in fdf] == ["FDF", "FDF 1-5", "AER", "DIH", "RDV"], [l["short"] for l in fdf]
        assert len(flat(fdf[0])) == 23 and fdf[0]["unlocked"] is True
        assert all(not l["unlocked"] for l in fdf[1:])
        assert lv[0]["unlocked"] is True and lv[1]["unlocked"] is False

    def test_locked_fdf1_attempt_403(self, tok):
        fdf1 = next(l for l in path(tok, "SPE") if l["short"] == "FDF 1-5")
        r = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": flat(fdf1)[0]["id"]}, headers=h(tok))
        assert r.status_code == 403, r.text

    def test_renvois_deduped_in_fdf_levels(self, tok):
        lv = [l for l in path(tok, "SPE") if l["group"] == "Feux de forêt"]
        for l in lv:
            ids = [c["id"] for c in flat(l)]
            assert len(ids) == len(set(ids))
        print({l["short"]: len(flat(l)) for l in lv})


class TestWrittenCourse:
    def test_course_content(self, written_course):
        r = requests.get(f"{API}/content/courses/{written_course['_id']}")
        assert r.status_code == 200
        c = r.json()
        assert c["status"] == "ok"
        for s in SECTIONS:
            assert s in c["content"], s
        assert not c.get("description")
        assert c.get("source_doc") and not c["source_doc"].startswith("Source")
        assert c["references"] and all(x.get("url") and x.get("type") for x in c["references"])

    def test_questions_and_quiz(self, tok, written_course):
        qs = requests.get(f"{API}/content/questions", params={"parent_id": str(written_course["_id"])}).json()
        assert len(qs) >= 20
        r = requests.post(f"{API}/attempts", json={"mode": "course", "course_id": str(written_course["_id"])}, headers=h(tok))
        assert r.status_code == 200, r.text
        assert len(r.json()["questions"]) == 10


class TestRenvoi:
    def test_link_shows_target(self, link_course):
        r = requests.get(f"{API}/content/courses/{link_course['_id']}")
        assert r.status_code == 200
        c = r.json()
        tgt = DB.courses.find_one({"_id": ObjectId(link_course["link_of"])})
        assert tgt["source"] == "GDO-FDF"
        assert c["link_of"] == str(tgt["_id"]) and c["content"] == tgt.get("content") and c["id"] == str(link_course["_id"])
        assert DB.questions.count_documents({"course_id": str(link_course["_id"])}) == 0
        qs = requests.get(f"{API}/content/questions", params={"parent_id": str(link_course["_id"])}).json()
        tq = {str(q["_id"]) for q in DB.questions.find({"course_id": str(tgt["_id"]), "published": True}, {"_id": 1})}
        assert qs and {q["id"] for q in qs} == tq

    def test_validate_target_marks_link_done(self):
        t = register()
        lv = path(t, "SPE")
        gdo = next(l for l in lv if l["short"] == "FDF")
        targets = {c["link_of"]: str(c["_id"]) for c in DB.courses.find({"source": {"$regex": "^CAT-FDF"}, "link_of": {"$exists": True}})}
        gdo_ids = [c["id"] for c in flat(gdo)]
        idx = min(gdo_ids.index(x) for x in targets if x in gdo_ids)
        assert idx <= 8, idx
        for cid in gdo_ids[:idx + 1]:
            assert pass_path_course(t, cid).get("passed", True) is not False
        tgt = gdo_ids[idx]
        lv = path(t, "SPE")
        assert next(c for c in flat(next(l for l in lv if l["short"] == "FDF")) if c["id"] == tgt)["done"]
        found = [c for l in lv if l["group"] == "Feux de forêt" for c in flat(l) if c["id"] == targets[tgt]]
        assert found and found[0]["done"] is True


class TestAVerifier:
    def test_marked_in_content(self):
        cs = list(DB.courses.find({"source": {"$regex": "^CAT-FDF"}, "a_verifier": {"$exists": True, "$ne": []}}))
        assert len(cs) == 8
        for c in cs:
            api_c = requests.get(f"{API}/content/courses/{c['_id']}").json()
            norm = re.sub(r"(?<=\d)[ \u202f\u00a0](?=\d{3})", "", api_c["content"]).replace(",", ".")
            for fig in c["a_verifier"]:  # a_verifier stores normalised figures ("10000 litres" for "10 000 litres")
                assert re.search(re.escape(fig) + r"\)?\*{0,2} ?\(à vérifier\)", norm), (c["code"], fig)


class TestCountersExports:
    def test_spe_written(self, tok):
        st = requests.get(f"{API}/me/stats", headers=h(tok)).json()
        ps = {p["code"]: (p["written_courses"], p["total_courses"]) for p in st["per_specialty"]}
        print(ps)
        # 159 own/expected + 7 in-category renvois to GDO-FDF counted as written by written_counts() = 166
        assert ps["SPE"][0] in (159, 166) and abs(ps["SPE"][1] - 804) <= 5
        assert DB.courses.count_documents({"source": "GDO-FDF", "published": True}) == 23

    @pytest.mark.parametrize("f", ["rapport_lot_fdf.md", "correspondance.csv"])
    def test_exports(self, f):
        r = requests.get(f"{API}/static/exports/{f}")
        assert r.status_code == 200 and len(r.content) > 200
        if f.endswith(".csv"):
            assert "FDF" in r.text


class TestNonRegression:
    def test_suap_inc_jsp(self, tok):
        assert path(tok, "SUAP")[0]["short"] == "GQS"
        assert path(tok, "INC")[0]["short"] == "ETE"
        assert len(path(tok, "JSP")) == 3
