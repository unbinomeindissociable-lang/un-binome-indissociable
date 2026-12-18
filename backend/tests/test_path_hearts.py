# Iteration 5/6: path rules (iter6: heart staked at start, refunded on >=80%)
# Iteration 5: path rules (order lock in backend, >=80% validates, path vs free Cours separate storage) + hearts (5, -1 on fail, 2h regen, no_hearts 403)
import os
import uuid
import pytest
import requests
from dotenv import load_dotenv
load_dotenv("/app/frontend/.env")

API = os.environ["EXPO_PUBLIC_BACKEND_URL"].rstrip("/") + "/api"
ADMIN = {"email": "admin@binome-indissociable.fr", "password": "Binome-87IOw5xSBmaX0lI"}


def h(tok):
    return {"Authorization": f"Bearer {tok}"}


def register(pseudo):
    email = f"test_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!", "pseudo": pseudo,
                                                     "statut": "civil", "avatar": "shield-account"})
    assert r.status_code == 200, r.text
    return email, r.json()["token"]


@pytest.fixture(scope="module")
def admin_tok():
    r = requests.post(f"{API}/auth/login", json=ADMIN)
    if r.status_code != 200:
        pytest.skip("admin login failed")
    return r.json()["token"]


@pytest.fixture(scope="module")
def user():
    email, tok = register("TEST_hearts")
    print("TEST USER", email)
    return tok


def path(tok):
    r = requests.get(f"{API}/me/path", headers=h(tok))
    assert r.status_code == 200, r.text
    return r.json()


def flat(level):
    return [c for ch in level["chapters"] for c in ch["courses"]]


def correct_idx(admin_tok, q):
    full = requests.get(f"{API}/content/questions/{q['id']}", headers=h(admin_tok)).json()
    flags = {o["text"]: o["correct"] for o in full["options"]}
    return sorted(i for i, o in enumerate(q["options"]) if flags[o["text"]])


def run(tok, admin_tok, body, n_right):
    r = requests.post(f"{API}/attempts", json=body, headers=h(tok))
    assert r.status_code == 200, r.text
    s = r.json()
    for k, q in enumerate(s["questions"]):
        exp = correct_idx(admin_tok, q)
        sel = exp if k < n_right else ([i for i in range(len(q["options"])) if i not in exp][:1] or [0])
        a = requests.post(f"{API}/attempts/{s['attempt_id']}/answer", json={"question_id": q["id"], "selected": sel}, headers=h(tok))
        assert a.status_code == 200, a.text
    f = requests.post(f"{API}/attempts/{s['attempt_id']}/finish", headers=h(tok))
    assert f.status_code == 200, f.text
    return s, f.json()


