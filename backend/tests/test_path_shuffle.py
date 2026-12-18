# Iteration 3: learning path (/me/path), QCM random draw + options shuffle, sources (source_doc), SUAP description
import os
import uuid
import pytest
import requests
from dotenv import load_dotenv
load_dotenv("/app/frontend/.env")

BASE_URL = (os.environ.get("EXPO_BACKEND_URL") or os.environ.get("EXPO_PUBLIC_BACKEND_URL")).rstrip("/")
API = f"{BASE_URL}/api"
ADMIN = {"email": "admin@binome-indissociable.fr", "password": "Binome-87IOw5xSBmaX0lI"}
OXY = "6b199e48ad35bd9b05970852"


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
def user():
    return register("TEST_path")


def correct_display_idx(admin_tok, q):
    full = requests.get(f"{API}/content/questions/{q['id']}", headers=h(admin_tok)).json()
    flags = {o["text"]: o["correct"] for o in full["options"]}
    return sorted(i for i, o in enumerate(q["options"]) if flags[o["text"]]), full


def run_session(tok, admin_tok, body, right=True):
    r = requests.post(f"{API}/attempts", json=body, headers=h(tok))
    assert r.status_code == 200, r.text
    s = r.json()
    for q in s["questions"]:
        exp, _ = correct_display_idx(admin_tok, q)
        sel = exp if right else [i for i in range(len(q["options"])) if i not in exp][:1] or [0]
        a = requests.post(f"{API}/attempts/{s['attempt_id']}/answer", json={"question_id": q["id"], "selected": sel}, headers=h(tok))
        assert a.status_code == 200, a.text
        assert a.json()["correct_indices"] == exp
        assert a.json()["correct"] is right
    f = requests.post(f"{API}/attempts/{s['attempt_id']}/finish", headers=h(tok))
    assert f.status_code == 200
    return s, f.json()


# ---- content: SUAP description + sources
class TestContent:
    def test_suap_description(self):
        r = requests.get(f"{API}/content/specialties")
        assert r.status_code == 200
        suap = next(s for s in r.json() if s.get("code") == "SUAP")
        assert suap["description"].startswith("Secours d'urgence et d'assistance aux personnes"), suap["description"]

    def test_course_source_doc(self):
        r = requests.get(f"{API}/content/courses/{OXY}")
        assert r.status_code == 200
        assert "Référentiel" in (r.json().get("source_doc") or "")


# ---- learning path
class TestPath:
    def test_new_user_path(self, user):
        r = requests.get(f"{API}/me/path", headers=h(user))
        assert r.status_code == 200
        d = r.json()
        assert d["pass_percent"] == 80
        assert [lv["short"] for lv in d["levels"]] == ["PSC 1", "PSE 1", "PSE 2"]
        assert [lv["unlocked"] for lv in d["levels"]] == [True, False, False]
        assert not any(lv["validated"] for lv in d["levels"])
        for lv in d["levels"]:
            assert lv["chapters"] and all(c["next_course_id"] for c in lv["chapters"])

    def test_failed_exam_does_not_validate(self, user, admin_tok):
        psc = requests.get(f"{API}/me/path", headers=h(user)).json()["levels"][0]
        _, res = run_session(user, admin_tok, {"mode": "exam", "theme_id": psc["theme_id"]}, right=False)
        assert res["percent"] < 80
        d = requests.get(f"{API}/me/path", headers=h(user)).json()
        assert d["levels"][0]["validated"] is False and d["levels"][1]["unlocked"] is False

    def test_free_exam_does_not_unlock_path(self, user, admin_tok):
        psc = requests.get(f"{API}/me/path", headers=h(user)).json()["levels"][0]
        _, res = run_session(user, admin_tok, {"mode": "exam", "theme_id": psc["theme_id"]}, right=True)
        assert res["percent"] == 100
        d = requests.get(f"{API}/me/path", headers=h(user)).json()
        lv = d["levels"]
        # iteration 5: free "examen blanc" never counts for the path (path uses path_progress/path_levels)
        assert lv[0]["validated"] is False and lv[0]["best_exam"] == 0
        assert lv[1]["unlocked"] is False and lv[2]["unlocked"] is False

    def test_path_requires_auth(self):
        assert requests.get(f"{API}/me/path").status_code == 401


