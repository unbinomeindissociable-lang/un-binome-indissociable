import sys
"""Un Binôme Indissociable - API.

Architecture: FastAPI + MongoDB. All data access goes through `db` collections
named like future Supabase tables (users, specialties, themes, chapters,
subchapters, courses, questions, attempts, mistakes) so a later migration to
Supabase (Postgres) is a 1:1 table mapping.
"""
import asyncio
import logging
import os
import random
import re
from contextlib import suppress
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Annotated, Any, List, Literal, Optional

import bcrypt
import jwt
from bson import ObjectId
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, BeforeValidator, ConfigDict, EmailStr, Field
from pymongo import ASCENDING, DESCENDING, IndexModel
from starlette.middleware.cors import CORSMiddleware

ROOT_DIR = Path(__file__).parent
sys.path.insert(0, str(ROOT_DIR / "seeds"))
from catalog_def import CATEGORIES as CAT_LIST, GROUP_TITLES, RECLASS, THEMES as CAT_THEMES  # noqa: E402
load_dotenv(ROOT_DIR / ".env")

client = AsyncIOMotorClient(os.environ["MONGO_URL"])
db = client[os.environ["DB_NAME"]]
JWT_SECRET = os.environ["JWT_SECRET"]
JWT_DAYS = 30
logger = logging.getLogger("binome")
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")

# ---------------------------------------------------------------- content tree
# kind -> (parent field, parent kind)
LEVELS: dict[str, tuple[Optional[str], Optional[str]]] = {
    "specialties": (None, None),
    "themes": ("specialty_id", "specialties"),
    "chapters": ("theme_id", "themes"),
    "subchapters": ("chapter_id", "chapters"),
    "courses": ("subchapter_id", "subchapters"),
    "questions": ("course_id", "courses"),
}
Kind = Literal["specialties", "themes", "chapters", "subchapters", "courses", "questions"]

INDEXES: dict[str, list[IndexModel]] = {
    "users": [IndexModel([("email", ASCENDING)], name="email", unique=True)],
    "attempts": [IndexModel([("user_id", ASCENDING), ("created_at", DESCENDING)], name="user_created")],
    "mistakes": [IndexModel([("user_id", ASCENDING), ("created_at", DESCENDING)], name="user_created")],
    "challenges": [IndexModel([("code", ASCENDING)], name="code", unique=True),
                   IndexModel([("participants.user_id", ASCENDING)], name="participants")],
    **{
        k: [IndexModel([(p or "order", ASCENDING), ("order", ASCENDING)], name="parent_order"),
            IndexModel([("specialty_id", ASCENDING)], name="specialty")]
        for k, (p, _) in LEVELS.items()
    },
}


async def ensure_indexes() -> None:
    for collection, models in INDEXES.items():
        for model in models:
            try:
                await db[collection].create_indexes([model])
            except Exception as exc:
                logger.error("ensure_indexes(%s.%s): %s", collection, model.document["name"], exc)


# ---------------------------------------------------------------- models
PyObjectId = Annotated[str, BeforeValidator(lambda v: str(v) if isinstance(v, ObjectId) else v)]


class BaseDocument(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore")
    id: PyObjectId = Field(alias="_id")

    @classmethod
    def from_mongo(cls, doc: dict):
        return cls.model_validate(doc)

    def to_mongo(self) -> dict:
        d = self.model_dump(exclude={"id"})
        return d


AVATARS = ["shield-account", "fire", "fire-truck", "ambulance", "medical-bag", "heart-pulse", "lifebuoy",
           "account-hard-hat", "pine-tree-fire", "car-emergency", "star-four-points", "trophy"]
STATUTS = ["pompier_pro", "pompier_volontaire", "uiisc_riisc", "secouriste", "sante", "sauveteur", "civil", "autre"]


class UserOut(BaseDocument):
    email: str
    pseudo: str
    statut: str = "autre"
    avatar: str = "shield-account"
    role: str = "user"
    created_at: Optional[str] = None


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    pseudo: str = Field(min_length=2, max_length=30)
    statut: str = "autre"


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class ProfileIn(BaseModel):
    pseudo: Optional[str] = Field(default=None, min_length=2, max_length=30)
    statut: Optional[str] = None
    avatar: Optional[str] = None


class Option(BaseModel):
    text: str = Field(min_length=1)
    correct: bool = False


class ContentIn(BaseModel):
    """Union of editable fields for every level; unused fields are ignored per kind."""
    title: Optional[str] = None
    description: Optional[str] = ""
    code: Optional[str] = None
    image_url: Optional[str] = None
    content: Optional[str] = None
    prompt: Optional[str] = None
    options: Optional[List[Option]] = None
    explanation: Optional[str] = None
    source_doc: Optional[str] = None
    order: int = 0
    published: bool = False
    parent_id: Optional[str] = None


class ContentOut(BaseDocument):
    title: Optional[str] = None
    description: Optional[str] = ""
    code: Optional[str] = None
    image_url: Optional[str] = None
    content: Optional[str] = None
    prompt: Optional[str] = None
    options: Optional[List[Option]] = None
    explanation: Optional[str] = None
    schema_: Optional[dict] = Field(default=None, alias="schema", serialization_alias="schema")
    pages: Optional[List[int]] = None
    pages_dir: Optional[str] = None
    source_doc: Optional[str] = None
    source: Optional[str] = None
    status: Optional[str] = None  # "a_completer" = structure only, content still to write
    level: Optional[str] = None
    questions_count: Optional[int] = None
    references: Optional[List[dict]] = None
    extra_pages: Optional[List[dict]] = None  # complementary official pages (e.g. logigrammes) shown with the course
    link_of: Optional[str] = None  # course reused from another category (same content, same progress)
    videos: Optional[List[dict]] = None
    schemas: Optional[List[dict]] = None
    order: int = 0
    published: bool = False
    specialty_id: Optional[str] = None
    parent_id: Optional[str] = None
    children_count: Optional[int] = None


class AnswerIn(BaseModel):
    question_id: str
    selected: List[int]


class StartAttemptIn(BaseModel):
    mode: Literal["course", "exam", "review", "challenge", "path", "path_exam"] = "course"
    course_id: Optional[str] = None
    theme_id: Optional[str] = None
    specialty_id: Optional[str] = None  # exam over every theme of a specialty (e.g. all INCENDIE guides)
    challenge_code: Optional[str] = None


class ChallengeIn(BaseModel):
    attempt_id: str


# ---------------------------------------------------------------- helpers
def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def oid(value: str) -> ObjectId:
    if not ObjectId.is_valid(value):
        raise HTTPException(404, "Élément introuvable")
    return ObjectId(value)


def hash_pw(p: str) -> str:
    return bcrypt.hashpw(p.encode(), bcrypt.gensalt()).decode()


def verify_pw(p: str, h: str) -> bool:
    try:
        return bcrypt.checkpw(p.encode(), h.encode())
    except ValueError:
        return False


def make_token(user_id: str) -> str:
    n = datetime.now(timezone.utc)
    return jwt.encode({"sub": user_id, "iat": n, "exp": n + timedelta(days=JWT_DAYS)}, JWT_SECRET, algorithm="HS256")


bearer = HTTPBearer(auto_error=False)


async def current_user(creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer)) -> dict:
    if not creds:
        raise HTTPException(401, "Authentification requise")
    try:
        payload = jwt.decode(creds.credentials, JWT_SECRET, algorithms=["HS256"])
        user = await db.users.find_one({"_id": ObjectId(payload["sub"])})
    except Exception:
        user = None
    if not user:
        raise HTTPException(401, "Session invalide ou expirée")
    return user


async def optional_user(creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer)) -> Optional[dict]:
    if not creds:
        return None
    try:
        return await current_user(creds)
    except HTTPException:
        return None


async def admin_user(user: dict = Depends(current_user)) -> dict:
    if user.get("role") != "admin":
        raise HTTPException(403, "Accès réservé aux administrateurs")
    return user


def content_out(kind: str, doc: dict, with_answers: bool) -> dict:
    parent_field = LEVELS[kind][0]
    doc = {**doc, "parent_id": doc.get(parent_field) if parent_field else None}
    out = ContentOut.from_mongo(doc).model_dump(by_alias=False)
    out["schema"] = out.pop("schema_", None)
    if kind == "questions" and not with_answers and out.get("options"):
        out["options"] = [{"text": o["text"], "correct": False} for o in out["options"]]
        out["explanation"] = None
        out["multiple"] = sum(1 for o in doc["options"] if o.get("correct")) > 1
    return out


def child_kind(kind: str) -> Optional[str]:
    return next((k for k, (_, pk) in LEVELS.items() if pk == kind), None)


# ---------------------------------------------------------------- app
app = FastAPI(title="Un Binôme Indissociable")


@app.get("/health", include_in_schema=False)
@app.head("/health", include_in_schema=False)
async def health():
    return {"status": "ok"}


api = APIRouter(prefix="/api")


@api.get("/")
async def root():
    return {"message": "Un Binôme Indissociable API"}


# ---- auth
@api.post("/auth/register")
async def register(body: RegisterIn):
    if body.statut not in STATUTS:
        raise HTTPException(422, "Statut invalide")
    email = body.email.lower()
    if await db.users.find_one({"email": email}):
        raise HTTPException(409, "Un compte existe déjà avec cet email")
    doc = {"email": email, "password_hash": hash_pw(body.password), "pseudo": body.pseudo.strip(),
           "statut": body.statut, "avatar": "shield-account", "role": "user", "created_at": now_iso()}
    res = await db.users.insert_one(doc)
    doc["_id"] = res.inserted_id
    return {"token": make_token(str(res.inserted_id)), "user": UserOut.from_mongo(doc).model_dump()}


@api.post("/auth/login")
async def login(body: LoginIn):
    user = await db.users.find_one({"email": body.email.lower()})
    if not user or not verify_pw(body.password, user["password_hash"]):
        raise HTTPException(401, "Email ou mot de passe incorrect")
    return {"token": make_token(str(user["_id"])), "user": UserOut.from_mongo(user).model_dump()}