class TestPathHearts:
    def test_initial_state(self, user):
        p = path(user)
        assert p["pass_percent"] == 80
        assert p["hearts"]["hearts"] == 5 and p["hearts"]["next_in"] is None
        hr = requests.get(f"{API}/me/hearts", headers=h(user)).json()
        assert hr["hearts"] == 5 and hr["max"] == 5 and hr["regen_seconds"] == 7200
        psc = p["levels"][0]
        cs = flat(psc)
        assert psc["short"] == "PSC 1" and psc["unlocked"] and not psc["exam_unlocked"]
        assert cs[0]["unlocked"] and not cs[1]["unlocked"]
        assert not p["levels"][1]["unlocked"]

    def test_locks_enforced(self, user):
        p = path(user)
        psc, pse1 = p["levels"][0], p["levels"][1]
        cs = flat(psc)
        r = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": cs[1]["id"]}, headers=h(user))
        assert r.status_code == 403, r.text
        r = requests.post(f"{API}/attempts", json={"mode": "path_exam", "theme_id": psc["theme_id"]}, headers=h(user))
        assert r.status_code == 403, r.text
        r = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": flat(pse1)[0]["id"]}, headers=h(user))
        assert r.status_code == 403, r.text
        r = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": cs[0]["id"]}, headers=h(user))
        assert r.status_code == 200, r.text
        assert r.json()["mode"] == "path" and len(r.json()["questions"]) > 0
        # iter6: heart staked at start; abandoning keeps it lost
        assert requests.get(f"{API}/me/hearts", headers=h(user)).json()["hearts"] == 4

    def test_free_course_mode_never_counts(self, user, admin_tok):
        cid = flat(path(user)["levels"][0])[0]["id"]
        _, f = run(user, admin_tok, {"mode": "course", "course_id": cid}, 100)
        assert f["percent"] == 100 and f.get("path_passed") is None
        cs = flat(path(user)["levels"][0])
        assert not cs[0]["done"] and not cs[1]["unlocked"]

    def test_fail_path_loses_heart(self, user, admin_tok):
        cid = flat(path(user)["levels"][0])[0]["id"]
        s, f = run(user, admin_tok, {"mode": "path", "course_id": cid}, 0)
        assert f["path_passed"] is False and f["mode"] == "path"
        hr = requests.get(f"{API}/me/hearts", headers=h(user)).json()
        assert hr["hearts"] == 3  # 1 abandoned (locks test) + 1 failed, no double deduction
        assert 7000 <= hr["next_in"] <= 7200
        assert not flat(path(user)["levels"][0])[0]["done"]

    def test_borderline_below_80_fails(self, user, admin_tok):
        # 7/10 = 70% -> not validated
        cid = flat(path(user)["levels"][0])[0]["id"]
        s, f = run(user, admin_tok, {"mode": "path", "course_id": cid}, 7)
        if f["total"] == 10:
            assert f["percent"] == 70
        assert f["path_passed"] is (f["percent"] >= 80)
        assert requests.get(f"{API}/me/hearts", headers=h(user)).json()["hearts"] == 2

    def test_pass_path_unlocks_next(self, user, admin_tok):
        cid = flat(path(user)["levels"][0])[0]["id"]
        s, f = run(user, admin_tok, {"mode": "path", "course_id": cid}, 8)
        assert f["percent"] >= 80 and f["path_passed"] is True
        cs = flat(path(user)["levels"][0])
        assert cs[0]["done"] and cs[1]["unlocked"] and not cs[2]["unlocked"]
        assert requests.get(f"{API}/me/hearts", headers=h(user)).json()["hearts"] == 2  # staked then refunded
        r = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": cs[1]["id"]}, headers=h(user))
        assert r.status_code == 200, r.text
        assert requests.get(f"{API}/me/hearts", headers=h(user)).json()["hearts"] == 1  # abandoned start

    def test_zero_hearts_blocks(self, user, admin_tok):
        cs = flat(path(user)["levels"][0])
        run(user, admin_tok, {"mode": "path", "course_id": cs[1]["id"]}, 0)  # 1 -> 0
        hr = requests.get(f"{API}/me/hearts", headers=h(user)).json()
        assert hr["hearts"] == 0 and hr["next_in"] > 0
        r = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": cs[1]["id"]}, headers=h(user))
        assert r.status_code == 403
        d = r.json()["detail"]
        assert d["code"] == "no_hearts" and d["next_in"] > 0
        # free Cours QCM still allowed at 0 hearts
        r = requests.post(f"{API}/attempts", json={"mode": "course", "course_id": cs[1]["id"]}, headers=h(user))
        assert r.status_code == 200

    def test_unknown_course_404_and_auth(self, user):
        r = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": "000000000000000000000000"}, headers=h(user))
        assert r.status_code == 404
        assert requests.get(f"{API}/me/hearts").status_code in (401, 403)


class TestLevelValidation:
    """Full PSC 1 run: all courses validated in order -> path_exam unlocks -> >=80% validates level -> PSE 1 unlocks"""

    def test_full_psc_level(self, admin_tok):
        _, tok = register("TEST_level")
        psc = path(tok)["levels"][0]
        for c in flat(psc):
            _, f = run(tok, admin_tok, {"mode": "path", "course_id": c["id"]}, 100)
            assert f["path_passed"] is True, c["title"]
        p = path(tok)
        assert p["levels"][0]["exam_unlocked"] is True and not p["levels"][0]["validated"]
        assert not p["levels"][1]["unlocked"]
        r = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": flat(p["levels"][1])[0]["id"]}, headers=h(tok))
        assert r.status_code == 403
        # failing validation exam -> -1 heart, level not validated
        s, f = run(tok, admin_tok, {"mode": "path_exam", "theme_id": psc["theme_id"]}, 0)
        assert f["mode"] == "path_exam" and f["path_passed"] is False and s["time_limit"]
        assert requests.get(f"{API}/me/hearts", headers=h(tok)).json()["hearts"] == 4
        # iter6: path_exam stakes the heart at start, refunds on pass
        r = requests.post(f"{API}/attempts", json={"mode": "path_exam", "theme_id": psc["theme_id"]}, headers=h(tok))
        assert r.status_code == 200, r.text
        s = r.json()
        assert len(s["questions"]) >= 5 and s["time_limit"]
        assert requests.get(f"{API}/me/hearts", headers=h(tok)).json()["hearts"] == 3
        answer_all(tok, admin_tok, s, 100)
        f = requests.post(f"{API}/attempts/{s['attempt_id']}/finish", headers=h(tok)).json()
        assert f["path_passed"] is True
        assert requests.get(f"{API}/me/hearts", headers=h(tok)).json()["hearts"] == 4
        p = path(tok)
        assert p["levels"][0]["validated"] and p["levels"][0]["best_exam"] == 100
        assert p["levels"][1]["unlocked"] and not p["levels"][2]["unlocked"]
        r = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": flat(p["levels"][1])[0]["id"]}, headers=h(tok))
        assert r.status_code == 200, r.text
        r = requests.post(f"{API}/attempts", json={"mode": "path_exam", "theme_id": p["levels"][1]["theme_id"]}, headers=h(tok))
        assert r.status_code == 403


