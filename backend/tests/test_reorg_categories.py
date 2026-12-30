# Iteration 18: category reorganisation (SUAP / INC / JSP / SPE only), SR & FDF as SPE groups, EMP/DOC themes reclassed,
# progress kept (same ids), JSP renaming (no JMP), quick non-regression (SUAP GQS first, INC ETE first, quiz 10 q, exam SPE)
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
JMP_RE = re.compile(r"JMP|jeunes?\s+marins?[-\s]pompiers?", re.I)
URL_RE = re.compile(r"https?://\S+")


def h(tok):
    return {"Authorization": f"Bearer {tok}"}


def flat(level):
    return [c for ch in level["chapters"] for c in ch["courses"]]


def register():
    email = f"test_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!", "pseudo": "TEST_reorg",
                                                     "statut": "civil", "avatar": "shield-account"})
    assert r.status_code == 200, r.text
    CREATED.append(email)
    return r.json()["token"], email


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
def new_user():
    return register()[0]


class TestCategories:
    def test_specialties_list(self, new_user):
        r = requests.get(f"{API}/content/specialties", headers=h(new_user))
        assert r.status_code == 200, r.text
        codes = [s["code"] for s in r.json()]
        assert codes == ["SUAP", "INC", "JSP", "SPE"], codes

    def test_stats_per_specialty(self, new_user):
        st = requests.get(f"{API}/me/stats", headers=h(new_user)).json()
        ps = {p["code"]: (p["written_courses"], p["total_courses"]) for p in st["per_specialty"]}
        print(ps)
        assert set(ps) == {"SUAP", "INC", "JSP", "SPE"}, ps
        exp = {"SUAP": (252, 266), "INC": (192, 334), "JSP": (59, 59), "SPE": (63, 804)}
        for k, (w, t) in exp.items():
            assert abs(ps[k][0] - w) <= 3 and abs(ps[k][1] - t) <= 5, (k, ps[k])

    @pytest.mark.parametrize("cat", ["SR", "FDF", "EMP", "DOC"])
    def test_removed_categories_empty(self, new_user, cat):
        assert path(new_user, cat) == []


class TestSpePath:
    def test_groups_and_counts(self, new_user):
        lv = path(new_user, "SPE")
        info = [(l["short"], l["group"], len(flat(l)), l["unlocked"]) for l in lv]
        print(info)
        sr = [x for x in info if x[1] == "Secours routier"]
        fdf = [x for x in info if x[1] == "Feux de forêt"]
        assert [(x[0], x[2]) for x in sr] == [("SR", 26), ("VE", 12)], sr
        assert [(x[0], x[2]) for x in fdf] == [("FDF", 23)], fdf
        assert info[0][1] == "Secours routier" and info[len(sr)][1] == "Feux de forêt"

    def test_fdf_unlocked_for_new_user(self, new_user):
        lv = path(new_user, "SPE")
        fdf = next(l for l in lv if l["group"] == "Feux de forêt")
        assert fdf["unlocked"] is True and flat(fdf)[0]["unlocked"] is True
        ve = next(l for l in lv if l["short"] == "VE")
        assert ve["unlocked"] is False  # chain inside SR group

    def test_fdf_attempt_allowed_new_user(self, new_user):
        fdf = next(l for l in path(new_user, "SPE") if l["group"] == "Feux de forêt")
        r = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": flat(fdf)[0]["id"]}, headers=h(new_user))
        assert r.status_code == 200, r.text

    def test_validate_sr_course_in_spe_path(self):
        tok, _ = register()
        sr = next(l for l in path(tok, "SPE") if l["short"] == "SR")
        cid = flat(sr)[0]["id"]
        res = pass_path_course(tok, cid)
        assert res.get("score_percent", res.get("percent", 100)) >= 0
        sr = next(l for l in path(tok, "SPE") if l["short"] == "SR")
        items = flat(sr)
        assert items[0]["done"] is True and items[1]["unlocked"] is True

    def test_progress_kept_simulated_legacy(self):
        # simulates a progress stored before the reorganisation (path_progress keyed by course id, unchanged)
        tok, email = register()
        uid = str(DB.users.find_one({"email": email})["_id"])
        fdf_theme = DB.themes.find_one({"source": "GDO-FDF"})
        chs = [str(c["_id"]) for c in DB.chapters.find({"theme_id": str(fdf_theme["_id"]), "published": True})]
        scs = [str(s["_id"]) for s in DB.subchapters.find({"chapter_id": {"$in": chs}})]
        fdf = next(l for l in path(tok, "SPE") if l["short"] == "FDF")
        cid = flat(fdf)[0]["id"]
        assert DB.courses.find_one({"_id": ObjectId(cid)})["subchapter_id"] in scs
        DB.path_progress.insert_one({"user_id": uid, "course_id": cid, "validated": True, "best": 100, "TEST": True})
        fdf = next(l for l in path(tok, "SPE") if l["short"] == "FDF")
        assert flat(fdf)[0]["done"] is True