@api.get("/auth/me")
async def me(user: dict = Depends(current_user)):
    return UserOut.from_mongo(user).model_dump()


@api.patch("/me/profile")
async def update_profile(body: ProfileIn, user: dict = Depends(current_user)):
    upd = {k: v for k, v in body.model_dump().items() if v is not None}
    if "statut" in upd and upd["statut"] not in STATUTS:
        raise HTTPException(422, "Statut invalide")
    if "avatar" in upd and upd["avatar"] not in AVATARS:
        raise HTTPException(422, "Avatar invalide")
    if upd:
        await db.users.update_one({"_id": user["_id"]}, {"$set": upd})
    return UserOut.from_mongo(await db.users.find_one({"_id": user["_id"]})).model_dump()


# ---- public content (published only, admins see everything)
@api.get("/content/{kind}")
async def list_content(kind: Kind, parent_id: Optional[str] = None, user: Optional[dict] = Depends(optional_user)):
    is_admin = bool(user and user.get("role") == "admin")
    q: dict[str, Any] = {}
    parent_field = LEVELS[kind][0]
    if parent_field:
        if not parent_id:
            raise HTTPException(422, "parent_id requis")
        q[parent_field] = parent_id
        if kind == "questions":  # a linked course shows the questions of its target course
            link = await db.courses.find_one({"_id": oid(parent_id)}, {"link_of": 1}) if ObjectId.is_valid(parent_id) else None
            if link and link.get("link_of"):
                q[parent_field] = link["link_of"]
    if not is_admin:
        q["published"] = True
    docs = await db[kind].find(q).sort("order", 1).to_list(500)
    ck = child_kind(kind)
    out = []
    for d in docs:
        item = content_out(kind, d, with_answers=is_admin)
        if ck:
            cq = {LEVELS[ck][0]: str(d["_id"])}
            if not is_admin:
                cq["published"] = True
            item["children_count"] = await db[ck].count_documents(cq)
        if kind == "themes":  # lets the exam screen hide themes whose QCM are not written yet
            item["questions_count"] = await db.questions.count_documents(
                {"course_id": {"$in": await theme_course_ids(str(d["_id"]))}, "published": True})
        out.append(item)
    return out


@api.get("/content/{kind}/{item_id}")
async def get_content(kind: Kind, item_id: str, user: Optional[dict] = Depends(optional_user)):
    is_admin = bool(user and user.get("role") == "admin")
    doc = await db[kind].find_one({"_id": oid(item_id)})
    if not doc or (not doc.get("published") and not is_admin):
        raise HTTPException(404, "Élément introuvable")
    if kind == "courses" and doc.get("link_of"):
        target = await db.courses.find_one({"_id": oid(doc["link_of"])})
        if target:
            item = {**content_out(kind, target, with_answers=is_admin), "id": str(doc["_id"]), "title": doc.get("title") or target.get("title"),
                    "linked_title": target.get("title"), "subchapter_id": doc.get("subchapter_id"), "link_of": str(target["_id"])}
        else:
            item = content_out(kind, doc, with_answers=is_admin)
    else:
        item = content_out(kind, doc, with_answers=is_admin)
    # breadcrumb
    crumbs = []
    k, d = kind, doc
    while LEVELS[k][0]:
        pf, pk = LEVELS[k]
        d = await db[pk].find_one({"_id": oid(d[pf])})
        if not d:
            break
        crumbs.insert(0, {"kind": pk, "id": str(d["_id"]), "title": d.get("title")})
        k = pk
    item["breadcrumb"] = crumbs
    return item


@api.get("/specialties/{sid}/tree")
async def specialty_tree(sid: str, user: Optional[dict] = Depends(optional_user)):
    """Themes -> chapters -> subchapters -> courses for one specialty (titles only)."""
    is_admin = bool(user and user.get("role") == "admin")
    base = {"specialty_id": sid} if is_admin else {"specialty_id": sid, "published": True}
    proj = {"title": 1, "order": 1, "published": 1, "description": 1, "status": 1, "link_of": 1, "level": 1,
            "theme_id": 1, "chapter_id": 1, "subchapter_id": 1, "specialty_id": 1}
    themes = await db.themes.find(base, proj).sort("order", 1).to_list(500)
    chapters = await db.chapters.find(base, proj).sort("order", 1).to_list(1000)
    subs = await db.subchapters.find(base, proj).sort("order", 1).to_list(2000)
    courses = await db.courses.find(base, proj).sort("order", 1).to_list(5000)
    done = set()
    if user:
        done = set(await db.attempts.distinct("course_id", {"user_id": str(user["_id"]), "finished": True}))

    def s(d, kind):
        return content_out(kind, d, with_answers=False)

    todo = {str(x["_id"]) for x in await db.courses.find({"status": "a_completer", "link_of": {"$exists": False}}, {"_id": 1}).to_list(20000)}

    def build_courses(sub_id):  # a link reports its target's completion and writing status
        return [{**s(c, "courses"), "completed": (c.get("link_of") or str(c["_id"])) in done,
                 **({"status": "a_completer" if c["link_of"] in todo else "ok"} if c.get("link_of") else {})}
                for c in courses if c.get("subchapter_id") == sub_id]

    tree = []
    for t in themes:
        tid = str(t["_id"])
        chs = []
        for c in [c for c in chapters if c.get("theme_id") == tid]:
            cid = str(c["_id"])
            chs.append({**s(c, "chapters"), "subchapters": [
                {**s(sc, "subchapters"), "courses": build_courses(str(sc["_id"]))}
                for sc in subs if sc.get("chapter_id") == cid]})
        tree.append({**s(t, "themes"), "chapters": chs})
    return tree


# ---- quiz / attempts
EXAM_SIZE = 30
EXAM_SECONDS = 30 * 60
REVIEW_SIZE = 20
COURSE_SESSION = 10
PASS_PERCENT = 80


def new_attempt(user: dict, qs: list, **extra) -> dict:
    return {"user_id": str(user["_id"]), "question_ids": [str(q["_id"]) for q in qs], "answers": [],
            "finished": False, "score": 0, "total": len(qs), "created_at": now_iso(), "mode": "course",
            "course_id": None, **extra}


async def theme_course_ids(theme_id: str) -> list[str]:
    ch = [str(c["_id"]) for c in await db.chapters.find({"theme_id": theme_id, "published": True}, {"_id": 1}).to_list(1000)]
    sc = [str(s["_id"]) for s in await db.subchapters.find({"chapter_id": {"$in": ch}, "published": True}, {"_id": 1}).to_list(5000)]
    return [c.get("link_of") or str(c["_id"]) for c in
            await db.courses.find({"subchapter_id": {"$in": sc}, "published": True}, {"_id": 1, "link_of": 1}).to_list(10000)]


@api.post("/attempts")
async def start_attempt(body: StartAttemptIn, user: dict = Depends(current_user)):
    uid = str(user["_id"])
    if body.mode in ("path", "path_exam"):
        return await start_path_attempt(body, user)
    if body.mode == "exam":
        if body.specialty_id:
            spec = await db.specialties.find_one({"_id": oid(body.specialty_id), "published": True})
            if not spec:
                raise HTTPException(404, "Spécialité introuvable")
            themes = await db.themes.find({"specialty_id": body.specialty_id, "published": True}).to_list(50)
            cids = [c for t in themes for c in await theme_course_ids(str(t["_id"]))]
            theme_id, title = None, f"Examen blanc · {spec.get('title', '')} complet"
        else:
            theme = await db.themes.find_one({"_id": oid(body.theme_id or ""), "published": True})
            if not theme:
                raise HTTPException(404, "Thème introuvable")
            cids = await theme_course_ids(str(theme["_id"]))
            theme_id, title = str(theme["_id"]), f"Examen blanc · {theme.get('title', '').split(' — ')[0]}"
            spec = {"_id": theme.get("specialty_id")}
        qs = await db.questions.aggregate([{"$match": {"course_id": {"$in": cids}, "published": True}},
                                           {"$sample": {"size": EXAM_SIZE}}]).to_list(EXAM_SIZE)
        if len(qs) < 5:
            raise HTTPException(400, "Pas encore assez de questions pour un examen blanc")
        doc = new_attempt(user, qs, mode="exam", theme_id=theme_id, course_title=title,
                          specialty_id=str(spec["_id"]) if spec.get("_id") else None, time_limit=EXAM_SECONDS)
    elif body.mode == "review":
        ids = await db.mistakes.aggregate([
            {"$match": {"user_id": uid, "resolved": {"$ne": True}}}, {"$sort": {"created_at": -1}},
            {"$group": {"_id": "$question_id", "at": {"$first": "$created_at"}}}, {"$sort": {"at": -1}},
            {"$limit": REVIEW_SIZE}]).to_list(REVIEW_SIZE)
        qs = await db.questions.find({"_id": {"$in": [oid(i["_id"]) for i in ids]}, "published": True}).to_list(REVIEW_SIZE)
        if not qs:
            raise HTTPException(400, "Aucune erreur à réviser : bravo !")
        doc = new_attempt(user, qs, mode="review", course_title="Révision des erreurs")
    elif body.mode == "challenge":
        ch = await db.challenges.find_one({"code": (body.challenge_code or "").upper()})
        if not ch:
            raise HTTPException(404, "Défi introuvable")
        found = {str(q["_id"]): q for q in await db.questions.find(
            {"_id": {"$in": [oid(i) for i in ch["question_ids"]]}}).to_list(200)}
        qs = [found[i] for i in ch["question_ids"] if i in found]
        if not qs:
            raise HTTPException(400, "Les questions de ce défi ne sont plus disponibles")
        doc = new_attempt(user, qs, mode="challenge", challenge_code=ch["code"], course_id=ch.get("course_id"),
                          course_title=f"Défi · {ch['title']}", specialty_id=ch.get("specialty_id"))
    else:
        course = await db.courses.find_one({"_id": oid(body.course_id or "")})
        if course and course.get("link_of"):
            course = await db.courses.find_one({"_id": oid(course["link_of"])})
            body.course_id = str(course["_id"]) if course else body.course_id
        if not course or (not course.get("published") and user.get("role") != "admin"):
            raise HTTPException(404, "Cours introuvable")
        pool = await db.questions.find({"course_id": body.course_id, "published": True}).to_list(500)
        if not pool:
            raise HTTPException(400, "Aucune question publiée pour ce cours")
        # no immediate repetition: skip the questions of the previous session on this course when the pool allows it
        prev = await db.attempts.find_one({"user_id": uid, "course_id": body.course_id, "mode": "course"},
                                          sort=[("created_at", DESCENDING)])
        seen = set(prev["question_ids"]) if prev else set()
        fresh = [q for q in pool if str(q["_id"]) not in seen]
        random.shuffle(fresh)
        rest = [q for q in pool if str(q["_id"]) in seen]
        random.shuffle(rest)
        qs = (fresh + rest)[:COURSE_SESSION]
        doc = new_attempt(user, qs, course_id=body.course_id, course_title=course.get("title"),
                          specialty_id=course.get("specialty_id"))
    return await save_attempt(doc, qs)