def hearts(tok):
    return requests.get(f"{API}/me/hearts", headers=h(tok)).json()["hearts"]


def answer_all(tok, admin_tok, s, n_right):
    for k, q in enumerate(s["questions"]):
        exp = correct_idx(admin_tok, q)
        sel = exp if k < n_right else ([i for i in range(len(q["options"])) if i not in exp][:1] or [0])
        requests.post(f"{API}/attempts/{s['attempt_id']}/answer", json={"question_id": q["id"], "selected": sel}, headers=h(tok))


class TestHeartStaking:
    """Iteration 6: heart staked at POST /attempts (path), refunded on >=80%, not double-deducted on fail"""

    @pytest.fixture(scope="class")
    def tok(self):
        _, t = register("TEST_stake")
        return t

    def _start(self, tok):
        cid = flat(path(tok)["levels"][0])[0]["id"]
        r = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": cid}, headers=h(tok))
        assert r.status_code == 200, r.text
        return r.json()

    def test_start_stakes_immediately_and_pass_refunds(self, tok, admin_tok):
        assert hearts(tok) == 5
        s = self._start(tok)
        assert hearts(tok) == 4  # staked at start
        p = path(tok)
        assert p["hearts"]["hearts"] == 4 and p["hearts"]["next_in"] is not None
        answer_all(tok, admin_tok, s, 100)
        f = requests.post(f"{API}/attempts/{s['attempt_id']}/finish", headers=h(tok)).json()
        assert f["path_passed"] is True
        assert hearts(tok) == 5  # refunded, back to previous value
        hr = requests.get(f"{API}/me/hearts", headers=h(tok)).json()
        assert hr["next_in"] is None
        # finishing twice does not refund twice
        requests.post(f"{API}/attempts/{s['attempt_id']}/finish", headers=h(tok))
        assert hearts(tok) == 5

    def test_quit_keeps_heart_lost(self, tok):
        s = self._start(tok)
        assert hearts(tok) == 4
        # abandon (no finish); another GET later still shows the loss
        r = requests.get(f"{API}/attempts/{s['attempt_id']}", headers=h(tok))
        assert r.status_code == 200 and r.json()["finished"] is False
        assert hearts(tok) == 4

    def test_fail_no_double_deduction(self, tok, admin_tok):
        s = self._start(tok)
        assert hearts(tok) == 3
        answer_all(tok, admin_tok, s, 0)
        f = requests.post(f"{API}/attempts/{s['attempt_id']}/finish", headers=h(tok)).json()
        assert f["path_passed"] is False
        assert hearts(tok) == 3
        requests.post(f"{API}/attempts/{s['attempt_id']}/finish", headers=h(tok))
        assert hearts(tok) == 3

    def test_refund_capped_at_5(self, tok, admin_tok):
        # simulate regen during the attempt by setting this TEST user's hearts to 5 after start
        from pymongo import MongoClient
        load_dotenv("/app/backend/.env")
        db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
        s = self._start(tok)
        assert hearts(tok) == 2
        me = requests.get(f"{API}/auth/me", headers=h(tok)).json()
        email = me.get("email") or me.get("user", {}).get("email")
        db.users.update_one({"email": email}, {"$set": {"hearts": 5}})
        assert hearts(tok) == 5
        answer_all(tok, admin_tok, s, 100)
        f = requests.post(f"{API}/attempts/{s['attempt_id']}/finish", headers=h(tok)).json()
        assert f["path_passed"] is True
        assert hearts(tok) == 5

    def test_zero_hearts_403_no_stake(self, tok):
        for _ in range(5):
            self._start(tok)  # 5 abandoned starts -> 0
        assert hearts(tok) == 0
        cid = flat(path(tok)["levels"][0])[1]["id"]
        r = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": cid}, headers=h(tok))
        assert r.status_code == 403 and r.json()["detail"]["code"] == "no_hearts"
        assert r.json()["detail"]["next_in"] > 0
        assert hearts(tok) == 0