# ---- course QCM random draw + shuffled options
class TestShuffle:
    def test_consecutive_sessions_disjoint(self, admin_tok):
        tok = register("TEST_shuf")
        ids = []
        for _ in range(3):
            r = requests.post(f"{API}/attempts", json={"mode": "course", "course_id": OXY}, headers=h(tok))
            assert r.status_code == 200
            qs = r.json()["questions"]
            assert len(qs) == 10 and len({q["id"] for q in qs}) == 10
            ids.append({q["id"] for q in qs})
        assert not (ids[0] & ids[1]), "session 2 repeats session 1"
        assert not (ids[1] & ids[2]), "session 3 repeats session 2"

    def test_options_shuffled_sometimes(self, admin_tok, user):
        diff = 0
        for _ in range(2):
            s = requests.post(f"{API}/attempts", json={"mode": "course", "course_id": OXY}, headers=h(user)).json()
            for q in s["questions"]:
                full = requests.get(f"{API}/content/questions/{q['id']}", headers=h(admin_tok)).json()
                if [o["text"] for o in full["options"]] != [o["text"] for o in q["options"]]:
                    diff += 1
                assert all(o["correct"] is False for o in q["options"])
        assert diff >= 5, f"only {diff}/20 questions had shuffled options"

    def test_course_answer_consistent_and_details_order(self, admin_tok, user):
        s, res = run_session(user, admin_tok, {"mode": "course", "course_id": OXY}, right=True)
        assert res["score"] == 10 and res["percent"] == 100
        shown = {q["id"]: [o["text"] for o in q["options"]] for q in s["questions"]}
        for d in res["details"]:
            assert [o["text"] for o in d["options"]] == shown[d["question_id"]]
            assert sorted(i for i, o in enumerate(d["options"]) if o["correct"]) == d["selected"]

    def test_wrong_answers_then_review_mode(self, admin_tok):
        tok = register("TEST_rev")
        run_session(tok, admin_tok, {"mode": "course", "course_id": OXY}, right=False)
        st = requests.get(f"{API}/me/stats", headers=h(tok)).json()
        assert st["to_review"] == 10
        m = requests.get(f"{API}/me/mistakes", headers=h(tok))
        assert m.status_code == 200 and len(m.json()) >= 10
        run_session(tok, admin_tok, {"mode": "review"}, right=True)
        st = requests.get(f"{API}/me/stats", headers=h(tok)).json()
        assert st["to_review"] == 0

    def test_challenge_with_shuffle(self, admin_tok, user):
        s, res = run_session(user, admin_tok, {"mode": "course", "course_id": OXY}, right=True)
        code = requests.post(f"{API}/challenges", json={"attempt_id": s["attempt_id"]}, headers=h(user)).json()["code"]
        tok2 = register("TEST_chal")
        s2, res2 = run_session(tok2, admin_tok, {"mode": "challenge", "challenge_code": code}, right=True)
        assert {q["id"] for q in s2["questions"]} == {q["id"] for q in s["questions"]}
        assert res2["percent"] == 100
        lb = requests.get(f"{API}/challenges/{code}", headers=h(tok2)).json()["leaderboard"]
        assert len(lb) == 2

    def test_pse_exam_shuffled(self, admin_tok, user):
        lv = requests.get(f"{API}/me/path", headers=h(user)).json()["levels"][1]
        s, res = run_session(user, admin_tok, {"mode": "exam", "theme_id": lv["theme_id"]}, right=True)
        assert len(s["questions"]) == 30 and res["percent"] == 100
        d = requests.get(f"{API}/me/path", headers=h(user)).json()["levels"]
        assert d[1]["validated"] is False and d[2]["unlocked"] is False  # iteration 5: exams don't feed the path