async def save_attempt(doc: dict, qs: list) -> dict:
    random.shuffle(qs)
    doc["question_ids"] = [str(q["_id"]) for q in qs]
    # answer order shuffled per session: perms[qid][displayed index] = stored index
    doc["perms"] = {str(q["_id"]): random.sample(range(len(q.get("options", []))), len(q.get("options", []))) for q in qs}
    res = await db.attempts.insert_one(doc)
    return {"attempt_id": str(res.inserted_id), "course_title": doc["course_title"], "mode": doc["mode"],
            "time_limit": doc.get("time_limit"),
            "questions": [shuffled_out(q, doc["perms"][str(q["_id"])]) for q in qs]}


def shuffled_out(q: dict, perm: list[int]) -> dict:
    out = content_out("questions", q, with_answers=False)
    out["options"] = [out["options"][j] for j in perm]
    return out


def perm_of(a: dict, qid: str, n: int) -> list[int]:
    p = (a.get("perms") or {}).get(qid)
    return p if p and len(p) == n else list(range(n))


async def own_attempt(attempt_id: str, user: dict) -> dict:
    a = await db.attempts.find_one({"_id": oid(attempt_id), "user_id": str(user["_id"])})
    if not a:
        raise HTTPException(404, "Session d'exercice introuvable")
    return a


@api.post("/attempts/{attempt_id}/answer")
async def answer(attempt_id: str, body: AnswerIn, user: dict = Depends(current_user)):
    a = await own_attempt(attempt_id, user)
    if a["finished"]:
        raise HTTPException(400, "Session déjà terminée")
    if body.question_id not in a["question_ids"]:
        raise HTTPException(400, "Question hors de cette session")
    if any(x["question_id"] == body.question_id for x in a["answers"]):
        raise HTTPException(409, "Question déjà répondue")
    q = await db.questions.find_one({"_id": oid(body.question_id)})
    if not q:
        raise HTTPException(404, "Question introuvable")
    if not body.selected or any(i < 0 or i >= len(q.get("options", [])) for i in body.selected):
        raise HTTPException(422, "Réponse invalide")
    perm = perm_of(a, body.question_id, len(q.get("options", [])))
    shown = [q["options"][j] for j in perm]
    correct_idx = sorted(i for i, o in enumerate(shown) if o.get("correct"))
    is_correct = sorted(set(body.selected)) == correct_idx
    if a.get("time_limit"):
        started = datetime.fromisoformat(a["created_at"])
        if (datetime.now(timezone.utc) - started).total_seconds() > a["time_limit"] + 15:
            raise HTTPException(400, "Temps écoulé")
    await db.attempts.update_one({"_id": a["_id"]}, {"$push": {"answers": {
        "question_id": body.question_id, "selected": sorted(set(body.selected)), "correct": is_correct}}})
    if not is_correct:
        await db.mistakes.insert_one({"user_id": str(user["_id"]), "question_id": body.question_id,
                                      "course_id": q.get("course_id"), "prompt": q.get("prompt"),
                                      "selected": sorted(perm[i] for i in body.selected),
                                      "correct_indices": sorted(perm[i] for i in correct_idx),
                                      "resolved": False, "created_at": now_iso()})
    elif a.get("mode") == "review":
        await db.mistakes.update_many({"user_id": str(user["_id"]), "question_id": body.question_id},
                                      {"$set": {"resolved": True}})
    return {"correct": is_correct, "correct_indices": correct_idx, "explanation": q.get("explanation") or ""}


@api.post("/attempts/{attempt_id}/finish")
async def finish_attempt(attempt_id: str, user: dict = Depends(current_user)):
    a = await own_attempt(attempt_id, user)
    score = sum(1 for x in a["answers"] if x["correct"])
    if not a["finished"]:
        await db.attempts.update_one({"_id": a["_id"]}, {"$set": {"finished": True, "score": score, "finished_at": now_iso()}})
        if a.get("mode") in ("path", "path_exam"):
            await record_path_result(a, score, user)
        if a.get("challenge_code"):
            await db.challenges.update_one({"code": a["challenge_code"]}, {"$push": {"participants": {
                "user_id": str(user["_id"]), "pseudo": user.get("pseudo"), "avatar": user.get("avatar"),
                "score": score, "total": a["total"], "at": now_iso()}}})
    return await get_attempt(attempt_id, user)


@api.get("/attempts/{attempt_id}")
async def get_attempt(attempt_id: str, user: dict = Depends(current_user)):
    a = await own_attempt(attempt_id, user)
    qmap = {str(q["_id"]): q for q in await db.questions.find(
        {"_id": {"$in": [ObjectId(i) for i in a["question_ids"]]}}).to_list(200)}
    details = []
    for x in a["answers"]:
        q = qmap.get(x["question_id"], {})
        opts = q.get("options", [])
        opts = [opts[j] for j in perm_of(a, x["question_id"], len(opts))]
        details.append({"question_id": x["question_id"], "prompt": q.get("prompt"), "correct": x["correct"],
                        "selected": x["selected"], "options": opts,
                        "explanation": q.get("explanation") or ""})
    score = sum(1 for x in a["answers"] if x["correct"])
    return {"id": str(a["_id"]), "course_id": a.get("course_id"), "course_title": a.get("course_title"),
            "mode": a.get("mode", "course"), "theme_id": a.get("theme_id"), "challenge_code": a.get("challenge_code"),
            "finished": a["finished"], "score": score, "total": a["total"],
            "percent": round(100 * score / a["total"]) if a["total"] else 0,
            "created_at": a["created_at"], "details": details, "path_passed": a.get("path_passed")}


# ---- challenges (défi binôme)
@api.post("/challenges")
async def create_challenge(body: ChallengeIn, user: dict = Depends(current_user)):
    a = await own_attempt(body.attempt_id, user)
    if not a["finished"]:
        raise HTTPException(400, "Terminez d'abord le QCM")
    if a.get("challenge_code"):
        return {"code": a["challenge_code"]}
    existing = await db.challenges.find_one({"attempt_id": body.attempt_id})
    if existing:
        return {"code": existing["code"]}
    import secrets
    for _ in range(5):
        code = "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(6))
        if not await db.challenges.find_one({"code": code}):
            break
    await db.challenges.insert_one({
        "code": code, "attempt_id": body.attempt_id, "creator_id": str(user["_id"]),
        "creator_pseudo": user.get("pseudo"), "title": (a.get("course_title") or "QCM").replace("Défi · ", ""),
        "course_id": a.get("course_id"), "specialty_id": a.get("specialty_id"), "question_ids": a["question_ids"],
        "participants": [{"user_id": str(user["_id"]), "pseudo": user.get("pseudo"), "avatar": user.get("avatar"),
                          "score": a["score"], "total": a["total"], "at": now_iso()}],
        "created_at": now_iso()})
    return {"code": code}


@api.get("/challenges/{code}")
async def get_challenge(code: str, user: dict = Depends(current_user)):
    ch = await db.challenges.find_one({"code": code.upper()})
    if not ch:
        raise HTTPException(404, "Défi introuvable")
    uid = str(user["_id"])
    best: dict[str, dict] = {}
    for p in ch.get("participants", []):
        if p["user_id"] not in best or p["score"] > best[p["user_id"]]["score"]:
            best[p["user_id"]] = p
    board = sorted(best.values(), key=lambda p: (-p["score"], p["at"]))
    return {"code": ch["code"], "title": ch["title"], "creator_pseudo": ch.get("creator_pseudo"),
            "total": len(ch["question_ids"]), "is_creator": ch["creator_id"] == uid,
            "already_played": uid in best,
            "leaderboard": [{"pseudo": p["pseudo"], "avatar": p.get("avatar"), "score": p["score"], "total": p["total"],
                             "me": p["user_id"] == uid} for p in board]}


@api.get("/me/challenges")
async def my_challenges(user: dict = Depends(current_user)):
    uid = str(user["_id"])
    docs = await db.challenges.find({"participants.user_id": uid}).sort("created_at", -1).to_list(30)
    return [{"code": d["code"], "title": d["title"], "creator_pseudo": d.get("creator_pseudo"),
             "players": len({p["user_id"] for p in d.get("participants", [])})} for d in docs]


# ---- stats & history
WRITTEN_CACHE: dict = {}


async def written_counts() -> dict:
    """Per specialty: courses actually written (own text, or a link whose target is written) — content only changes at startup."""
    if WRITTEN_CACHE:
        return WRITTEN_CACHE
    rows = await db.courses.aggregate([{"$match": {"published": True}}, {"$project": {
        "specialty_id": 1, "link_of": 1, "len": {"$strLenCP": {"$ifNull": ["$content", ""]}}}}]).to_list(10000)
    ok = {str(r["_id"]) for r in rows if r["len"] > 300}
    spec_of = {str(r["_id"]): r["specialty_id"] for r in rows}
    rows = [r for r in rows if not (r.get("link_of") and spec_of.get(r["link_of"]) == r["specialty_id"])]
    WRITTEN_CACHE["_total"] = {}
    for r in rows:
        WRITTEN_CACHE["_total"][r["specialty_id"]] = WRITTEN_CACHE["_total"].get(r["specialty_id"], 0) + 1
    for r in rows:
        w = (r["link_of"] in ok) if r.get("link_of") else str(r["_id"]) in ok
        WRITTEN_CACHE[r["specialty_id"]] = WRITTEN_CACHE.get(r["specialty_id"], 0) + int(w)
    return WRITTEN_CACHE


