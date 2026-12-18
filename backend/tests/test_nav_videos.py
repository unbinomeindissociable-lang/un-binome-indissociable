# Iteration 4: 3-level navigation (/me/path courses list), PSC->PSE1 unlock, PSE course videos
import json
import os
import uuid
import pytest
import requests
from dotenv import load_dotenv
load_dotenv("/app/frontend/.env")

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
ADMIN = {"email": "admin@binome-indissociable.fr", "password": "Binome-87IOw5xSBmaX0lI"}
VID_COURSE = "6b199e48ad35bd9b0597084a"  # 05PR04


def h(tok):
    return {"Authorization": f"Bearer {tok}"}


@pytest.fixture(scope="module")
def admin_tok():
    r = requests.post(f"{API}/auth/login", json=ADMIN)
    if r.status_code != 200:
        pytest.skip("admin login failed")
    return r.json()["token"]


@pytest.fixture(scope="module")
def user_tok():
    email = f"test_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!", "pseudo": "TEST_nav", "statut": "autre"})
    assert r.status_code == 200, r.text
    return r.json()["token"]


# /me/path: chapters include ordered courses list
class TestPathCourses:
    def test_levels_shape(self, user_tok):
        d = requests.get(f"{API}/me/path", headers=h(user_tok)).json()
        assert [l["short"] for l in d["levels"]] == ["PSC 1", "PSE 1", "PSE 2"]
        assert [l["unlocked"] for l in d["levels"]] == [True, False, False]
        for l in d["levels"]:
            for c in l["chapters"]:
                assert isinstance(c["courses"], list)
                assert len(c["courses"]) == c["total"]
                for co in c["courses"]:
                    assert set(co) >= {"id", "title", "done"} and co["done"] is False

    def test_psc_25_courses(self, user_tok):
        d = requests.get(f"{API}/me/path", headers=h(user_tok)).json()
        n = sum(len(c["courses"]) for c in d["levels"][0]["chapters"])
        assert n == 25, n

    def test_courses_unique_and_fetchable(self, user_tok):
        d = requests.get(f"{API}/me/path", headers=h(user_tok)).json()
        ids = [co["id"] for l in d["levels"] for c in l["chapters"] for co in c["courses"]]
        assert len(ids) == len(set(ids))
        first = d["levels"][0]["chapters"][0]["courses"][0]
        r = requests.get(f"{API}/content/courses/{first['id']}")
        assert r.status_code == 200 and r.json()["title"] == first["title"]

    def test_course_done_after_finish(self, user_tok):
        d = requests.get(f"{API}/me/path", headers=h(user_tok)).json()
        cid = d["levels"][0]["chapters"][0]["courses"][0]["id"]
        s = requests.post(f"{API}/attempts", json={"mode": "course", "course_id": cid}, headers=h(user_tok)).json()
        r = requests.post(f"{API}/attempts/{s['attempt_id']}/finish", headers=h(user_tok))
        assert r.status_code == 200
        d2 = requests.get(f"{API}/me/path", headers=h(user_tok)).json()
        co = d2["levels"][0]["chapters"][0]["courses"][0]
        assert co["id"] == cid and co["done"] is True
        assert d2["levels"][0]["chapters"][0]["done"] == 1

    def test_psc_exam_pass_unlocks_pse1(self, user_tok, admin_tok):
        lv = requests.get(f"{API}/me/path", headers=h(user_tok)).json()["levels"][0]
        s = requests.post(f"{API}/attempts", json={"mode": "exam", "theme_id": lv["theme_id"]}, headers=h(user_tok)).json()
        for q in s["questions"]:
            ok = {o["text"] for o in requests.get(f"{API}/content/questions/{q['id']}", headers=h(admin_tok)).json()["options"] if o["correct"]}
            requests.post(f"{API}/attempts/{s['attempt_id']}/answer", json={"question_id": q["id"], "selected": [i for i, o in enumerate(q["options"]) if o["text"] in ok]}, headers=h(user_tok))
        res = requests.post(f"{API}/attempts/{s['attempt_id']}/finish", headers=h(user_tok)).json()
        assert res["percent"] >= 80
        d = requests.get(f"{API}/me/path", headers=h(user_tok)).json()
        assert [(l["unlocked"], l["validated"]) for l in d["levels"]] == [(True, True), (True, False), (False, False)]


# PSE course videos
class TestVideos:
    def test_05PR04_two_videos(self):
        r = requests.get(f"{API}/content/courses/{VID_COURSE}")
        assert r.status_code == 200
        v = r.json().get("videos") or []
        assert len(v) == 2, v
        for x in v:
            assert x["id"] and x["title"] and x["channel"] == "Protection Civile"

    def test_62_pse_courses_have_videos(self, admin_tok):
        seed = json.load(open("/app/backend/seeds/videos.json"))
        assert len(seed) == 62
        # verify via API every PSE course in the path with videos
        d = requests.get(f"{API}/me/path", headers=h(admin_tok)).json()
        ids = [co["id"] for l in d["levels"][1:] for c in l["chapters"] for co in c["courses"]]
        with_v, total_v = 0, 0
        for cid in ids:
            vids = requests.get(f"{API}/content/courses/{cid}").json().get("videos") or []
            if vids:
                with_v += 1
                total_v += len(vids)
        assert with_v == 62, with_v
        assert total_v == sum(len(x) for x in seed.values())

    def test_psc_courses_no_videos(self, admin_tok):
        d = requests.get(f"{API}/me/path", headers=h(admin_tok)).json()
        ids = [co["id"] for c in d["levels"][0]["chapters"] for co in c["courses"]]
        assert all(not (requests.get(f"{API}/content/courses/{cid}").json().get("videos")) for cid in ids[:25])