class TestJsp:
    def test_jsp_titles(self, new_user):
        sp = next(s for s in requests.get(f"{API}/content/specialties", headers=h(new_user)).json() if s["code"] == "JSP")
        assert sp.get("title", sp.get("name")) == "JSP", sp
        titles = [t["title"] for t in DB.themes.find({"specialty_id": str(DB.specialties.find_one({"code": "JSP"})["_id"])})]
        assert "Animateurs JSP" in titles, titles
        for t in DB.themes.find({"specialty_id": str(DB.specialties.find_one({"code": "JSP"})["_id"])}):
            assert not JMP_RE.search((t.get("title") or "") + " " + (t.get("description") or "")), t["title"]
        s = DB.specialties.find_one({"code": "JSP"})
        assert not JMP_RE.search((s.get("description") or "") + (s.get("name") or "") + (s.get("title") or "")), s

    def test_no_jmp_in_jsp_courses(self):
        sid = str(DB.specialties.find_one({"code": "JSP"})["_id"])
        tids = [str(t["_id"]) for t in DB.themes.find({"specialty_id": sid})]
        chs = [str(c["_id"]) for c in DB.chapters.find({"theme_id": {"$in": tids}})]
        scs = [str(s["_id"]) for s in DB.subchapters.find({"chapter_id": {"$in": chs}})]
        hits = []
        for c in DB.courses.find({"subchapter_id": {"$in": scs}, "published": True}):
            txt = " ".join([c.get("title") or "", c.get("description") or "", c.get("content") or "", c.get("source_doc") or ""]
                           + [r.get("title") or "" for r in (c.get("references") or [])])
            txt = URL_RE.sub("", txt)
            if JMP_RE.search(txt):
                hits.append((str(c["_id"]), JMP_RE.search(txt).group(0)))
            for q in DB.questions.find({"course_id": str(c["_id"]), "published": True}):
                qt = " ".join([q.get("prompt") or "", q.get("explanation") or ""]
                              + [o.get("text") or "" for o in q.get("options") or []])
                if JMP_RE.search(qt):
                    hits.append(("Q" + str(q["_id"]), JMP_RE.search(qt).group(0)))
        # also chapters / subchapters titles
        for c in list(DB.chapters.find({"_id": {"$in": [ObjectId(x) for x in chs]}})) + list(DB.subchapters.find({"_id": {"$in": [ObjectId(x) for x in scs]}})):
            if JMP_RE.search(c.get("title") or ""):
                hits.append(("CH" + str(c["_id"]), c["title"]))
        assert not hits, hits[:20]


class TestRegression:
    def test_suap_gqs_first(self, new_user):
        assert path(new_user, "SUAP")[0]["short"] == "GQS"

    def test_inc_first_ete(self, new_user):
        lv = path(new_user, "INC")
        print([l["short"] for l in lv])
        assert lv[0]["short"] == "ETE"

    def test_course_quiz_10(self, new_user):
        r = requests.post(f"{API}/attempts", json={"mode": "course", "course_id": "6b199e48ad35bd9b0597082e"}, headers=h(new_user))
        assert r.status_code == 200, r.text
        assert len(r.json()["questions"]) == 10

    def test_exam_spe_theme(self, new_user):
        th = next(t for t in DB.themes.find({"source": "GDO-SR"}))
        r = requests.post(f"{API}/attempts", json={"mode": "exam", "theme_id": str(th["_id"])}, headers=h(new_user))
        assert r.status_code == 200, r.text
        assert len(r.json()["questions"]) > 0
