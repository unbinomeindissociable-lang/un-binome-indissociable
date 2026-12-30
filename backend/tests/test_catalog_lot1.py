# Iteration 13: full DGSCGC catalogue lot 1 — 9 categories, CAT-* themes, a_completer courses, references, linked courses
import os
import uuid
import pytest
import requests
from bson import ObjectId
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv("/app/frontend/.env")
load_dotenv("/app/backend/.env")
API = os.environ["EXPO_PUBLIC_BACKEND_URL"].rstrip("/") + "/api"
DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
ORDER = ["SUAP", "INC", "JSP", "PREPA", "SR", "FDF", "SPE", "EMP", "DOC"]
THEME_COUNTS = {"SPE": 15, "EMP": 13, "DOC": 4, "JSP": 3, "PREPA": 3}
OLD_PATHS = {"SUAP": [25, 117, 80, 15], "INC": [19, 15, 14, 21, 13, 29], "SR": [26], "FDF": [23]}


def h(tok):
    return {"Authorization": f"Bearer {tok}"}


def register():
    email = f"test_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!", "pseudo": "TEST_cat",
                                                     "statut": "civil", "avatar": "shield-account"})
    assert r.status_code == 200, r.text
    return r.json()["token"]


def flat(level):
    return [c for ch in level["chapters"] for c in ch["courses"]]


def specs():
    r = requests.get(f"{API}/content/specialties")
    assert r.status_code == 200
    return r.json()


def spec_id(code):
    return next(s["id"] for s in specs() if s.get("code") == code)


def pass_attempt(tok, att):
    """Answer every question correctly using stored options and perms."""
    a = DB.attempts.find_one({"_id": ObjectId(att["attempt_id"])})
    for q in att["questions"]:
        stored = DB.questions.find_one({"_id": ObjectId(q["id"])})
        perm = a["perms"][q["id"]]
        sel = [i for i, j in enumerate(perm) if stored["options"][j].get("correct")]
        r = requests.post(f"{API}/attempts/{att['attempt_id']}/answer", json={"question_id": q["id"], "selected": sel}, headers=h(tok))
        assert r.status_code == 200, r.text
    r = requests.post(f"{API}/attempts/{att['attempt_id']}/finish", headers=h(tok))
    assert r.status_code == 200, r.text
    return r.json()


# Categories
class TestCategories:
    def test_nine_specialties_in_order(self):
        codes = [s.get("code") for s in specs()]
        assert codes == ORDER, codes

    def test_new_specialty_titles(self):
        t = {s["code"]: s["title"] for s in specs()}
        assert t["JSP"] == "JSP / JMP" and t["SPE"] == "SPÉCIALITÉS" and t["DOC"] == "DOCTRINE ET RÉFÉRENCES"


# Catalogue themes and a_completer courses
class TestCatalogThemes:
    @pytest.mark.parametrize("cat,n", list(THEME_COUNTS.items()))
    def test_theme_counts(self, cat, n):
        sid = spec_id(cat)
        r = requests.get(f"{API}/content/themes", params={"parent_id": sid})
        assert r.status_code == 200
        th = r.json()
        assert len(th) == n, [t["title"] for t in th]
        srcs = [t.get("source") for t in th]
        assert all(s and s.startswith(f"CAT-{cat}-") for s in srcs), srcs

    def test_spe_course_todo_with_references(self):
        tree = requests.get(f"{API}/specialties/{spec_id('SPE')}/tree").json()
        cid = tree[0]["chapters"][0]["subchapters"][0]["courses"][0]["id"]
        c = requests.get(f"{API}/content/courses/{cid}").json()
        assert c.get("status") == "a_completer"
        assert "level" in c
        refs = c.get("references") or []
        assert refs, "no references"
        assert set(refs[0].keys()) >= {"doc", "title", "type", "url", "status", "pages"}
        assert refs[0]["url"].startswith("http")
        assert c.get("breadcrumb") and len(c["breadcrumb"]) == 4

    def test_sample_course_from_review(self):
        r = requests.get(f"{API}/content/courses/6b351893a94d60a3f75ed89f")
        assert r.status_code == 200
        assert r.json().get("status") == "a_completer"

    def test_no_duplicate_catalog_themes(self):
        dup = list(DB.themes.aggregate([{"$match": {"source": {"$regex": "^CAT-"}}},
                                        {"$group": {"_id": "$source", "n": {"$sum": 1}}}, {"$match": {"n": {"$gt": 1}}}]))
        assert not dup, dup

    def test_course_mode_on_todo_course_rejected(self):
        tok = register()
        r = requests.post(f"{API}/attempts", json={"mode": "course", "course_id": "6b351893a94d60a3f75ed89f"}, headers=h(tok))
        assert r.status_code == 400, r.text


