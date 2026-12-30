# Iteration 14: lot 2 Incendie (6 new INC themes), logigrammes PSC/PSE, PIO on GDO-STR, exports, merges, iter-13 fix retest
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
INC_COUNTS = [19, 15, 14, 21, 13, 29, 19, 25, 8, 11, 9, 9]
SECTIONS = ["# Objectifs d'apprentissage", "# Apports de connaissances",
            "# Erreurs fréquentes et points de vigilance", "# À retenir"]


def h(tok):
    return {"Authorization": f"Bearer {tok}"}


def register():
    email = f"test_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!", "pseudo": "TEST_lot2",
                                                     "statut": "civil", "avatar": "shield-account"})
    assert r.status_code == 200, r.text
    return r.json()["token"]


def flat(level):
    return [c for ch in level["chapters"] for c in ch["courses"]]


def spec_id(code):
    return next(s["id"] for s in requests.get(f"{API}/content/specialties").json() if s.get("code") == code)


def pass_attempt(tok, att):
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


@pytest.fixture(scope="module")
def tok():
    return register()


@pytest.fixture(scope="module")
def inc_path(tok):
    r = requests.get(f"{API}/me/path", params={"category": "INC"}, headers=h(tok))
    assert r.status_code == 200, r.text
    return r.json()["levels"]


# Lot 2: INC path 12 levels, new CAT-INC-* courses written
class TestIncLot2:
    def test_inc_path_12_levels(self, inc_path):
        assert [len(flat(lv)) for lv in inc_path] == INC_COUNTS

    def test_new_levels_locked_in_order(self, inc_path):
        assert all(lv.get("unlocked") is False for lv in inc_path[1:]), [lv.get("unlocked") for lv in inc_path]

    def test_new_inc_courses_written(self, inc_path):
        bad = []
        for lv in inc_path[6:]:
            for c in flat(lv):
                d = requests.get(f"{API}/content/courses/{c['id']}").json()
                if d.get("status") != "ok" or not all(s in (d.get("content") or "") for s in SECTIONS) \
                        or not d.get("references") or not all(r.get("url") for r in d["references"]):
                    bad.append((c["id"], d.get("status")))
        assert not bad, bad[:5]

    def test_new_inc_courses_20_questions(self, inc_path):
        ids = [c["id"] for lv in inc_path[6:] for c in flat(lv)]
        low = []
        for cid in ids:
            tgt = (DB.courses.find_one({"_id": ObjectId(cid)}) or {}).get("link_of") or cid
            n = DB.questions.count_documents({"course_id": tgt, "published": True})
            if n < 20:
                low.append((cid, n))
        assert not low, low[:5]

    def test_new_inc_sources(self, inc_path):
        srcs = {DB.courses.find_one({"_id": ObjectId(flat(lv)[0]["id"])})["source"] for lv in inc_path[6:]}
        assert all(s.startswith("CAT-INC-") for s in srcs), srcs

    def test_course_qcm_draws_10(self, tok, inc_path):
        cid = random.choice(flat(inc_path[7]))["id"]
        r = requests.post(f"{API}/attempts", json={"mode": "course", "course_id": cid}, headers=h(tok))
        assert r.status_code == 200, r.text
        assert len(r.json()["questions"]) == 10

    def test_absorbed_courses_hidden(self):
        bad = []
        for ab in DB.courses.find({"merged_into": {"$exists": True}}):
            keep = DB.courses.find_one({"_id": ObjectId(ab["link_of"])})
            if keep and keep.get("specialty_id") == ab.get("specialty_id") and ab.get("published"):
                bad.append(str(ab["_id"]))
        assert not bad, bad[:5]


