# Iteration 15: retest of the 4 post-iter-14 fixes (description, source, length bias, refs_extra idempotence)
# and lot 3 JSP/JMP (JSP 20, ANIM 14, JSEC = PSC links), exports, exam themes, regression SUAP/INC/hearts
import os
import uuid
import random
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
SECTIONS = ["# Objectifs d'apprentissage", "# Apports de connaissances",
            "# Erreurs fréquentes et points de vigilance", "# À retenir"]


def h(tok):
    return {"Authorization": f"Bearer {tok}"}


def register():
    email = f"test_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!", "pseudo": "TEST_lot3",
                                                     "statut": "civil", "avatar": "shield-account"})
    assert r.status_code == 200, r.text
    return r.json()["token"]


def flat(level):
    return [c for ch in level["chapters"] for c in ch["courses"]]


def spec_id(code):
    return next(s["id"] for s in requests.get(f"{API}/content/specialties").json() if s.get("code") == code)


def run_attempt(tok, att, n_correct=None):
    """Answer correctly the first n_correct questions (all if None), the rest wrong."""
    a = DB.attempts.find_one({"_id": ObjectId(att["attempt_id"])})
    for i, q in enumerate(att["questions"]):
        stored = DB.questions.find_one({"_id": ObjectId(q["id"])})
        perm = a["perms"][q["id"]]
        good = [k for k, j in enumerate(perm) if stored["options"][j].get("correct")]
        bad = [k for k, j in enumerate(perm) if not stored["options"][j].get("correct")]
        sel = good if (n_correct is None or i < n_correct) else bad[:1]
        r = requests.post(f"{API}/attempts/{att['attempt_id']}/answer", json={"question_id": q["id"], "selected": sel}, headers=h(tok))
        assert r.status_code == 200, r.text
    r = requests.post(f"{API}/attempts/{att['attempt_id']}/finish", headers=h(tok))
    assert r.status_code == 200, r.text
    return r.json()


def longest_ratio(sources):
    tot = longest = 0
    for q in DB.questions.find({"source": {"$in": sources}, "published": True}):
        opts = q.get("options") or []
        corr = [o for o in opts if o.get("correct")]
        if len(corr) != 1:
            continue
        tot += 1
        lc = len(corr[0]["text"])
        if all(lc > len(o["text"]) for o in opts if not o.get("correct")):
            longest += 1
    return tot, longest / max(tot, 1)


@pytest.fixture(scope="module")
def tok():
    return register()


@pytest.fixture(scope="module")
def jsp_path(tok):
    r = requests.get(f"{API}/me/path", params={"category": "JSP"}, headers=h(tok))
    assert r.status_code == 200, r.text
    return r.json()["levels"]


# A: retest the 4 corrections after iteration 14
class TestIter14Fixes:
    def test_a1_cat_inc_description_empty(self):
        bad = [str(c["_id"]) for c in DB.courses.find({"source": {"$regex": "^CAT-(INC|JSP)"}, "ai_written": True}, {"description": 1})
               if (c.get("description") or "").strip()]
        assert not bad, bad[:5]

    def test_a1_api_description_empty(self):
        c = DB.courses.find_one({"source": "CAT-INC-GAZ", "ai_written": True})
        d = requests.get(f"{API}/content/courses/{c['_id']}").json()
        assert not (d.get("description") or "").strip(), d.get("description")

    def test_a2_source_doc_format(self):
        bad = []
        for c in DB.courses.find({"source": {"$regex": "^CAT-(INC|JSP)"}, "ai_written": True}, {"source_doc": 1}):
            s = c.get("source_doc") or ""
            if "Source" in s or not s.startswith("DGSCGC, "):
                bad.append((str(c["_id"]), s[:60]))
        assert not bad, bad[:5]

    def test_a3_inc_length_bias(self):
        srcs = [s for s in DB.courses.distinct("source", {"source": {"$regex": "^CAT-INC-"}})]
        tot, ratio = longest_ratio(srcs)
        print("INC single-answer", tot, "longest ratio", ratio)
        assert tot > 500 and ratio <= 0.15, (tot, ratio)

    def test_a4_psc_02pr03_refs_not_duplicated(self):
        c = DB.courses.find_one({"source": "RTN-PSC", "code": "02PR03", "link_of": {"$exists": False}})
        docs = [r["doc"] for r in c.get("references") or []]
        assert len(docs) == len(set(docs)), docs
        assert sum(1 for r in c["references"] if r["type"] == "Logigramme") == 1
        assert len(c.get("extra_pages") or []) >= 1 and c.get("content")

    def test_a4_gdo_str_pio_not_duplicated(self):
        cs = list(DB.courses.find({"source": "GDO-STR", "references.type": "PIO", "link_of": {"$exists": False}}))
        assert len(cs) == 9, len(cs)
        for c in cs:
            docs = [r["doc"] for r in c["references"]]
            assert len(docs) == len(set(docs)), (str(c["_id"]), docs)
            assert c.get("content")


