# Iteration 17: GQS-first SUAP order (new vs legacy users), lot 5 SR VEA theme (10 own + 4 renvois INC-ELEC),
# lot 4 fixes (library tree status of links, written counter refresh after admin PUT), exports, quick non-regression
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
ADMIN = ("admin@binome-indissociable.fr", "Binome-87IOw5xSBmaX0lI")
SUAP_ORDER = ["GQS", "PSC 1", "PSE 1", "PSE 2", "SSUAP"]
CREATED = []  # emails of TEST users created by this module, deleted at teardown


def h(tok):
    return {"Authorization": f"Bearer {tok}"}


def flat(level):
    return [c for ch in level["chapters"] for c in ch["courses"]]


def register():
    email = f"test_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!", "pseudo": "TEST_lot5",
                                                     "statut": "civil", "avatar": "shield-account"})
    assert r.status_code == 200, r.text
    CREATED.append(email)
    return r.json()["token"], email


def path(tok, cat):
    r = requests.get(f"{API}/me/path", params={"category": cat}, headers=h(tok))
    assert r.status_code == 200, r.text
    return r.json()["levels"]


def by_short(levels, short):
    return next(l for l in levels if l["short"] == short)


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


@pytest.fixture(scope="module")
def admin_tok():
    r = requests.post(f"{API}/auth/login", json={"email": ADMIN[0], "password": ADMIN[1]})
    assert r.status_code == 200, r.text
    return r.json()["token"]


class TestGqsFirst:
    def test_migration_meta(self):
        m = DB.meta.find_one({"_id": "gqs_first"})
        assert m and m["users"] == 43, m
        assert DB.users.count_documents({"suap_legacy": True}) == 43

    def test_new_user_order_and_locks(self, new_user):
        lv = path(new_user, "SUAP")
        assert [l["short"] for l in lv] == SUAP_ORDER, [l["short"] for l in lv]
        assert lv[0]["unlocked"] is True
        assert all(l["unlocked"] is False for l in lv[1:]), [(l["short"], l["unlocked"]) for l in lv]
        assert flat(lv[0])[0]["unlocked"] is True

    def test_new_user_psc_attempt_refused(self, new_user):
        psc = by_short(path(new_user, "SUAP"), "PSC 1")
        r = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": flat(psc)[0]["id"]}, headers=h(new_user))
        assert r.status_code == 403, r.text
        r = requests.post(f"{API}/attempts", json={"mode": "path_exam", "theme_id": psc["theme_id"]}, headers=h(new_user))
        assert r.status_code == 403, r.text

    def test_new_user_not_legacy(self, new_user):
        me = requests.get(f"{API}/auth/me", headers=h(new_user))
        u = DB.users.find_one({"pseudo": "TEST_lot5", "suap_legacy": True})
        assert u is None

    def test_legacy_admin(self, admin_tok):
        lv = path(admin_tok, "SUAP")
        assert [l["short"] for l in lv] == SUAP_ORDER
        gqs, psc = lv[0], lv[1]
        assert gqs["unlocked"] and psc["unlocked"], (gqs["unlocked"], psc["unlocked"])
        # levels after PSC follow the usual rule: unlocked only if PSC validated
        assert lv[2]["unlocked"] == psc["validated"]

    def test_legacy_simulated_on_test_user(self):
        tok, email = register()
        DB.users.update_one({"email": email}, {"$set": {"suap_legacy": True}})
        lv = path(tok, "SUAP")
        assert lv[0]["unlocked"] and not lv[0]["validated"]
        assert lv[1]["unlocked"] is True and flat(lv[1])[0]["unlocked"] is True
        assert lv[2]["unlocked"] is False and lv[3]["unlocked"] is False
        r = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": flat(lv[1])[0]["id"]}, headers=h(tok))
        assert r.status_code == 200, r.text
        # GQS stays accessible too
        r = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": flat(lv[0])[0]["id"]}, headers=h(tok))
        assert r.status_code == 200, r.text
        # legacy flag only matters for SUAP: INC path still starts locked after level 1
        inc = path(tok, "INC")
        assert inc[0]["unlocked"] and not inc[1]["unlocked"]