# Logigrammes on existing PSC/PSE courses, PIO on GDO-STR
class TestRefsExtra:
    def test_psc_logigramme_and_extra_pages(self):
        c = DB.courses.find_one({"source": "RTN-PSC", "extra_pages.0": {"$exists": True}, "link_of": {"$exists": False}})
        assert c, "no RTN-PSC course with extra_pages"
        d = requests.get(f"{API}/content/courses/{c['_id']}").json()
        assert any(r["type"] == "Logigramme" for r in d["references"])
        assert d.get("extra_pages") and d.get("content")
        p = d["extra_pages"][0]
        r = requests.get(f"{API}/static/{p['dir']}/p-{p['page']:03d}.jpg")
        assert r.status_code == 200 and r.headers.get("content-type", "").startswith("image")

    def test_all_extra_pages_images_exist(self):
        missing = set()
        for c in DB.courses.find({"extra_pages.0": {"$exists": True}}, {"extra_pages": 1}):
            for p in c["extra_pages"]:
                if not os.path.exists(f"/app/backend/static/{p['dir']}/p-{p['page']:03d}.jpg"):
                    missing.add((p["dir"], p["page"]))
        assert not missing, sorted(missing)[:10]

    def test_pse_logigramme(self):
        assert DB.courses.count_documents({"source": "RTN-PSE", "references.type": "Logigramme"}) > 0

    def test_gdo_str_pio(self):
        c = DB.courses.find_one({"source": "GDO-STR", "references.type": "PIO"})
        assert c and c.get("content")


# Downloads
class TestExports:
    def test_correspondance_csv(self):
        r = requests.get(f"{API}/static/exports/correspondance.csv")
        assert r.status_code == 200
        text = r.content.decode("utf-8-sig")
        lines = [l for l in text.splitlines() if l.strip()]
        docs = {l.split(";")[0] for l in lines[1:]}  # one row per document x mapped course
        assert len(docs) == 140, len(docs)
        assert "État" in lines[0]
        assert any(w in text for w in ("lisible", "scanné", "inaccessible"))

    def test_rapport_lot_inc(self):
        r = requests.get(f"{API}/static/exports/rapport_lot_inc.md")
        assert r.status_code == 200 and len(r.text) > 100


# Retest iteration-13 fixes
class TestIter13Fixes:
    def test_exam_themes_counts(self):
        sid = spec_id("INC")
        themes = requests.get(f"{API}/content/themes", params={"parent_id": sid}).json()
        new = [t for t in themes if (t.get("source") or "").startswith("CAT-INC-")]
        withq = [t for t in themes if (t.get("questions_count") or 0) >= 5]
        assert len(withq) >= 12, [(t["title"], t.get("questions_count")) for t in themes]
        assert all("questions_count" in t for t in themes)

    def test_exam_on_new_inc_theme(self, tok):
        sid = spec_id("INC")
        themes = [t for t in requests.get(f"{API}/content/themes", params={"parent_id": sid}).json() if (t.get("questions_count") or 0) >= 5]
        r = requests.post(f"{API}/attempts", json={"mode": "exam", "theme_id": themes[-1]["id"]}, headers=h(tok))
        assert r.status_code == 200, r.text
        assert len(r.json()["questions"]) == 30

    def test_prepa_path_empty(self, tok):
        r = requests.get(f"{API}/me/path", params={"category": "PREPA"}, headers=h(tok))
        assert r.status_code == 200 and r.json()["levels"] == []

    def test_tree_linked_completed(self):
        t2 = register()
        jsp = requests.get(f"{API}/me/path", params={"category": "JSP"}, headers=h(t2)).json()["levels"][-1]  # iter15: JSEC (PSC links) is now the last JSP level
        lid = flat(jsp)[0]["id"]
        att = requests.post(f"{API}/attempts", json={"mode": "course", "course_id": lid}, headers=h(t2)).json()
        pass_attempt(t2, att)
        tree = requests.get(f"{API}/specialties/{spec_id('JSP')}/tree", headers=h(t2)).json()
        cs = [c for t in tree for ch in t["chapters"] for sc in ch["subchapters"] for c in sc["courses"]]
        jc = next(c for c in cs if c["id"] == lid)
        assert jc["completed"] is True and jc.get("link_of")
        assert "status" in jc


# Regression SUAP
class TestRegression:
    def test_suap_path(self, tok):
        lv = requests.get(f"{API}/me/path", params={"category": "SUAP"}, headers=h(tok)).json()["levels"]
        assert [len(flat(l)) for l in lv] == [25, 117, 80, 15]

    def test_hearts(self, tok):
        r = requests.get(f"{API}/me/hearts", headers=h(tok))
        assert r.status_code == 200, r.text
