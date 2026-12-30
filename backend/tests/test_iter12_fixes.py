# Iteration 12: retest of iter-11 fixes — themes expose 'source' (GDO/GTO badge), FDF descriptions 'GTO «', markdown coverage
import os
import re
import pytest
import requests
from dotenv import load_dotenv
load_dotenv("/app/frontend/.env")

API = os.environ["EXPO_PUBLIC_BACKEND_URL"].rstrip("/") + "/api"
GDO_SOURCES = {"GDO-SSUAP", "GDO-STR", "GDO-SR"}


def get(path, **params):
    r = requests.get(f"{API}{path}", params=params, timeout=30)
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture(scope="module")
def specs():
    return {s["code"]: s for s in get("/content/specialties")}


@pytest.fixture(scope="module")
def themes(specs):
    return {code: get("/content/themes", parent_id=specs[code]["id"]) for code in ("SUAP", "INC", "SR", "FDF")}


def courses_of_theme(theme_id):
    out = []
    for ch in get("/content/chapters", parent_id=theme_id):
        for sc in get("/content/subchapters", parent_id=ch["id"]):
            out += get("/content/courses", parent_id=sc["id"])
    return out


def render(text):
    """Python mirror of CourseBody/Rich in app/course/[id].tsx; returns the visible text."""
    out = []
    for raw in text.split("\n"):
        l = raw.strip()
        if not l or l.startswith("|"):
            continue
        h = re.match(r"^(#{1,4})\s+(.*)$", l)
        if h:
            out.append(h.group(2).replace("**", ""))
            continue
        if re.match(r"^[-*•]\s+", l):
            l = re.sub(r"^[-*•]\s+", "", l)
        out.append(re.sub(r"\*\*([^*]+)\*\*", r"\1", l))
    return out


# --- Themes API returns 'source' ---
class TestThemeSource:
    def test_every_theme_has_source(self, themes):
        for code, lst in themes.items():
            for t in lst:
                assert t.get("source"), f"{code} theme {t['title']} has no source"

    def test_expected_sources(self, themes):
        inc = {t["title"]: t["source"] for t in themes["INC"]}
        assert "GDO-STR" in inc.values(), inc
        assert [t["source"] for t in themes["SR"]] == ["GDO-SR"]
        assert [t["source"] for t in themes["FDF"]] == ["GDO-FDF"]
        assert "GDO-SSUAP" in [t["source"] for t in themes["SUAP"]]

    def test_inc6_is_structures_gdo(self, themes):
        inc = sorted(themes["INC"], key=lambda t: t["order"])
        assert len(inc) == 6
        assert inc[5]["source"] == "GDO-STR"
        assert "structures" in inc[5]["title"].lower()


# --- FDF/GDO course description prefixes ---
class TestDescriptions:
    def test_fdf_descriptions_gto(self, themes):
        cs = courses_of_theme(themes["FDF"][0]["id"])
        assert len(cs) == 23
        bad = [c["title"] for c in cs if not c["description"].startswith("GTO «")]
        assert not bad, bad

    def test_gdo_descriptions(self, themes):
        sr = courses_of_theme(themes["SR"][0]["id"])
        assert all(c["description"].startswith("GDO «") for c in sr), [c["description"] for c in sr[:3]]


# --- Markdown markers handled by the renderer (no literal '##' / '**' left) ---
class TestMarkdownCoverage:
    @pytest.mark.parametrize("code", ["SR", "FDF", "INC", "SUAP"])
    def test_no_leftover_markers(self, themes, code):
        leftovers = []
        for t in themes[code]:
            if code == "SUAP" and t["source"] != "GDO-SSUAP":
                continue
            for c in courses_of_theme(t["id"]):
                full = get(f"/content/courses/{c['id']}")
                for line in render(full.get("content") or ""):
                    if "**" in line or line.startswith("#"):
                        leftovers.append((t["source"], c["title"], line[:80]))
        assert not leftovers, leftovers[:10]