# B: lot 3 JSP / JMP
class TestJspLot3:
    def test_jsp_levels(self, jsp_path):
        assert [lv["short"] for lv in jsp_path][:2] == ["JSP", "ANIM"]
        assert [len(flat(lv)) for lv in jsp_path][:2] == [20, 14]
        assert len(jsp_path) == 3 and len(flat(jsp_path[2])) > 0

    def test_jsp_locked_in_order(self, jsp_path):
        assert jsp_path[0]["unlocked"] is True and all(lv["unlocked"] is False for lv in jsp_path[1:])

    def test_jsec_are_links(self, jsp_path):
        for c in flat(jsp_path[2]):
            doc = DB.courses.find_one({"_id": ObjectId(c["id"])})
            assert doc.get("link_of"), c
            assert DB.questions.count_documents({"course_id": c["id"]}) == 0  # no copied QCM
            assert not doc.get("content")  # no copied text

    def test_jsp_courses_written(self, jsp_path):
        bad = []
        for lv in jsp_path[:2]:
            for c in flat(lv):
                d = requests.get(f"{API}/content/courses/{c['id']}").json()
                if d.get("status") != "ok" or not all(s in (d.get("content") or "") for s in SECTIONS) \
                        or not d.get("references") or not all(r.get("url") and r.get("type") for r in d["references"]) \
                        or (d.get("description") or "").strip():
                    bad.append((c["id"], d.get("status"), (d.get("description") or "")[:20]))
        assert not bad, bad[:5]

    def test_jsp_questions_20(self, jsp_path):
        counts = {c["id"]: DB.questions.count_documents({"course_id": c["id"], "published": True}) for lv in jsp_path[:2] for c in flat(lv)}
        low = {k: v for k, v in counts.items() if v < 20}
        print("JSP+ANIM total questions", sum(counts.values()))
        assert not low and len(counts) == 34, low

    def test_jsp_length_bias(self):
        tot, ratio = longest_ratio(["CAT-JSP-JSP", "CAT-JSP-ANIM"])
        print("JSP single-answer", tot, "longest ratio", ratio)
        assert ratio <= 0.15, (tot, ratio)

    def test_jsp_quiz_10_and_80pct(self, tok, jsp_path):
        cid = flat(jsp_path[0])[0]["id"]
        att = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": cid}, headers=h(tok)).json()
        assert len(att["questions"]) == 10, att
        res = run_attempt(tok, att, n_correct=7)  # 70% -> not validated
        lv = requests.get(f"{API}/me/path", params={"category": "JSP"}, headers=h(tok)).json()["levels"][0]
        assert next(c for c in flat(lv) if c["id"] == cid)["done"] is False, res
        att = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": cid}, headers=h(tok)).json()
        run_attempt(tok, att, n_correct=8)  # 80% -> validated
        lv = requests.get(f"{API}/me/path", params={"category": "JSP"}, headers=h(tok)).json()["levels"][0]
        assert next(c for c in flat(lv) if c["id"] == cid)["done"] is True

    def test_jsec_completed_via_suap(self, jsp_path):
        t2 = register()
        suap0 = flat(requests.get(f"{API}/me/path", params={"category": "SUAP"}, headers=h(t2)).json()["levels"][0])[0]["id"]
        target = DB.courses.find_one({"_id": ObjectId(suap0)}).get("link_of") or suap0
        link = next(c for c in flat(jsp_path[2]) if DB.courses.find_one({"_id": ObjectId(c["id"])})["link_of"] == target)
        att = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": suap0}, headers=h(t2)).json()
        run_attempt(t2, att)
        lv = requests.get(f"{API}/me/path", params={"category": "JSP"}, headers=h(t2)).json()["levels"][2]
        assert next(c for c in flat(lv) if c["id"] == link["id"])["done"] is True

    def test_exam_jsp_themes(self, tok):
        themes = requests.get(f"{API}/content/themes", params={"parent_id": spec_id("JSP")}).json()
        withq = [t for t in themes if (t.get("questions_count") or 0) >= 30]
        print([(t["title"], t.get("questions_count")) for t in themes])
        assert len(withq) >= 2
        r = requests.post(f"{API}/attempts", json={"mode": "exam", "theme_id": withq[0]["id"]}, headers=h(tok))
        assert r.status_code == 200 and len(r.json()["questions"]) == 30, r.text[:200]


# Downloads
class TestExports:
    @pytest.mark.parametrize("name", ["rapport_lot_jsp.md", "rapport_lot_inc.md"])
    def test_reports(self, name):
        r = requests.get(f"{API}/static/exports/{name}")
        assert r.status_code == 200 and len(r.text) > 100


# Regression
class TestRegression:
    def test_suap_path(self, tok):
        lv = requests.get(f"{API}/me/path", params={"category": "SUAP"}, headers=h(tok)).json()["levels"]
        assert [len(flat(l)) for l in lv] == [25, 117, 80, 15]

    def test_inc_path(self, tok):
        lv = requests.get(f"{API}/me/path", params={"category": "INC"}, headers=h(tok)).json()["levels"]
        assert [len(flat(l)) for l in lv] == [19, 15, 14, 21, 13, 29, 19, 25, 8, 11, 9, 9]

    def test_hearts(self, tok):
        r = requests.get(f"{API}/me/hearts", headers=h(tok))
        assert r.status_code == 200 and "hearts" in r.json(), r.text
