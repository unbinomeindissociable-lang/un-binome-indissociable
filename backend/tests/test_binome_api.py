# Regression tests: auth, profile, admin content CRUD, public content visibility, QCM attempts, stats
import os
import uuid
import pytest
import requests

BASE_URL = (os.environ.get("EXPO_BACKEND_URL") or os.environ.get("EXPO_PUBLIC_BACKEND_URL")).rstrip("/")
API = f"{BASE_URL}/api"
ADMIN = {"email": "admin@binome-indissociable.fr", "password": "Binome-87IOw5xSBmaX0lI"}
CREATED = []  # (kind, id) in creation order


def h(tok):
    return {"Authorization": f"Bearer {tok}"}


@pytest.fixture(scope="module")
def admin_tok():
    r = requests.post(f"{API}/auth/login", json=ADMIN)
    if r.status_code != 200:
        pytest.skip("admin login failed")
    assert r.json()["user"]["role"] == "admin"
    return r.json()["token"]


@pytest.fixture(scope="module")
def user():
    email = f"test_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!", "pseudo": "TEST_user", "statut": "autre"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["user"]["email"] == email and d["user"]["role"] == "user" and d["token"]
    return {"email": email, "tok": d["token"], "id": d["user"]["id"]}


@pytest.fixture(scope="module")
def tree(admin_tok):
    """Create TEST_ hierarchy under SUAP, cleanup at end."""
    specs = requests.get(f"{API}/content/specialties").json()
    suap = next(s for s in specs if s["code"] == "SUAP")
    ids = {"spec": suap["id"]}
    parent = suap["id"]
    for kind, key in [("themes", "theme"), ("chapters", "chapter"), ("subchapters", "sub"), ("courses", "course")]:
        body = {"title": f"TEST_{key}", "parent_id": parent, "published": True, "content": "Contenu test"}
        r = requests.post(f"{API}/admin/content/{kind}", json=body, headers=h(admin_tok))
        assert r.status_code == 200, r.text
        assert r.json()["specialty_id"] == suap["id"] and r.json()["parent_id"] == parent
        ids[key] = parent = r.json()["id"]
        CREATED.append((kind, parent))
    q1 = {"prompt": "TEST_q1", "parent_id": ids["course"], "published": True, "explanation": "exp1",
          "options": [{"text": "A", "correct": True}, {"text": "B", "correct": False}]}
    q2 = {"prompt": "TEST_q2", "parent_id": ids["course"], "published": True, "explanation": "exp2", "order": 1,
          "options": [{"text": "A", "correct": True}, {"text": "B", "correct": True}, {"text": "C", "correct": False}]}
    for n, q in (("q1", q1), ("q2", q2)):
        r = requests.post(f"{API}/admin/content/questions", json=q, headers=h(admin_tok))
        assert r.status_code == 200, r.text
        ids[n] = r.json()["id"]
        CREATED.append(("questions", ids[n]))
    yield ids
    for kind, i in reversed(CREATED):
        requests.delete(f"{API}/admin/content/{kind}/{i}", headers=h(admin_tok))


class TestAuth:
    def test_login_bad(self):
        assert requests.post(f"{API}/auth/login", json={**ADMIN, "password": "nope"}).status_code == 401

    def test_register_dup_and_short_pw(self, user):
        r = requests.post(f"{API}/auth/register", json={"email": user["email"], "password": "Passw0rd!", "pseudo": "TEST_x"})
        assert r.status_code == 409
        r = requests.post(f"{API}/auth/register", json={"email": "x" + user["email"], "password": "short", "pseudo": "TEST_x"})
        assert r.status_code == 422

    def test_me(self, user):
        r = requests.get(f"{API}/auth/me", headers=h(user["tok"]))
        assert r.status_code == 200 and r.json()["email"] == user["email"]
        assert requests.get(f"{API}/auth/me").status_code in (401, 403)

    def test_profile_update(self, user):
        r = requests.patch(f"{API}/me/profile", json={"pseudo": "TEST_new", "avatar": "fire", "statut": "autre"}, headers=h(user["tok"]))
        assert r.status_code == 200 and r.json()["pseudo"] == "TEST_new" and r.json()["avatar"] == "fire"
        assert requests.get(f"{API}/auth/me", headers=h(user["tok"])).json()["pseudo"] == "TEST_new"
        assert requests.patch(f"{API}/me/profile", json={"statut": "bogus"}, headers=h(user["tok"])).status_code == 422