class TestSrVea:
    def test_sr_levels(self, new_user):
        lv = path(new_user, "SR")
        assert [(l["short"], len(flat(l))) for l in lv] == [("SR", 26), ("VE", 14)], [(l["short"], len(flat(l))) for l in lv]
        assert "énergies alternatives" in lv[1]["title"]

    def test_vea_own_courses(self, new_user):
        items = flat(path(new_user, "SR")[1])
        own = [i for i in items if not DB.courses.find_one({"_id": ObjectId(i["id"])}).get("link_of")]
        assert len(own) == 10
        for i in own:
            c = requests.get(f"{API}/content/courses/{i['id']}", headers=h(new_user)).json()
            assert c.get("status") == "ok", (i["title"], c.get("status"))
            heads = [l for l in (c.get("content") or "").splitlines() if l.startswith("# ")]
            for s in ["# Objectifs d'apprentissage", "# Apports de connaissances",
                      "# Erreurs fréquentes et points de vigilance", "# À retenir"]:
                assert s in heads, (i["title"], s, heads)
            refs = c.get("references") or []
            assert refs and all(x.get("url") for x in refs), (i["title"], refs)
            assert c.get("source_doc") and not c["source_doc"].lower().startswith("source"), c.get("source_doc")
            assert DB.questions.count_documents({"course_id": i["id"], "published": True}) >= 20

    def test_vea_quiz_draws_10(self, new_user):
        own = next(i for i in flat(path(new_user, "SR")[1]) if not DB.courses.find_one({"_id": ObjectId(i["id"])}).get("link_of"))
        r = requests.post(f"{API}/attempts", json={"mode": "course", "course_id": own["id"]}, headers=h(new_user))
        assert r.status_code == 200, r.text
        assert len(r.json()["questions"]) == 10

    def test_vea_renvois(self, new_user):
        items = flat(path(new_user, "SR")[1])
        links = [(i, DB.courses.find_one({"_id": ObjectId(i["id"])})) for i in items]
        links = [(i, d) for i, d in links if d.get("link_of")]
        assert len(links) == 4
        for i, d in links:
            tgt = DB.courses.find_one({"_id": ObjectId(d["link_of"])})
            assert tgt["source"] == "CAT-INC-ELEC" and tgt.get("status") == "ok", (tgt.get("source"), tgt.get("status"))
            c = requests.get(f"{API}/content/courses/{i['id']}", headers=h(new_user)).json()
            assert c["link_of"] == d["link_of"] and c["content"] == tgt["content"]
            assert DB.questions.count_documents({"course_id": i["id"]}) == 0  # no copied QCM

    def test_validate_inc_elec_marks_sr_renvoi(self):
        tok, email = register()
        uid = str(DB.users.find_one({"email": email})["_id"])
        items = flat(path(tok, "SR")[1])
        link = next(DB.courses.find_one({"_id": ObjectId(i["id"])}) for i in items
                    if DB.courses.find_one({"_id": ObjectId(i["id"])}).get("link_of"))
        tgt = link["link_of"]
        # INC-ELEC course is not reachable in INC path for a fresh user; record via renvoi path attempt is locked too.
        # Use course mode on target then check path flag? path progress only comes from path mode -> validate via INC level
        inc = path(tok, "INC")
        lv = next((l for l in inc if any(c["id"] == tgt for c in flat(l))), None)
        assert lv is not None, "INC-ELEC target not in INC path"
        # simulate validation of the INC-ELEC target (path progress is stored on the target course id)
        DB.path_progress.insert_one({"user_id": uid, "course_id": tgt, "validated": True, "best": 100, "TEST": True})
        items = flat(path(tok, "SR")[1])
        assert next(i for i in items if i["id"] == str(link["_id"]))["done"] is True
        tl = by_short(path(tok, "INC"), lv["short"])
        assert next(c for c in flat(tl) if c["id"] == tgt)["done"] is True

    def test_scond_hidden(self, new_user):
        lv = path(new_user, "SR")
        assert not any("Conduite" in (l["title"] or "") for l in lv)


