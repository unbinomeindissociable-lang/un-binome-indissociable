# Iteration 2: exam mode, review mode (mistakes resolution), challenges (défi binôme), course mode regression
import os
import uuid
import pytest
import requests

BASE_URL = (os.environ.get("EXPO_BACKEND_URL") or os.environ.get("EXPO_PUBLIC_BACKEND_URL")).rstrip("/")
API = f"{BASE_URL}/api"
ADMIN = {"email": "admin@binome-indissociable.fr", "password": "Binome-87IOw5xSBmaX0lI"}


def h(tok):
    return {"Authorization": f"Bearer {tok}"}


def register(pseudo):
    email = f"test_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!", "pseudo": pseudo, "statut": "autre"})
    assert r.status_code == 200, r.text
    return r.json()["token"]


@pytest.fixture(scope="module")
def admin_tok():
    r = requests.post(f"{API}/auth/login", json=ADMIN)
    if r.status_code != 200:
        pytest.skip("admin login failed")
    return r.json()["token"]


@pytest.fixture(scope="module")
def u1():
    return register("TEST_alpha")


@pytest.fixture(scope="module")
def u2():
    return register("TEST_beta")


@pytest.fixture(scope="module")
def themes():
    specs = requests.get(f"{API}/content/specialties").json()
    suap = next(s for s in specs if s["code"] == "SUAP")
    ts = requests.get(f"{API}/content/themes", params={"parent_id": suap["id"]}).json()
    pse1 = next(t for t in ts if "PSE 1" in t["title"] or "PSE1" in t["title"])
    pse2 = next(t for t in ts if "PSE 2" in t["title"] or "PSE2" in t["title"])
    return {"pse1": pse1["id"], "pse2": pse2["id"]}


def correct_indices(admin_tok, qid, shown=None):
    # shown = displayed (shuffled) options of the session; map correct flags by text
    r = requests.get(f"{API}/content/questions/{qid}", headers=h(admin_tok))
    assert r.status_code == 200, r.text
    if shown is None:
        return [i for i, o in enumerate(r.json()["options"]) if o.get("correct")]
    ok = {o["text"] for o in r.json()["options"] if o.get("correct")}
    return [i for i, o in enumerate(shown) if o["text"] in ok]


def wrong_selection(admin_tok, qid, shown=None):
    r = requests.get(f"{API}/content/questions/{qid}", headers=h(admin_tok))
    opts = r.json()["options"]
    if shown is not None:
        ok = {o["text"] for o in opts if o.get("correct")}
        return [next(i for i, o in enumerate(shown) if o["text"] not in ok)]
    return [next(i for i, o in enumerate(opts) if not o.get("correct"))]


# ---- exam mode
class TestExam:
    def test_exam_pse1_30_questions(self, u1, themes):
        r = requests.post(f"{API}/attempts", json={"mode": "exam", "theme_id": themes["pse1"]}, headers=h(u1))
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["mode"] == "exam" and d["time_limit"] == 1800
        assert len(d["questions"]) == 30
        assert len({q["id"] for q in d["questions"]}) == 30
        assert all(o.get("correct") is False for q in d["questions"] for o in q["options"])  # answers masked
        assert d["course_title"].startswith("Examen blanc")

    def test_exam_pse2(self, u1, themes):
        r = requests.post(f"{API}/attempts", json={"mode": "exam", "theme_id": themes["pse2"]}, headers=h(u1))
        assert r.status_code == 200, r.text
        assert 5 <= len(r.json()["questions"]) <= 30

    def test_exam_bad_theme(self, u1):
        r = requests.post(f"{API}/attempts", json={"mode": "exam", "theme_id": "000000000000000000000000"}, headers=h(u1))
        assert r.status_code == 404

    def test_exam_finish(self, u1, themes):
        d = requests.post(f"{API}/attempts", json={"mode": "exam", "theme_id": themes["pse1"]}, headers=h(u1)).json()
        q = d["questions"][0]
        r = requests.post(f"{API}/attempts/{d['attempt_id']}/answer", json={"question_id": q["id"], "selected": [0]}, headers=h(u1))
        assert r.status_code == 200
        f = requests.post(f"{API}/attempts/{d['attempt_id']}/finish", headers=h(u1)).json()
        assert f["finished"] and f["total"] == 30 and f["mode"] == "exam" and len(f["details"]) == 1


# ---- review mode
class TestReview:
    def test_review_empty_400(self, u2):
        r = requests.post(f"{API}/attempts", json={"mode": "review"}, headers=h(u2))
        assert r.status_code == 400
        assert requests.get(f"{API}/me/stats", headers=h(u2)).json()["to_review"] == 0

    def test_review_resolves(self, admin_tok, themes):
        tok = register("TEST_rev")
        d = requests.post(f"{API}/attempts", json={"mode": "exam", "theme_id": themes["pse1"]}, headers=h(tok)).json()
        qids = [q["id"] for q in d["questions"][:3]]
        for qid in qids:
            r = requests.post(f"{API}/attempts/{d['attempt_id']}/answer",
                              json={"question_id": qid, "selected": wrong_selection(admin_tok, qid, next(q["options"] for q in d["questions"] if q["id"] == qid))}, headers=h(tok))
            assert r.json()["correct"] is False
        requests.post(f"{API}/attempts/{d['attempt_id']}/finish", headers=h(tok))
        assert requests.get(f"{API}/me/stats", headers=h(tok)).json()["to_review"] == 3
        rv = requests.post(f"{API}/attempts", json={"mode": "review"}, headers=h(tok))
        assert rv.status_code == 200, rv.text
        rv = rv.json()
        assert rv["mode"] == "review" and sorted(q["id"] for q in rv["questions"]) == sorted(qids)
        # answer first correctly
        r = requests.post(f"{API}/attempts/{rv['attempt_id']}/answer",
                          json={"question_id": qids[0], "selected": correct_indices(admin_tok, qids[0], next(q["options"] for q in rv["questions"] if q["id"] == qids[0]))}, headers=h(tok))
        assert r.json()["correct"] is True
        requests.post(f"{API}/attempts/{rv['attempt_id']}/finish", headers=h(tok))
        assert requests.get(f"{API}/me/stats", headers=h(tok)).json()["to_review"] == 2
        rv2 = requests.post(f"{API}/attempts", json={"mode": "review"}, headers=h(tok)).json()
        assert qids[0] not in [q["id"] for q in rv2["questions"]] and len(rv2["questions"]) == 2