class TestAdmin:
    def test_non_admin_forbidden(self, user):
        assert requests.get(f"{API}/admin/users", headers=h(user["tok"])).status_code == 403
        assert requests.post(f"{API}/admin/content/themes", json={"title": "x"}, headers=h(user["tok"])).status_code == 403

    def test_users_overview(self, admin_tok, user):
        r = requests.get(f"{API}/admin/users", params={"search": user["email"]}, headers=h(admin_tok))
        assert r.status_code == 200 and len(r.json()) == 1 and "password_hash" not in r.json()[0]
        o = requests.get(f"{API}/admin/overview", headers=h(admin_tok)).json()
        assert o["counts"]["specialties"] >= 4 and o["users"] >= 2

    def test_validation(self, admin_tok, tree):
        bad = {"prompt": "x", "parent_id": tree["course"], "options": [{"text": "A", "correct": False}, {"text": "B"}]}
        assert requests.post(f"{API}/admin/content/questions", json=bad, headers=h(admin_tok)).status_code == 422
        assert requests.post(f"{API}/admin/content/themes", json={"title": "", "parent_id": tree["spec"]}, headers=h(admin_tok)).status_code == 422
        assert requests.post(f"{API}/admin/content/themes", json={"title": "x", "parent_id": tree["course"]}, headers=h(admin_tok)).status_code == 422

    def test_update_publish_delete_blocked(self, admin_tok, tree):
        r = requests.put(f"{API}/admin/content/themes/{tree['theme']}", json={"title": "TEST_theme2", "published": True}, headers=h(admin_tok))
        assert r.status_code == 200 and r.json()["title"] == "TEST_theme2"
        assert requests.delete(f"{API}/admin/content/themes/{tree['theme']}", headers=h(admin_tok)).status_code == 409
        r = requests.patch(f"{API}/admin/content/chapters/{tree['chapter']}/publish?published=false", headers=h(admin_tok))
        assert r.status_code == 200
        pub = requests.get(f"{API}/content/chapters", params={"parent_id": tree["theme"]}).json()
        assert all(c["id"] != tree["chapter"] for c in pub)
        adm = requests.get(f"{API}/content/chapters", params={"parent_id": tree["theme"]}, headers=h(admin_tok)).json()
        assert any(c["id"] == tree["chapter"] for c in adm)
        requests.patch(f"{API}/admin/content/chapters/{tree['chapter']}/publish?published=true", headers=h(admin_tok))


class TestPublic:
    def test_specialties(self):
        r = requests.get(f"{API}/content/specialties")
        assert r.status_code == 200 and {"SUAP", "INC", "SR", "FDF"} <= {s["code"] for s in r.json()}

    def test_questions_hide_answers(self, tree, admin_tok):
        qs = requests.get(f"{API}/content/questions", params={"parent_id": tree["course"]}).json()
        assert len(qs) == 2 and all(not o["correct"] for q in qs for o in q["options"]) and all(q["explanation"] is None for q in qs)
        assert any(q.get("multiple") for q in qs)
        qa = requests.get(f"{API}/content/questions", params={"parent_id": tree["course"]}, headers=h(admin_tok)).json()
        assert any(o["correct"] for q in qa for o in q["options"])

    def test_tree_and_breadcrumb(self, tree):
        t = requests.get(f"{API}/specialties/{tree['spec']}/tree").json()
        th = next(x for x in t if x["id"] == tree["theme"])
        assert th["chapters"][0]["subchapters"][0]["courses"][0]["id"] == tree["course"]
        c = requests.get(f"{API}/content/courses/{tree['course']}").json()
        assert [b["kind"] for b in c["breadcrumb"]] == ["specialties", "themes", "chapters", "subchapters"]

    def test_invalid_id_404(self):
        assert requests.get(f"{API}/content/courses/notanid").status_code == 404