class TestLot4Fixes:
    def test_tree_gqs_links_ok(self, admin_tok):
        spec = DB.specialties.find_one({"code": "SUAP"})
        tree = requests.get(f"{API}/specialties/{spec['_id']}/tree").json()
        gqs = next(t for t in tree if "Gestes" in t["title"])
        cs = [c for ch in gqs["chapters"] for s in ch.get("subchapters", []) for c in s.get("courses", [])]
        assert len(cs) >= 15, len(cs)
        bad = [c["title"] for c in cs if c.get("status") == "a_completer"]
        assert not bad, bad

    def test_tree_vea_links_target_status(self):
        spec = DB.specialties.find_one({"code": "SR"})
        tree = requests.get(f"{API}/specialties/{spec['_id']}/tree").json()
        vea = next(t for t in tree if "alternatives" in t["title"])
        cs = [c for ch in vea["chapters"] for s in ch.get("subchapters", []) for c in s.get("courses", [])]
        bad = [c["title"] for c in cs if c.get("status") == "a_completer"]
        assert not bad, bad

    def test_written_counter_refresh_after_admin_put(self, admin_tok):
        spec = DB.specialties.find_one({"code": "SR"})
        sid = str(spec["_id"])

        def written():
            st = requests.get(f"{API}/me/stats", headers=h(admin_tok)).json()
            return next(p for p in st["per_specialty"] if p["code"] == "SR")
        before = written()
        assert (before["written_courses"], before["total_courses"]) == (40, 68), before
        c = DB.courses.find_one({"specialty_id": sid, "source": "CAT-SR-VEA", "status": "ok", "link_of": {"$exists": False}})
        cid = str(c["_id"])
        orig = {k: c.get(k) for k in ["title", "description", "content", "source_doc", "order", "published", "updated_at"]}
        body = {"title": orig["title"], "description": orig["description"] or "", "content": "TEST_short",
                "source_doc": orig["source_doc"], "order": orig["order"] or 0, "published": orig["published"]}
        try:
            r = requests.put(f"{API}/admin/content/courses/{cid}", json=body, headers=h(admin_tok))
            assert r.status_code == 200, r.text
            assert written()["written_courses"] == 39
        finally:
            body["content"] = orig["content"]
            r = requests.put(f"{API}/admin/content/courses/{cid}", json=body, headers=h(admin_tok))
            assert r.status_code == 200
            upd = {"updated_at": orig["updated_at"]} if orig["updated_at"] else {}
            unset = {} if orig["updated_at"] else {"updated_at": ""}
            DB.courses.update_one({"_id": c["_id"]}, {**({"$set": upd} if upd else {}), **({"$unset": unset} if unset else {})})
        assert DB.courses.find_one({"_id": c["_id"]})["content"] == orig["content"]
        assert written()["written_courses"] == 40


class TestExportsAndRegression:
    @pytest.mark.parametrize("f", ["rapport_lot_sr.md", "correspondance.csv"])
    def test_exports(self, f):
        r = requests.get(f"{API}/static/exports/{f}")
        assert r.status_code == 200 and len(r.content) > 100

    def test_inc_path_12_levels(self, new_user):
        assert len(path(new_user, "INC")) == 12

    def test_pse_course_and_quiz(self, new_user):
        pse = by_short(path(new_user, "SUAP"), "PSE 1")
        cid = flat(pse)[0]["id"]
        c = requests.get(f"{API}/content/courses/{cid}", headers=h(new_user))
        assert c.status_code == 200 and len(c.json().get("content") or "") > 300
        r = requests.post(f"{API}/attempts", json={"mode": "course", "course_id": cid}, headers=h(new_user))
        assert r.status_code == 200 and len(r.json()["questions"]) == 10