# ---- challenges
class TestChallenge:
    @pytest.fixture(scope="class")
    def course_attempt(self, u1, admin_tok, themes):
        # use exam questions' course to find a course with questions
        d = requests.post(f"{API}/attempts", json={"mode": "exam", "theme_id": themes["pse1"]}, headers=h(u1)).json()
        qid = d["questions"][0]["id"]
        course_id = requests.get(f"{API}/content/questions/{qid}", headers=h(admin_tok)).json()["parent_id"]
        a = requests.post(f"{API}/attempts", json={"mode": "course", "course_id": course_id}, headers=h(u1))
        assert a.status_code == 200, a.text
        return a.json()

    def test_challenge_unfinished_400(self, u1, course_attempt):
        r = requests.post(f"{API}/challenges", json={"attempt_id": course_attempt["attempt_id"]}, headers=h(u1))
        assert r.status_code == 400

    def test_full_challenge_flow(self, u1, u2, admin_tok, course_attempt):
        aid = course_attempt["attempt_id"]
        qs = course_attempt["questions"]
        # u1 answers 1 correct
        requests.post(f"{API}/attempts/{aid}/answer", json={"question_id": qs[0]["id"], "selected": correct_indices(admin_tok, qs[0]["id"], qs[0]["options"])}, headers=h(u1))
        requests.post(f"{API}/attempts/{aid}/finish", headers=h(u1))
        r = requests.post(f"{API}/challenges", json={"attempt_id": aid}, headers=h(u1))
        assert r.status_code == 200, r.text
        code = r.json()["code"]
        assert len(code) == 6
        # idempotent
        assert requests.post(f"{API}/challenges", json={"attempt_id": aid}, headers=h(u1)).json()["code"] == code
        g = requests.get(f"{API}/challenges/{code.lower()}", headers=h(u2)).json()
        assert g["total"] == len(qs) and g["already_played"] is False and g["is_creator"] is False
        assert len(g["leaderboard"]) == 1 and g["leaderboard"][0]["score"] == 1
        # u2 plays: all correct
        c = requests.post(f"{API}/attempts", json={"mode": "challenge", "challenge_code": code.lower()}, headers=h(u2))
        assert c.status_code == 200, c.text
        c = c.json()
        assert sorted(q["id"] for q in c["questions"]) == sorted(q["id"] for q in qs)  # order reshuffled per player
        for q in c["questions"]:
            requests.post(f"{API}/attempts/{c['attempt_id']}/answer", json={"question_id": q["id"], "selected": correct_indices(admin_tok, q["id"], q["options"])}, headers=h(u2))
        f = requests.post(f"{API}/attempts/{c['attempt_id']}/finish", headers=h(u2)).json()
        assert f["challenge_code"] == code and f["score"] == len(qs)
        # double finish shouldn't duplicate
        requests.post(f"{API}/attempts/{c['attempt_id']}/finish", headers=h(u2))
        g = requests.get(f"{API}/challenges/{code}", headers=h(u2)).json()
        assert len(g["leaderboard"]) == 2
        assert g["leaderboard"][0]["pseudo"] == "TEST_beta" and g["leaderboard"][0]["me"] is True
        assert g["already_played"] is True
        # u2 replays worse -> best kept
        c2 = requests.post(f"{API}/attempts", json={"mode": "challenge", "challenge_code": code}, headers=h(u2)).json()
        requests.post(f"{API}/attempts/{c2['attempt_id']}/finish", headers=h(u2))
        g = requests.get(f"{API}/challenges/{code}", headers=h(u1)).json()
        assert len(g["leaderboard"]) == 2 and g["leaderboard"][0]["score"] == len(qs) and g["is_creator"] is True
        mine = requests.get(f"{API}/me/challenges", headers=h(u2)).json()
        assert any(m["code"] == code and m["players"] == 2 for m in mine)

    def test_challenge_not_found(self, u1):
        assert requests.get(f"{API}/challenges/ZZZZZZ", headers=h(u1)).status_code == 404
        assert requests.post(f"{API}/attempts", json={"mode": "challenge", "challenge_code": "ZZZZZZ"}, headers=h(u1)).status_code == 404

    def test_challenge_requires_auth(self):
        assert requests.get(f"{API}/challenges/ABCDEF").status_code in (401, 403)


# ---- course mode regression
def test_course_mode_regression(u1, admin_tok, themes):
    d = requests.post(f"{API}/attempts", json={"mode": "exam", "theme_id": themes["pse1"]}, headers=h(u1)).json()
    course_id = requests.get(f"{API}/content/questions/{d['questions'][0]['id']}", headers=h(admin_tok)).json()["parent_id"]
    r = requests.post(f"{API}/attempts", json={"course_id": course_id}, headers=h(u1))
    assert r.status_code == 200 and r.json()["mode"] == "course" and r.json()["time_limit"] is None
    assert requests.post(f"{API}/attempts", json={"course_id": "000000000000000000000000"}, headers=h(u1)).status_code == 404