# Paths: new categories empty, old ones unchanged, locks
class TestPaths:
    @pytest.fixture(scope="class")
    def tok(self):
        return register()

    @pytest.mark.parametrize("cat", ["SPE", "EMP", "DOC", "PREPA"])
    def test_empty_paths(self, tok, cat):
        r = requests.get(f"{API}/me/path", params={"category": cat}, headers=h(tok))
        assert r.status_code == 200
        assert r.json()["levels"] == []

    @pytest.mark.parametrize("cat", list(OLD_PATHS))
    def test_old_paths_unchanged(self, tok, cat):
        lv = requests.get(f"{API}/me/path", params={"category": cat}, headers=h(tok)).json()["levels"]
        assert [len(flat(x)) for x in lv] == OLD_PATHS[cat], [(x["short"], len(flat(x))) for x in lv]

    def test_jsp_path_has_psc_level(self, tok):
        lv = requests.get(f"{API}/me/path", params={"category": "JSP"}, headers=h(tok)).json()["levels"]
        assert len(lv) == 1 and lv[0]["short"] == "PSC"
        assert len(flat(lv[0])) == 25

    def test_order_lock_403(self, tok):
        lv = requests.get(f"{API}/me/path", params={"category": "SUAP"}, headers=h(tok)).json()["levels"]
        second = flat(lv[0])[1]["id"]
        r = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": second}, headers=h(tok))
        assert r.status_code == 403
        r = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": flat(lv[1])[0]["id"]}, headers=h(tok))
        assert r.status_code == 403


# Linked courses: content, course QCM, shared progress both ways
class TestLinkedCourses:
    @pytest.fixture(scope="class")
    def ctx(self):
        tok = register()
        jsp = requests.get(f"{API}/me/path", params={"category": "JSP"}, headers=h(tok)).json()["levels"][0]
        suap = requests.get(f"{API}/me/path", params={"category": "SUAP"}, headers=h(tok)).json()["levels"][0]
        return {"tok": tok, "jsp": flat(jsp), "suap": flat(suap)}

    def test_link_content_resolves_target(self, ctx):
        lid = ctx["jsp"][0]["id"]
        c = requests.get(f"{API}/content/courses/{lid}").json()
        assert c["id"] == lid
        assert c["link_of"] == ctx["suap"][0]["id"]
        tgt = requests.get(f"{API}/content/courses/{c['link_of']}").json()
        assert c["content"] == tgt["content"] and c["content"]
        assert c["title"] == tgt["title"]

    def test_questions_list_on_link_returns_target_questions(self, ctx):
        lid, tid = ctx["jsp"][0]["id"], ctx["suap"][0]["id"]
        a = requests.get(f"{API}/content/questions", params={"parent_id": lid}).json()
        b = requests.get(f"{API}/content/questions", params={"parent_id": tid}).json()
        assert a and [q["id"] for q in a] == [q["id"] for q in b]

    def test_course_mode_on_link_uses_target_questions(self, ctx):
        lid, tid = ctx["jsp"][0]["id"], ctx["suap"][0]["id"]
        r = requests.post(f"{API}/attempts", json={"mode": "course", "course_id": lid}, headers=h(ctx["tok"]))
        assert r.status_code == 200, r.text
        qids = [ObjectId(q["id"]) for q in r.json()["questions"]]
        assert qids
        assert {q["course_id"] for q in DB.questions.find({"_id": {"$in": qids}})} == {tid}

    def test_validate_suap_marks_jsp_done(self, ctx):
        tok = ctx["tok"]
        att = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": ctx["suap"][0]["id"]}, headers=h(tok)).json()
        pass_attempt(tok, att)
        jsp = flat(requests.get(f"{API}/me/path", params={"category": "JSP"}, headers=h(tok)).json()["levels"][0])
        assert jsp[0]["done"] is True
        assert jsp[1]["unlocked"] is True and jsp[1]["done"] is False

    def test_path_on_jsp_link_records_target(self, ctx):
        tok = ctx["tok"]
        lid, tid = ctx["jsp"][1]["id"], ctx["suap"][1]["id"]
        r = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": lid}, headers=h(tok))
        assert r.status_code == 200, r.text
        att = r.json()
        qids = [ObjectId(q["id"]) for q in att["questions"]]
        assert {q["course_id"] for q in DB.questions.find({"_id": {"$in": qids}})} == {tid}
        pass_attempt(tok, att)
        suap = flat(requests.get(f"{API}/me/path", params={"category": "SUAP"}, headers=h(tok)).json()["levels"][0])
        assert suap[1]["done"] is True
        jsp = flat(requests.get(f"{API}/me/path", params={"category": "JSP"}, headers=h(tok)).json()["levels"][0])
        assert jsp[1]["done"] is True

    def test_jsp_link_locked_third(self, ctx):
        r = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": ctx["jsp"][3]["id"]}, headers=h(ctx["tok"]))
        assert r.status_code == 403

    def test_tree_marks_linked_course_completed(self, ctx):
        # course screen 'completed' in Cours tab should follow the target (validated once = everywhere)
        tok = ctx["tok"]
        sid = spec_id("JSP")
        tree = requests.get(f"{API}/specialties/{sid}/tree", headers=h(tok)).json()
        stree = requests.get(f"{API}/specialties/{spec_id('SUAP')}/tree", headers=h(tok)).json()
        jc = [t for t in tree if "PSC" in t["title"]][0]["chapters"][0]["subchapters"][0]["courses"][0]
        sc = [t for t in stree if "PSC" in t["title"]][0]["chapters"][0]["subchapters"][0]["courses"][0]
        assert jc["completed"] == sc["completed"]