def idx(qs, qid, texts):
    # options are shuffled per session: map by displayed text
    q = next(x for x in qs if x["id"] == qid)
    return sorted(i for i, o in enumerate(q["options"]) if o["text"] in texts)


class TestQuiz:
    def test_full_flow(self, user, tree):
        r = requests.post(f"{API}/attempts", json={"course_id": tree["course"]}, headers=h(user["tok"]))
        assert r.status_code == 200, r.text
        a = r.json()
        aid = a["attempt_id"]
        assert len(a["questions"]) == 2 and not any(o["correct"] for q in a["questions"] for o in q["options"])
        r = requests.post(f"{API}/attempts/{aid}/answer", json={"question_id": tree["q1"], "selected": idx(a["questions"], tree["q1"], {"A"})}, headers=h(user["tok"]))
        assert r.json() == {"correct": True, "correct_indices": idx(a["questions"], tree["q1"], {"A"}), "explanation": "exp1"}
        assert requests.post(f"{API}/attempts/{aid}/answer", json={"question_id": tree["q1"], "selected": [0]}, headers=h(user["tok"])).status_code == 409
        r = requests.post(f"{API}/attempts/{aid}/answer", json={"question_id": tree["q2"], "selected": idx(a["questions"], tree["q2"], {"C"})}, headers=h(user["tok"]))
        assert r.json()["correct"] is False and r.json()["correct_indices"] == idx(a["questions"], tree["q2"], {"A", "B"})
        r = requests.post(f"{API}/attempts/{aid}/finish", headers=h(user["tok"]))
        assert r.status_code == 200 and r.json()["score"] == 1 and r.json()["percent"] == 50 and r.json()["finished"]
        g = requests.get(f"{API}/attempts/{aid}", headers=h(user["tok"])).json()
        assert len(g["details"]) == 2
        # multi-correct full answer
        a2 = requests.post(f"{API}/attempts", json={"course_id": tree["course"]}, headers=h(user["tok"])).json()
        aid2 = a2["attempt_id"]
        r = requests.post(f"{API}/attempts/{aid2}/answer", json={"question_id": tree["q2"], "selected": idx(a2["questions"], tree["q2"], {"A", "B"})[::-1]}, headers=h(user["tok"]))
        assert r.json()["correct"] is True
        requests.post(f"{API}/attempts/{aid2}/finish", headers=h(user["tok"]))

    def test_stats_history_mistakes(self, user, tree):
        s = requests.get(f"{API}/me/stats", headers=h(user["tok"])).json()
        assert s["attempts"] == 2 and s["questions_answered"] == 3 and s["correct_answers"] == 2 and s["mistakes"] == 1
        assert s["streak_days"] == 1 and s["courses_completed"] == 1
        hist = requests.get(f"{API}/me/history", headers=h(user["tok"])).json()
        assert len(hist) == 2
        m = requests.get(f"{API}/me/mistakes", headers=h(user["tok"])).json()
        assert len(m) == 1 and m[0]["prompt"] == "TEST_q2"

    def test_other_user_attempt_404(self, admin_tok, user, tree):
        aid = requests.get(f"{API}/me/history", headers=h(user["tok"])).json()[0]["id"]
        assert requests.get(f"{API}/attempts/{aid}", headers=h(admin_tok)).status_code == 404

    def test_out_of_range_selected(self, user, tree):
        aid = requests.post(f"{API}/attempts", json={"course_id": tree["course"]}, headers=h(user["tok"])).json()["attempt_id"]
        r = requests.post(f"{API}/attempts/{aid}/answer", json={"question_id": tree["q1"], "selected": [99]}, headers=h(user["tok"]))
        print("out-of-range selected ->", r.status_code, r.text)
        assert r.status_code in (200, 422)