@api.get("/me/stats")
async def my_stats(user: dict = Depends(current_user)):
    uid = str(user["_id"])
    attempts = await db.attempts.find({"user_id": uid, "finished": True}).to_list(5000)
    answered = sum(len(a["answers"]) for a in attempts)
    correct = sum(sum(1 for x in a["answers"] if x["correct"]) for a in attempts)
    done_courses = {a["course_id"] for a in attempts if a.get("course_id") and a.get("mode", "course") == "course"}
    specs = await db.specialties.find({"published": True}).sort("order", 1).to_list(100)
    per_spec = []
    for s in specs:
        sid = str(s["_id"])
        ids = [str(c["_id"]) for c in await db.courses.find({"specialty_id": sid, "published": True}, {"_id": 1}).to_list(5000)]
        sa = [a for a in attempts if a.get("specialty_id") == sid]
        per_spec.append({"id": sid, "title": s.get("title"), "code": s.get("code"),
                         "total_courses": (await written_counts())["_total"].get(sid, len(ids)), "completed_courses": len(done_courses & set(ids)),
                         "written_courses": (await written_counts()).get(sid, 0),
                         "attempts": len(sa),
                         "accuracy": round(100 * sum(a["score"] for a in sa) / max(1, sum(a["total"] for a in sa)))})
    days = sorted({a["created_at"][:10] for a in attempts}, reverse=True)
    streak, cursor = 0, datetime.now(timezone.utc).date()
    for d in days:
        if d == cursor.isoformat():
            streak += 1
            cursor -= timedelta(days=1)
        elif streak == 0 and d == (cursor - timedelta(days=1)).isoformat():
            streak, cursor = 1, cursor - timedelta(days=2)
        else:
            break
    return {"attempts": len(attempts), "questions_answered": answered, "correct_answers": correct,
            "accuracy": round(100 * correct / answered) if answered else 0,
            "courses_completed": len(done_courses), "mistakes": await db.mistakes.count_documents({"user_id": uid}),
            "to_review": len(await db.mistakes.distinct("question_id", {"user_id": uid, "resolved": {"$ne": True}})),
            "streak_days": streak, "per_specialty": per_spec}


# INCENDIE guides (GTO): seed file name, source key, theme title, description, short label for the path
GTO_GUIDES = [
    ("gto_ete", "GTO-ETE", "Établissements et techniques d'extinction",
     "Ressources en eau, établissements de tuyaux et techniques d'extinction des feux de structures (GTO 2018).", "ETE", "INC"),
    ("gto_mv", "GTO-MV", "Engagement en milieu vicié",
     "Appareils respiratoires, rôles du binôme et du contrôleur, techniques d'engagement et de recherche (GTO 2023).", "ARI", "INC"),
    ("gto_sms", "GTO-SMS", "Sauvetages et mises en sécurité",
     "Matériels de sauvetage, dégagements d'urgence, échelles à mains, LSPCC et moyens élévateurs aériens (GTO 2024).", "SMS", "INC"),
    ("gto_ven", "GTO-VEN", "Ventilation opérationnelle",
     "Ventiler pour protéger, désenfumer ou attaquer le feu, et les situations particulières (GTO 2019).", "VENT", "INC"),
    ("gto_sop", "GTO-SOP", "Sauvegarde opérationnelle",
     "Sécurité en opération, techniques d'auto-sauvetage et sauvetage du sauveteur (GTO 2024).", "SAUV", "INC"),
    ("gdo_str", "GDO-STR", "Interventions sur les incendies de structures",
     "Doctrine : connaissances, prévention, tactique, techniques, sécurité et manœuvres sur feux de structures (GDO).", "GDO", "INC"),
    ("gdo_ssuap", "GDO-SSUAP", "Doctrine SSUAP — secours et soins d'urgence aux personnes",
     "Doctrine : environnement, dangers, sécurité des intervenants, réponse et conduite des opérations SSUAP (GDO).", "SSUAP", "SUAP"),
    ("gdo_sr", "GDO-SR", "Opérations en milieu routier",
     "Doctrine 2025 : véhicules et énergies, dangers, sécurité des intervenants et conduite des opérations routières (GDO).", "SR", "SR"),
    ("gdo_fdf", "GDO-FDF", "Lutte contre les feux de forêts et d'espaces naturels",
     "Matériels, sécurité, établissements, manœuvres en unités organiques et feux tactiques (GTO FDF).", "FDF", "FDF"),
]

# path levels (theme source, short label, group): levels unlock one after the other INSIDE a group; in Spécialités
# every speciality (Secours routier, Feux de forêt, ...) is its own group, open from the start
_ALL_LEVELS = ([("RTN-PSC", "PSC 1", "SUAP"), ("PSE1", "PSE 1", "SUAP"), ("PSE2", "PSE 2", "SUAP")]
               + [(g[1], g[4], g[5]) for g in GTO_GUIDES] + [(f"CAT-{t[0]}-{t[1]}", t[2], t[0]) for t in CAT_THEMES])
PATH_LEVELS: dict = {}
for _src, _short, _cat in _ALL_LEVELS:
    _cat, _group = RECLASS.get(_src, (_cat, _cat if _cat != "SPE" else _src))
    PATH_LEVELS.setdefault(_cat, []).append((_src, _short, _group))
# Gestes qui sauvent opens the SUAP path (users already engaged in PSC before this order keep their access: suap_legacy);
# Spécialités starts with Secours routier then Feux de forêt
PATH_LEVELS["SUAP"].sort(key=lambda lv: lv[0] != "CAT-SUAP-GQS")
PATH_LEVELS["SPE"].sort(key=lambda lv: {"SR": 0, "FDF": 1}.get(lv[2], 2))


# ---- parcours (path): own storage (path_progress / path_levels), never fed by the free "Cours" QCMs
HEARTS_MAX = 5
HEART_REGEN_SECONDS = 2 * 3600


