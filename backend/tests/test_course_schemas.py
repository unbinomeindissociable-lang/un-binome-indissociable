# Iteration 9: per-manoeuvre step schemas ('schemas' list) on course detail API
import json
import os
import uuid
from pathlib import Path

import pytest
import requests
from dotenv import load_dotenv

load_dotenv("/app/frontend/.env")
API = os.environ["EXPO_PUBLIC_BACKEND_URL"].rstrip("/") + "/api"
SEED = json.loads(Path("/app/backend/seeds/schemas_extra.json").read_text(encoding="utf-8"))
SMS_COURSE = "6b30455c4cf67f7f341e0bb1"
ICONS = json.loads(Path("/app/frontend/node_modules/@react-native-vector-icons/material-design-icons/glyphmaps/MaterialDesignIcons.json").read_text())


@pytest.fixture(scope="module")
def hdr():
    email = f"test_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!", "pseudo": "TEST_sch9",
                                                     "statut": "civil", "avatar": "shield-account"})
    if r.status_code != 200:
        pytest.skip(f"register failed {r.text}")
    return {"Authorization": f"Bearer {r.json()['token']}"}


def check_schema(s):
    assert isinstance(s["titre"], str) and s["titre"]
    assert s["type"] == "etapes"
    assert isinstance(s["etapes"], list) and len(s["etapes"]) >= 2
    for e in s["etapes"]:
        assert e["titre"] and isinstance(e.get("detail"), str)
        assert e["icone"] in ICONS, e["icone"]
    for k in ("materiel", "roles", "vigilance"):
        assert isinstance(s.get(k), list), k


# Seed file coherence
def test_seed_icons_and_shape():
    n = 0
    for v in SEED.values():
        for s in v:
            check_schema(s)
            n += 1
    assert sum(1 for v in SEED.values() if v) == 145
    print("total schemas", n)


# GTO-SMS 'Les matériels de sauvetage' has 5 schemas + old schema untouched
def test_sms_course(hdr):
    r = requests.get(f"{API}/content/courses/{SMS_COURSE}", headers=hdr)
    assert r.status_code == 200
    d = r.json()
    assert "_id" not in d
    assert "matériels de sauvetage" in d["title"].lower()
    assert len(d["schemas"]) == 5
    for s in d["schemas"]:
        check_schema(s)
    assert d["schemas"] == SEED[f"GTO-SMS:{d['code']}"]


# PSE 05FT11 has schemas, keeps its videos and legacy schema
def test_pse_05ft11(hdr):
    d = requests.get(f"{API}/content/courses/6b199e48ad35bd9b0597085c", headers=hdr).json()
    assert d["code"] == "05FT11"
    assert d["schemas"] == SEED["RTN-PSE:05FT11"] and len(d["schemas"]) >= 1
    assert d.get("videos")


# Course without manoeuvre: no extra schemas
def test_obligations_no_schemas(hdr):
    r = requests.get(f"{API}/content/courses/6b199e48ad35bd9b05970896", headers=hdr)
    assert r.status_code == 200
    assert not r.json().get("schemas")


# No duplicate between existing 'schema' title and extra schemas
def test_no_duplicate_with_existing(hdr):
    d = requests.get(f"{API}/content/courses/{SMS_COURSE}", headers=hdr).json()
    if d.get("schema"):
        assert d["schema"]["titre"] not in [s["titre"] for s in d["schemas"]]


def test_unknown_course_404(hdr):
    r = requests.get(f"{API}/content/courses/000000000000000000000000", headers=hdr)
    assert r.status_code == 404