async def hearts_state(user: dict) -> dict:
    """Lazy regeneration: +1 heart every 2 h counted from hearts_at (persisted timestamp)."""
    now = datetime.now(timezone.utc)
    hearts = user.get("hearts", HEARTS_MAX)
    if "hearts" not in user:
        await db.users.update_one({"_id": user["_id"]}, {"$set": {"hearts": HEARTS_MAX}})
    at = datetime.fromisoformat(user["hearts_at"]) if user.get("hearts_at") else now
    if hearts < HEARTS_MAX:
        gained = int((now - at).total_seconds() // HEART_REGEN_SECONDS)
        if gained:
            hearts = min(HEARTS_MAX, hearts + gained)
            at = at + timedelta(seconds=gained * HEART_REGEN_SECONDS)
            await db.users.update_one({"_id": user["_id"]}, {"$set": {"hearts": hearts, "hearts_at": at.isoformat()}})
    nxt = None if hearts >= HEARTS_MAX else max(0, int(HEART_REGEN_SECONDS - (now - at).total_seconds()))
    return {"hearts": hearts, "max": HEARTS_MAX, "next_in": nxt, "regen_seconds": HEART_REGEN_SECONDS}


@api.get("/me/hearts")
async def my_hearts(user: dict = Depends(current_user)):
    return await hearts_state(user)


async def path_state(uid: str, category: str = "SUAP") -> list[dict]:
    spec = await db.specialties.find_one({"code": category})
    if not spec or category not in PATH_LEVELS:
        return []
    themes = await db.themes.find({"specialty_id": str(spec["_id"]), "published": True}).to_list(100)

    def find(key):
        if not key.startswith("PSE"):
            return next((t for t in themes if t.get("source") == key), None)
        return next((t for t in themes if t.get("source") == "RTN-PSE" and t.get("title", "").replace(" ", "").startswith(key)), None)

    done = set(await db.path_progress.distinct("course_id", {"user_id": uid, "validated": True}))
    todo = {str(x["_id"]) for x in await db.courses.find({"status": "a_completer", "link_of": {"$exists": False}}, {"_id": 1}).to_list(20000)}
    lv_docs = {d["theme_id"]: d for d in await db.path_levels.find({"user_id": uid}).to_list(20)}
    legacy = category == "SUAP" and bool((await db.users.find_one({"_id": oid(uid)}, {"suap_legacy": 1}) or {}).get("suap_legacy"))
    levels, chain = [], {}
    for key, short, group in PATH_LEVELS[category]:
        t = find(key)
        if not t:
            continue
        unlocked = chain.get(group, True)
        tid = str(t["_id"])
        chapters = await db.chapters.find({"theme_id": tid, "published": True}).sort("order", 1).to_list(100)
        chs, prev_ok, seen_targets = [], unlocked, set()  # one entry per shared course in a level
        for c in chapters:
            sc = [str(x["_id"]) for x in await db.subchapters.find({"chapter_id": str(c["_id"]), "published": True}, {"_id": 1}).sort("order", 1).to_list(100)]
            cs = await db.courses.find({"subchapter_id": {"$in": sc}, "published": True},
                                       {"_id": 1, "subchapter_id": 1, "order": 1, "title": 1, "link_of": 1}).to_list(1000)
            # courses still to write (own status, or the target's for a linked course) are not in the path yet
            cs = [x for x in cs if (x.get("link_of") or str(x["_id"])) not in todo]
            cs = [x for x in cs if not x.get("link_of") or x["link_of"] not in seen_targets and not seen_targets.add(x["link_of"])]
            cs.sort(key=lambda x: (sc.index(x["subchapter_id"]), x.get("order", 0)))
            items = []
            for x in cs:
                cid = str(x["_id"])
                ok = (x.get("link_of") or cid) in done  # a linked course shares the progress of its target
                items.append({"id": cid, "title": x.get("title"), "done": ok, "unlocked": prev_ok})
                prev_ok = prev_ok and ok
            cids = [i["id"] for i in items]
            if not cids:
                continue
            chs.append({"id": str(c["_id"]), "title": c.get("title"), "total": len(cids), "done": sum(1 for i in items if i["done"]),
                        "next_course_id": next((i["id"] for i in items if not i["done"]), cids[0]),
                        "courses": items})
        if not chs:
            continue  # theme whose courses are all still to write: not in the path yet
        chain.setdefault(group, True)
        lv = lv_docs.get(tid, {})
        validated = unlocked and bool(lv.get("validated"))
        levels.append({"theme_id": tid, "short": short, "title": t.get("title"), "chapters": chs,
                       "group": GROUP_TITLES.get(group) if category == "SPE" else None,
                       "unlocked": unlocked, "validated": validated, "best_exam": lv.get("best", 0),
                       "exam_unlocked": prev_ok})
        if not (legacy and key == "CAT-SUAP-GQS"):  # legacy PSC learners are not locked behind the new first level
            chain[group] = unlocked and validated
    return levels


@api.get("/me/path")
async def my_path(category: str = "SUAP", user: dict = Depends(current_user)):
    """SUAP path GQS -> PSC 1 -> PSE 1 -> PSE 2 -> SSUAP (earlier PSC learners: suap_legacy, not locked behind GQS). Each course is validated by a path QCM >= PASS_PERCENT, in order;
    the level is validated by its validation exam >= PASS_PERCENT; the next level unlocks only then."""
    return {"levels": await path_state(str(user["_id"]), category.upper()), "pass_percent": PASS_PERCENT,
            "hearts": await hearts_state(user)}


async def start_path_attempt(body: StartAttemptIn, user: dict) -> dict:
    uid = str(user["_id"])
    levels = [lv for cat in PATH_LEVELS for lv in await path_state(uid, cat)]
    if body.mode == "path":
        level = next((lv for lv in levels for c in lv["chapters"] for x in c["courses"] if x["id"] == body.course_id), None)
        item = next((x for c in (level or {}).get("chapters", []) for x in c["courses"] if x["id"] == body.course_id), None)
        if not level or not item:
            raise HTTPException(404, "Ce cours ne fait pas partie du parcours")
        if not level["unlocked"] or not item["unlocked"]:
            raise HTTPException(403, "Épreuve verrouillée : validez d'abord l'épreuve précédente du parcours")
    else:
        level = next((lv for lv in levels if lv["theme_id"] == body.theme_id), None)
        if not level:
            raise HTTPException(404, "Niveau introuvable")
        if not level["unlocked"] or not level["exam_unlocked"]:
            raise HTTPException(403, "Épreuve verrouillée : validez d'abord tous les cours de ce niveau")
    h = await hearts_state(user)
    if h["hearts"] <= 0:
        raise HTTPException(403, {"code": "no_hearts", "message": "Plus de cœurs disponibles", "next_in": h["next_in"]})
    if body.mode == "path":
        course = await db.courses.find_one({"_id": oid(body.course_id)})
        if course.get("link_of"):  # progress is recorded on the target course, valid in every category
            course = await db.courses.find_one({"_id": oid(course["link_of"])})
            body.course_id = str(course["_id"])
        pool = await db.questions.find({"course_id": body.course_id, "published": True}).to_list(500)
        if not pool:
            raise HTTPException(400, "Aucune question publiée pour ce cours")
        prev = await db.attempts.find_one({"user_id": uid, "course_id": body.course_id, "mode": "path"}, sort=[("created_at", DESCENDING)])
        seen = set(prev["question_ids"]) if prev else set()
        fresh = [q for q in pool if str(q["_id"]) not in seen]
        rest = [q for q in pool if str(q["_id"]) in seen]
        random.shuffle(fresh)
        random.shuffle(rest)
        qs = (fresh + rest)[:COURSE_SESSION]
        doc = new_attempt(user, qs, mode="path", course_id=body.course_id, theme_id=level["theme_id"],
                          course_title=f"Parcours · {course.get('title')}", specialty_id=course.get("specialty_id"))
    else:
        cids = await theme_course_ids(level["theme_id"])
        qs = await db.questions.aggregate([{"$match": {"course_id": {"$in": cids}, "published": True}},
                                           {"$sample": {"size": EXAM_SIZE}}]).to_list(EXAM_SIZE)
        if len(qs) < 5:
            raise HTTPException(400, "Pas encore assez de questions pour cette validation")
        doc = new_attempt(user, qs, mode="path_exam", theme_id=level["theme_id"], course_title=f"Validation {level['short']}",
                          time_limit=EXAM_SECONDS)
    # the heart is staked when the test starts (quitting does not avoid the loss) and given back if passed;
    # atomic decrement so two simultaneous starts cannot both use the last heart
    staked = await db.users.update_one({"_id": user["_id"], "hearts": {"$gte": 1}}, {"$inc": {"hearts": -1}})
    if not staked.modified_count:
        raise HTTPException(403, {"code": "no_hearts", "message": "Plus de cœurs disponibles", "next_in": h["next_in"]})
    if h["hearts"] >= HEARTS_MAX:
        await db.users.update_one({"_id": user["_id"]}, {"$set": {"hearts_at": now_iso()}})
    doc["heart_staked"] = True
    return await save_attempt(doc, qs)


async def change_hearts(user: dict, delta: int) -> None:
    h = await hearts_state(await db.users.find_one({"_id": user["_id"]}))
    upd = {"hearts": max(0, min(HEARTS_MAX, h["hearts"] + delta))}
    if delta < 0 and h["hearts"] >= HEARTS_MAX:
        upd["hearts_at"] = now_iso()  # regen timer starts at the first lost heart
    await db.users.update_one({"_id": user["_id"]}, {"$set": upd})


async def record_path_result(a: dict, score: int, user: dict) -> None:
    pct = round(100 * score / a["total"]) if a["total"] else 0
    passed = pct >= PASS_PERCENT
    uid = str(user["_id"])
    coll, key = (db.path_progress, {"user_id": uid, "course_id": a["course_id"]}) if a["mode"] == "path" \
        else (db.path_levels, {"user_id": uid, "theme_id": a["theme_id"]})
    prev = await coll.find_one(key) or {}
    await coll.update_one(key, {"$set": {"best": max(pct, prev.get("best", 0)), "validated": bool(prev.get("validated")) or passed,
                                         "updated_at": now_iso()}}, upsert=True)
    await db.attempts.update_one({"_id": a["_id"]}, {"$set": {"path_passed": passed}})
    a["path_passed"] = passed
    if passed and a.get("heart_staked"):
        await change_hearts(user, +1)
    elif not passed and not a.get("heart_staked"):
        await change_hearts(user, -1)


@api.get("/me/history")
async def my_history(limit: int = Query(50, ge=1, le=200), user: dict = Depends(current_user)):
    docs = await db.attempts.find({"user_id": str(user["_id"]), "finished": True}).sort("created_at", -1).to_list(limit)
    return [{"id": str(a["_id"]), "course_id": a.get("course_id"), "course_title": a.get("course_title"),
             "mode": a.get("mode", "course"), "score": a["score"], "total": a["total"],
             "percent": round(100 * a["score"] / a["total"]) if a["total"] else 0,
             "created_at": a["created_at"]} for a in docs]


@api.get("/me/mistakes")
async def my_mistakes(limit: int = Query(30, ge=1, le=200), user: dict = Depends(current_user)):
    docs = await db.mistakes.find({"user_id": str(user["_id"])}).sort("created_at", -1).to_list(limit)
    return [{"id": str(d["_id"]), "prompt": d.get("prompt"), "course_id": d.get("course_id"),
             "created_at": d["created_at"]} for d in docs]


# ---- admin
FIELDS = {
    "specialties": ["title", "description", "code", "image_url"],
    "themes": ["title", "description"],
    "chapters": ["title", "description"],
    "subchapters": ["title", "description"],
    "courses": ["title", "description", "content", "source_doc"],
    "questions": ["prompt", "options", "explanation"],
}


def validate_payload(kind: str, body: ContentIn) -> dict:
    data = {f: getattr(body, f) for f in FIELDS[kind]}
    if kind == "questions":
        if not (body.prompt or "").strip():
            raise HTTPException(422, "L'intitulé de la question est requis")
        opts = body.options or []
        if len(opts) < 2:
            raise HTTPException(422, "Au moins 2 réponses sont requises")
        if not any(o.correct for o in opts):
            raise HTTPException(422, "Au moins une bonne réponse est requise")
        data["options"] = [o.model_dump() for o in opts]
    elif not (body.title or "").strip():
        raise HTTPException(422, "Le titre est requis")
    data["order"] = body.order
    data["published"] = body.published
    return data


@api.post("/admin/content/{kind}")
async def admin_create(kind: Kind, body: ContentIn, _: dict = Depends(admin_user)):
    data = validate_payload(kind, body)
    pf, pk = LEVELS[kind]
    if pf:
        parent = await db[pk].find_one({"_id": oid(body.parent_id or "")})
        if not parent:
            raise HTTPException(422, "Parent introuvable")
        data[pf] = body.parent_id
        data["specialty_id"] = body.parent_id if pk == "specialties" else parent.get("specialty_id")
    data["created_at"] = now_iso()
    res = await db[kind].insert_one(data)
    WRITTEN_CACHE.clear()
    if kind == "specialties":
        await db.specialties.update_one({"_id": res.inserted_id}, {"$set": {"specialty_id": str(res.inserted_id)}})
    return content_out(kind, await db[kind].find_one({"_id": res.inserted_id}), with_answers=True)


@api.put("/admin/content/{kind}/{item_id}")
async def admin_update(kind: Kind, item_id: str, body: ContentIn, _: dict = Depends(admin_user)):
    data = validate_payload(kind, body)
    data["updated_at"] = now_iso()
    res = await db[kind].update_one({"_id": oid(item_id)}, {"$set": data})
    WRITTEN_CACHE.clear()  # "cours rédigés" counts follow every admin write
    if not res.matched_count:
        raise HTTPException(404, "Élément introuvable")
    return content_out(kind, await db[kind].find_one({"_id": oid(item_id)}), with_answers=True)


@api.patch("/admin/content/{kind}/{item_id}/publish")
async def admin_publish(kind: Kind, item_id: str, published: bool = Query(...), _: dict = Depends(admin_user)):
    res = await db[kind].update_one({"_id": oid(item_id)}, {"$set": {"published": published}})
    WRITTEN_CACHE.clear()
    if not res.matched_count:
        raise HTTPException(404, "Élément introuvable")
    return {"id": item_id, "published": published}


@api.delete("/admin/content/{kind}/{item_id}")
async def admin_delete(kind: Kind, item_id: str, _: dict = Depends(admin_user)):
    ck = child_kind(kind)
    if ck and await db[ck].count_documents({LEVELS[ck][0]: item_id}):
        raise HTTPException(409, "Supprimez d'abord les éléments enfants")
    res = await db[kind].delete_one({"_id": oid(item_id)})
    WRITTEN_CACHE.clear()
    if not res.deleted_count:
        raise HTTPException(404, "Élément introuvable")
    return {"deleted": True}


@api.get("/admin/users")
async def admin_users(search: str = "", _: dict = Depends(admin_user)):
    q = {"$or": [{"email": {"$regex": re.escape(search), "$options": "i"}},
                 {"pseudo": {"$regex": re.escape(search), "$options": "i"}}]} if search else {}
    users = await db.users.find(q).sort("created_at", -1).to_list(500)
    out = []
    for u in users:
        item = UserOut.from_mongo(u).model_dump()
        item["attempts"] = await db.attempts.count_documents({"user_id": str(u["_id"]), "finished": True})
        out.append(item)
    return out


@api.get("/admin/overview")
async def admin_overview(_: dict = Depends(admin_user)):
    counts = {k: await db[k].count_documents({}) for k in LEVELS}
    return {"users": await db.users.count_documents({}),
            "attempts": await db.attempts.count_documents({"finished": True}), "counts": counts}


app.include_router(api)
# Static seed assets (pages of the official RTN PSE, with tables and illustrations)
from fastapi.staticfiles import StaticFiles  # noqa: E402
app.mount("/api/static", StaticFiles(directory=ROOT_DIR / "static"), name="static")
app.add_middleware(CORSMiddleware, allow_credentials=False, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# ---------------------------------------------------------------- seed
SUAP_DESC = ("Secours d'urgence et d'assistance aux personnes : bilans, gestes de secours, "
             "prise en charge des victimes.")
SOURCES = {
    "RTN-PSE": "Référentiel technique national de premiers secours en équipe, édition juillet 2026, DGSCGC",
    "RTN-PSC": "Référentiel technique national de premiers secours citoyen, édition juillet 2026, DGSCGC",
    "GTO-ETE": "Guide de techniques opérationnelles « Établissements et techniques d'extinction », 29 août 2018, DGSCGC",
    "GDO-STR": "Guide de doctrine opérationnelle « Interventions sur les incendies de structures », version du 16 avril 2018, DGSCGC",
    "GDO-SSUAP": "Guide de doctrine opérationnelle « Secours et soins d'urgence aux personnes », V1.1, novembre 2022, DGSCGC",
    "GDO-SR": "Guide de doctrine opérationnelle « Opérations en milieu routier », 2025, DGSCGC",
    "GDO-FDF": "Guide de techniques opérationnelles « Lutte contre les feux de forêts et d'espaces naturels », 1re édition, février 2021, DGSCGC",
    "GTO-MV": "Guide de techniques opérationnelles « Engagement en milieu vicié », 2e édition, septembre 2023, DGSCGC",
    "GTO-SMS": "Guide de techniques opérationnelles « Sauvetages et mises en sécurité », version 2, 2024, DGSCGC",
    "GTO-VEN": "Guide de techniques opérationnelles « Ventilation opérationnelle », avril 2019, DGSCGC",
    "GTO-SOP": "Guide de techniques opérationnelles « Sauvegarde opérationnelle », 1re édition, février 2024, DGSCGC",
}
DEFAULT_SPECIALTIES = [
    ("SUAP", "SUAP", SUAP_DESC),
    ("INCENDIE", "INC", "Lutte contre l'incendie : établissements et extinction, milieux viciés, sauvetages, ventilation et sauvegarde opérationnelle."),
]


async def seed() -> None:
    email, pw = os.environ.get("ADMIN_EMAIL"), os.environ.get("ADMIN_PASSWORD")
    if email and pw:
        existing = await db.users.find_one({"email": email.lower()})
        if not existing:
            await db.users.insert_one({"email": email.lower(), "password_hash": hash_pw(pw), "pseudo": "Admin",
                                       "statut": "autre", "avatar": "shield-account", "role": "admin",
                                       "created_at": now_iso()})
        elif existing.get("role") != "admin":
            await db.users.update_one({"_id": existing["_id"]}, {"$set": {"role": "admin"}})
    if await db.specialties.count_documents({}) == 0:
        for i, (title, code, desc) in enumerate(DEFAULT_SPECIALTIES):
            res = await db.specialties.insert_one({"title": title, "code": code, "description": desc,
                                                   "image_url": None, "order": i, "published": True,
                                                   "created_at": now_iso()})
            await db.specialties.update_one({"_id": res.inserted_id}, {"$set": {"specialty_id": str(res.inserted_id)}})


@app.on_event("startup")
async def startup():
    app.state.index_task = asyncio.create_task(ensure_indexes())
    await seed()
    await seed_pse()
    await seed_pse_ai()
    await seed_pse_pages()
    await seed_psc()
    await seed_gto()
    await seed_catalog()
    await seed_catalog_content()
    await seed_refs_extra()
    await migrate_gqs_first()
    await seed_qcm_extra()
    await migrate_texts()
    await seed_videos()
    await seed_schemas()


async def seed_schemas() -> None:
    """One step-by-step schema per manoeuvre (pictograms, equipment, roles, vigilance), keyed "<source>:<code>"."""
    path = ROOT_DIR / "seeds" / "schemas_extra.json"
    if not path.exists():
        return
    import json
    for key, schemas in json.loads(path.read_text(encoding="utf-8")).items():
        source, code = key.split(":", 1)
        await db.courses.update_one({"source": source, "code": code}, {"$set": {"schemas": schemas}})


async def seed_videos() -> None:
    """Attach the official YouTube videos (PSE 1 / PSE 2 playlists) to their PSE course, by fiche code."""
    path = ROOT_DIR / "seeds" / "videos.json"
    if not path.exists():
        return
    import json
    for code, vids in json.loads(path.read_text(encoding="utf-8")).items():
        vids = [{**v, "owner": "la Sécurité civile"} for v in vids]
        await db.courses.update_one({"source": "RTN-PSE", "code": code}, {"$set": {"videos": vids}})
    psc = ROOT_DIR / "seeds" / "videos_psc.json"
    if psc.exists():
        for code, vids in json.loads(psc.read_text(encoding="utf-8")).items():
            await db.courses.update_one({"source": "RTN-PSC", "code": code}, {"$set": {"videos": vids}})


async def migrate_texts() -> None:
    """SUAP full name + a citable source on every imported course."""
    await db.specialties.update_one({"code": "SUAP"}, {"$set": {"description": SUAP_DESC}})
    await db.specialties.update_one({"code": "INC"}, {"$set": {"description": DEFAULT_SPECIALTIES[1][2]}})
    for src, label in SOURCES.items():
        await db.courses.update_many({"source": src, "source_doc": {"$exists": False}}, {"$set": {"source_doc": label}})


async def seed_qcm_extra() -> None:
    """Add the extra generated QCM (target >= 20 per course) once per course, tracked by qx_n."""
    path = ROOT_DIR / "seeds" / "qcm_extra.json"
    if not path.exists():
        return
    import json
    data = json.loads(path.read_text(encoding="utf-8"))
    added = 0
    for key, qs in data.items():
        src, code = key.split(":", 1)
        course = await db.courses.find_one({"source": f"RTN-{src}", "code": code}, {"_id": 1, "specialty_id": 1, "qx_n": 1})
        if not course or course.get("qx_n") == len(qs):
            continue
        cid = str(course["_id"])
        await db.questions.delete_many({"course_id": cid, "source": "QCM-EXTRA"})
        await db.questions.insert_many([{"prompt": q["prompt"], "options": q["options"], "explanation": q["explanation"],
                                         "order": 100 + i, "published": True, "course_id": cid,
                                         "specialty_id": course.get("specialty_id"), "source": "QCM-EXTRA",
                                         "created_at": now_iso()} for i, q in enumerate(qs)])
        await db.courses.update_one({"_id": course["_id"]}, {"$set": {"qx_n": len(qs)}})
        added += 1
    if added:
        logger.info("Added extra QCM to %s courses", added)


async def seed_psc() -> None:
    """Import the PSC (Premiers secours citoyen) theme into SUAP once: courses, schemas, QCM, official pages."""
    if await db.themes.find_one({"source": "RTN-PSC"}):
        return
    seeds = ROOT_DIR / "seeds"
    suap = await db.specialties.find_one({"code": "SUAP"})
    if not suap or not (seeds / "psc_rtn.json").exists():
        return
    import json
    data = json.loads((seeds / "psc_rtn.json").read_text(encoding="utf-8"))
    ai = json.loads((seeds / "psc_ai.json").read_text(encoding="utf-8"))
    sid = str(suap["_id"])
    base = {"published": True, "source": "RTN-PSC", "specialty_id": sid, "created_at": now_iso()}
    tid = str((await db.themes.insert_one({**base, "order": -1, "title": "PSC — Premiers secours citoyen",
                                           "description": "Les gestes qui sauvent pour tous : protéger, alerter, "
                                                          "secourir. Référentiel national PSC (juillet 2026)."})).inserted_id)
    types = {"AC": "Apports de connaissances", "PR": "Procédures", "FT": "Fiches techniques"}
    for c_order, (num, ch_title) in enumerate(data["chapters"].items()):
        ch_f = [f for f in data["fiches"] if f["chapter"] == num]
        cid = str((await db.chapters.insert_one({**base, "title": ch_title, "description": "", "order": c_order,
                                                 "theme_id": tid})).inserted_id)
        for s_order, typ in enumerate([t for t in types if any(f["type"] == t for f in ch_f)]):
            scid = str((await db.subchapters.insert_one({**base, "title": types[typ], "description": "",
                                                         "order": s_order, "chapter_id": cid})).inserted_id)
            for i, f in enumerate([f for f in ch_f if f["type"] == typ]):
                item = ai.get(f["code"], {})
                course_id = str((await db.courses.insert_one({
                    **base, "title": f["title"], "order": i, "subchapter_id": scid, "code": f["code"],
                    "description": f"Fiche {f['code']} · Référentiel PSC (mise à jour {f['date']})",
                    "content": item.get("essentiel", ""), "schema": item.get("schema"), "pages": f["pages"],
                    "pages_dir": "psc", "ai_v": PSE_AI_VERSION})).inserted_id)
                qs = [{"prompt": q["prompt"], "options": q["options"], "explanation": q["explanation"], "order": k,
                       "published": True, "course_id": course_id, "specialty_id": sid, "source": "RTN-PSC",
                       "created_at": now_iso()} for k, q in enumerate(item.get("questions", []))]
                if qs:
                    await db.questions.insert_many(qs)
    logger.info("Seeded PSC theme")


async def seed_gto() -> None:
    """Import each GTO/GDO guide once as a theme of its specialty: chapters -> subchapters -> courses (schema, QCM, pages)."""
    import json
    for order, (name, source, title, desc, _short, cat) in enumerate(GTO_GUIDES):
        spec = await db.specialties.find_one({"code": cat})
        if not spec:
            continue
        sid = str(spec["_id"])
        if cat == "SUAP":
            order += 10  # after PSC / PSE
        seeds = ROOT_DIR / "seeds"
        if await db.themes.find_one({"source": source}) or not (seeds / f"{name}_ai.json").exists():
            continue
        data = json.loads((seeds / f"{name}.json").read_text(encoding="utf-8"))
        ai = json.loads((seeds / f"{name}_ai.json").read_text(encoding="utf-8"))
        if any(f["code"] not in ai for ch in data["chapters"] for f in ch["fiches"]):
            continue  # generation still running: seed only a complete guide
        base = {"published": True, "source": source, "specialty_id": sid, "created_at": now_iso()}
        tid = str((await db.themes.insert_one({**base, "order": order, "title": title, "description": desc})).inserted_id)
        for c_order, ch in enumerate(data["chapters"]):
            cid = str((await db.chapters.insert_one({**base, "title": ch["title"], "description": "", "order": c_order,
                                                     "theme_id": tid})).inserted_id)
            # same layout as SUAP: a "Généralités" subchapter for the overview fiche, then the technical fiches
            groups = [("Généralités", [f for f in ch["fiches"] if f["code"].endswith("-GEN")]),
                      ("Fiches techniques", [f for f in ch["fiches"] if not f["code"].endswith("-GEN")])]
            for s_order, (st, fiches) in enumerate([g for g in groups if g[1]]):
                scid = str((await db.subchapters.insert_one({**base, "title": st, "description": "", "order": s_order,
                                                             "chapter_id": cid})).inserted_id)
                for i, f in enumerate(fiches):
                    item = ai.get(f["code"])
                    if not item:
                        continue
                    course_id = str((await db.courses.insert_one({
                        **base, "title": f["title"], "order": i, "subchapter_id": scid, "code": f["code"],
                        "description": f"{'GTO' if source == 'GDO-FDF' else source.split('-')[0]} « {title} » · pages {f['pages'][0]} à {f['pages'][-1]}",
                        "content": item["essentiel"], "schema": item.get("schema"), "pages": f["pages"],
                        "pages_dir": source.lower(), "source_doc": SOURCES[source], "ai_v": PSE_AI_VERSION})).inserted_id)
                    await db.questions.insert_many([
                        {"prompt": q["prompt"], "options": q["options"], "explanation": q["explanation"], "order": k,
                         "published": True, "course_id": course_id, "specialty_id": sid, "source": source,
                         "created_at": now_iso()} for k, q in enumerate(item["questions"])])
        logger.info("Seeded GTO theme %s", source)


async def seed_catalog() -> None:
    """Full catalogue (inventory DGSCGC): categories, then each theme once -> chapters -> sub-chapters -> courses.
    Courses start as "a_completer" with their official references; content lots fill them (seeds/catalog_ai.json).
    Themes with link sources reuse existing courses (link_of) instead of duplicating text, QCM or progress."""
    import json
    seeds = ROOT_DIR / "seeds"
    plan = json.loads((seeds / "catalog_plan.json").read_text(encoding="utf-8")) if (seeds / "catalog_plan.json").exists() else {}
    docs = json.loads((seeds / "catalog_docs.json").read_text(encoding="utf-8"))
    for order, (code, name, desc) in enumerate(CAT_LIST):
        if not await db.specialties.find_one({"code": code}) and name:
            await db.specialties.insert_one({"title": name, "code": code, "description": desc, "published": True,
                                             "order": order, "created_at": now_iso()})
        await db.specialties.update_one({"code": code}, {"$set": {"order": order}})
    for t_order, (cat, code, _short, title, desc, dids, links) in sorted(enumerate(CAT_THEMES), key=lambda x: bool(x[1][6])):
        source = f"CAT-{cat}-{code}"
        if await db.themes.find_one({"source": source}) or (dids and f"{cat}-{code}" not in plan):
            continue
        if [ls for ls in links if not await db.themes.find_one({"source": ls})]:
            continue
        spec = await db.specialties.find_one({"code": cat})
        base = {"published": True, "source": source, "specialty_id": str(spec["_id"]), "created_at": now_iso()}
        tid = str((await db.themes.insert_one({**base, "order": 100 + t_order, "title": title, "description": desc})).inserted_id)
        if links:
            c_order = 0
            for ls in links:
                lt = await db.themes.find_one({"source": ls})
                for ch in await db.chapters.find({"theme_id": str(lt["_id"])}).sort("order", 1).to_list(200):
                    cid = str((await db.chapters.insert_one({**base, "title": ch["title"], "description": f"Repris de « {lt['title']} »",
                                                             "order": c_order, "theme_id": tid})).inserted_id)
                    c_order += 1
                    for sc in await db.subchapters.find({"chapter_id": str(ch["_id"])}).sort("order", 1).to_list(200):
                        scid = str((await db.subchapters.insert_one({**base, "title": sc["title"], "description": "",
                                                                     "order": sc.get("order", 0), "chapter_id": cid})).inserted_id)
                        for co in await db.courses.find({"subchapter_id": str(sc["_id"])}).sort("order", 1).to_list(500):
                            tgt = co.get("link_of") or str(co["_id"])
                            await db.courses.insert_one({**base, "title": co["title"], "order": co.get("order", 0), "subchapter_id": scid,
                                                         "code": co.get("code"), "link_of": tgt, "status": co.get("status")})
            continue
        placeholder = {"chapters": [{"code": "GEN", "title": "Présentation", "subchapters": [{"code": "GEN", "title": "Généralités", "courses": [
            {"code": "EMP", "title": title, "docs": [], "note": "Référentiel non fourni dans l'inventaire : contenu à compléter"}]}]}]}
        for c_order, ch in enumerate(plan.get(f"{cat}-{code}", placeholder)["chapters"]):
            cid = str((await db.chapters.insert_one({**base, "title": ch["title"], "description": "", "order": c_order,
                                                     "theme_id": tid})).inserted_id)
            for s_order, sc in enumerate(ch["subchapters"]):
                scid = str((await db.subchapters.insert_one({**base, "title": sc["title"], "description": "", "order": s_order,
                                                             "chapter_id": cid})).inserted_id)
                for i, co in enumerate(sc["courses"]):
                    refs = [{"doc": d, "title": docs[d]["title"], "type": docs[d]["type"], "url": docs[d]["url"],
                             "status": docs[d]["status"], "pages": (co.get("pages") or {}).get(d)} for d in co.get("docs", []) if d in docs]
                    await db.courses.insert_one({**base, "title": co["title"], "order": i, "subchapter_id": scid,
                                                 "code": f"{ch['code']}-{sc['code']}-{co['code']}", "level": co.get("level") or "",
                                                 "status": "a_completer", "references": refs, "note": co.get("note") or "",
                                                 "content": "", "description": "" if refs else "Document à fournir"})
        logger.info("Seeded catalogue theme %s", source)


async def migrate_gqs_first() -> None:
    """Once: users who had started or validated a PSC course before GQS became the first SUAP level keep PSC and the rest unlocked."""
    if await db.meta.find_one({"_id": "gqs_first"}):
        return
    psc = [str(c["_id"]) for c in await db.courses.find({"source": "RTN-PSC"}, {"_id": 1}).to_list(500)]
    uids = set(await db.path_progress.distinct("user_id", {"course_id": {"$in": psc}})) | \
        set(await db.attempts.distinct("user_id", {"course_id": {"$in": psc}}))
    if uids:
        await db.users.update_many({"_id": {"$in": [oid(u) for u in uids if ObjectId.is_valid(u)]}}, {"$set": {"suap_legacy": True}})
    await db.meta.insert_one({"_id": "gqs_first", "users": len(uids), "at": now_iso()})
    logger.info("GQS-first migration: %d legacy users", len(uids))


async def seed_refs_extra() -> None:
    """Complementary references on EXISTING courses (logigrammes PSC/PSE, PIO on incendies de structures): added, never replacing."""
    import json
    path = ROOT_DIR / "seeds" / "refs_extra.json"
    if not path.exists():
        return
    for key, e in json.loads(path.read_text(encoding="utf-8")).items():
        source, code = key.split(":", 1)
        for c in await db.courses.find({"source": source, "code": code}, {"references": 1}).to_list(10):
            refs = [r for r in c.get("references") or [] if r["doc"] not in {x["doc"] for x in e["references"]}]
            await db.courses.update_one({"_id": c["_id"]}, {"$set": {"references": refs + e["references"], "extra_pages": e["extra_pages"]}})


def catalog_markdown(r: dict) -> str:
    """10-part model: objectives, knowledge, procedures, technical sheet, vigilance, key points (references,
    partnership and QCM are rendered by the course screen)."""
    out = ["# Objectifs d'apprentissage", *[f"- {x}" for x in r.get("objectifs", [])],
           "# Apports de connaissances", r.get("connaissances", "").strip()]
    if r.get("procedure", "").strip():
        out += ["# Procédures et conduites à tenir", r["procedure"].strip()]
    if r.get("fiche_technique", "").strip():
        out += ["# Fiche technique : gestes et matériels", r["fiche_technique"].strip()]
    out += ["# Erreurs fréquentes et points de vigilance", *[f"- {x}" for x in r.get("vigilance", [])],
            "# À retenir", *[f"- {x}" for x in r.get("a_retenir", [])]]
    return "\n".join(out)


async def seed_catalog_content() -> None:
    """Content lots: merge duplicate subjects (absorbed course -> link to the kept one, references united) and write
    the kept courses (seeds/catalog_ai.json): content, schemas, >= 20 QCM; status leaves "a_completer"."""
    import json
    seeds = ROOT_DIR / "seeds"
    merges = json.loads((seeds / "catalog_merge.json").read_text(encoding="utf-8")) if (seeds / "catalog_merge.json").exists() else {}
    try:  # the generator may be writing the file right now: retried at the next start
        ai = json.loads((seeds / "catalog_ai.json").read_text(encoding="utf-8")) if (seeds / "catalog_ai.json").exists() else {}
    except ValueError:
        ai = {}

    async def find(key):
        source, code = key.split(":", 1)
        return await db.courses.find_one({"source": source, "code": code, "link_of": {"$exists": False}}) or \
            await db.courses.find_one({"source": source, "code": code})
    for cat in merges.values():
        for m in cat.get("merges", []):
            keep = await find(m["keep"])
            if not keep or keep.get("link_of"):
                continue
            for a in m["absorb"]:
                if not a.startswith("CAT-"):
                    continue  # only planned catalogue courses can be absorbed, never an existing written course
                ab = await find(a)
                if not ab or ab.get("link_of") or ab["_id"] == keep["_id"]:
                    continue
                refs = keep.get("references") or []
                refs += [r for r in ab.get("references") or [] if r["doc"] not in {x["doc"] for x in refs}]
                await db.courses.update_one({"_id": keep["_id"]}, {"$set": {"references": refs}})
                keep["references"] = refs
                await db.courses.update_one({"_id": ab["_id"]}, {"$set": {"link_of": str(keep["_id"]), "merged_into": m["keep"],
                                                                       "keep_visible": bool(m.get("visible"))}})
    # one subject = one course: an absorbed course disappears from its own category (its references now live on the
    # kept course) and only stays as a cross-category link when the kept course belongs to another category
    for ab in await db.courses.find({"merged_into": {"$exists": True}, "published": True, "keep_visible": {"$ne": True}}).to_list(5000):
        keep = await db.courses.find_one({"_id": oid(ab["link_of"])})
        if keep and keep.get("specialty_id") == ab.get("specialty_id"):
            await db.courses.update_one({"_id": ab["_id"]}, {"$set": {"published": False}})
    for key, r in ai.items():
        c = await find(key)
        if not c or c.get("ai_written"):
            continue
        await db.courses.update_one({"_id": c["_id"]}, {"$set": {
            "content": catalog_markdown(r), "schemas": [{**x, "type": "etapes"} for x in r.get("schemas", []) if len(x.get("etapes", [])) >= 2],
            "status": "ok", "contradictions": r.get("contradictions", []), "ai_written": True,
            "description": "", "source_doc": " ; ".join(f"DGSCGC, {x['title']}" for x in (c.get("references") or [])) or None}})
        seen, qs = set(), []
        for q in r.get("questions", []):
            k = q["prompt"].strip().lower()
            if k in seen or not any(o.get("correct") for o in q.get("options", [])):
                continue
            seen.add(k)
            qs.append({"prompt": q["prompt"], "options": q["options"], "explanation": q.get("explanation", ""), "order": len(qs),
                       "published": True, "course_id": str(c["_id"]), "specialty_id": c.get("specialty_id"),
                       "source": c.get("source"), "created_at": now_iso()})
        if qs:
            await db.questions.insert_many(qs)
        logger.info("Catalogue course written %s", key)


async def seed_pse_pages() -> None:
    """Attach the official PDF page images (tables, figures) to each RTN course."""
    path = ROOT_DIR / "seeds" / "pse_rtn.json"
    if not path.exists() or not await db.courses.find_one({"source": "RTN-PSE", "pages": {"$exists": False}}):
        return
    import json
    pages = {f["code"]: f.get("pages") for f in json.loads(path.read_text(encoding="utf-8"))["fiches"]}
    for c in await db.courses.find({"source": "RTN-PSE", "pages": {"$exists": False}}, {"code": 1}).to_list(1000):
        if pages.get(c.get("code")):
            await db.courses.update_one({"_id": c["_id"]}, {"$set": {"pages": pages[c["code"]]}})


CHAPTER_NAMES = {
    "01": "Attitude et comportement", "02": "Protection et sécurité", "03": "Hygiène et asepsie", "04": "Bilans",
    "05": "Urgences vitales", "06": "Malaises et affections spécifiques", "07": "Traumatismes",
    "08": "Atteintes circonstancielles et environnementales", "09": "Souffrance psychique et comportements inhabituels",
    "10": "Relevage et brancardage", "11": "Situations particulières", "12": "Divers", "13": "Formations",
}
PSE_LEVELS = {
    "PSE1": ("PSE 1 — Premiers secours en équipe de niveau 1",
             "Les fiches à enseigner obligatoirement en PSE 1 : protection, bilans, urgences vitales, malaises, "
             "traumatismes, relevage… Le socle de tout équipier secouriste."),
    "PSE2": ("PSE 2 — Premiers secours en équipe de niveau 2",
             "Les fiches propres au PSE 2 (immobilisations, relevage et brancardage en équipe, situations "
             "particulières…) ainsi que les fiches complémentaires des Références techniques nationales."),
}


async def seed_pse() -> None:
    """Import the SUAP / PSE course tree from the RTN PSE (DGSCGC, juillet 2026) once."""
    if await db.themes.find_one({"source": "RTN-PSE"}):
        return
    path = ROOT_DIR / "seeds" / "pse_rtn.json"
    suap = await db.specialties.find_one({"code": "SUAP"})
    if not suap or not path.exists():
        return
    import json
    data = json.loads(path.read_text(encoding="utf-8"))
    sid = str(suap["_id"])
    base = {"published": True, "source": "RTN-PSE", "specialty_id": sid, "created_at": now_iso()}
    for t_order, (level, (t_title, t_desc)) in enumerate(PSE_LEVELS.items()):
        fiches = [f for f in data["fiches"] if f["level"] == level]
        tid = str((await db.themes.insert_one({**base, "title": t_title, "description": t_desc, "order": t_order,
                                                "specialty_id": sid})).inserted_id)
        for c_order, num in enumerate(sorted({f["chapter"] for f in fiches})):
            ch_f = [f for f in fiches if f["chapter"] == num]
            cid = str((await db.chapters.insert_one({**base, "title": CHAPTER_NAMES.get(num, num), "description": "",
                                                     "order": c_order, "theme_id": tid})).inserted_id)
            for s_order, typ in enumerate([t for t in ("AC", "PR", "FT") if any(f["type"] == t for f in ch_f)]):
                scid = str((await db.subchapters.insert_one({**base, "title": data["types"][typ], "description": "",
                                                             "order": s_order, "chapter_id": cid})).inserted_id)
                docs = [{**base, "title": f["title"], "order": i, "subchapter_id": scid, "content": f["content"],
                         "code": f["code"],
                         "description": f"Fiche {f['code']} · Références techniques nationales PSE (mise à jour {f['date']})"
                                        + ("" if f["mandatory"] else " · Fiche complémentaire"),
                         }
                        for i, f in enumerate(sorted([f for f in ch_f if f["type"] == typ], key=lambda x: x["code"]))]
                if docs:
                    await db.courses.insert_many(docs)
    logger.info("Seeded SUAP PSE content from RTN")


PSE_AI_VERSION = 1


async def seed_pse_ai() -> None:
    """Replace RTN courses by their condensed version + schema + QCM (once per course, marked ai_v)."""
    path = ROOT_DIR / "seeds" / "pse_ai.json"
    if not path.exists():
        return
    import json
    data = json.loads(path.read_text(encoding="utf-8"))
    pending = await db.courses.find({"source": "RTN-PSE", "ai_v": {"$ne": PSE_AI_VERSION}},
                                    {"_id": 1, "code": 1, "specialty_id": 1}).to_list(1000)
    done = 0
    for c in pending:
        item = data.get(c.get("code"))
        if not item:
            continue
        cid = str(c["_id"])
        await db.courses.update_one({"_id": c["_id"]}, {"$set": {
            "content": item["essentiel"], "schema": item.get("schema"), "ai_v": PSE_AI_VERSION}})
        if not await db.questions.find_one({"course_id": cid}):
            qs = [{"prompt": q["prompt"], "options": q["options"], "explanation": q["explanation"], "order": i,
                   "published": True, "course_id": cid, "specialty_id": c.get("specialty_id"),
                   "source": "RTN-PSE-AI", "created_at": now_iso()} for i, q in enumerate(item["questions"])]
            if qs:
                await db.questions.insert_many(qs)
        done += 1
    if done:
        logger.info("Applied AI summaries/QCM to %s PSE courses", done)


@app.on_event("shutdown")
async def shutdown_db_client():
    app.state.index_task.cancel()
    with suppress(asyncio.CancelledError):
        await app.state.index_task
    client.close()
