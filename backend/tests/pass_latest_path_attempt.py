# Helper: answer correctly + finish the latest unfinished attempt of a user (email, password as argv)
import os
import sys
import requests
from bson import ObjectId
from dotenv import load_dotenv
from pymongo import MongoClient, DESCENDING

load_dotenv("/app/frontend/.env")
load_dotenv("/app/backend/.env")
API = os.environ["EXPO_PUBLIC_BACKEND_URL"].rstrip("/") + "/api"
DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
email, pwd = sys.argv[1], sys.argv[2]
tok = requests.post(f"{API}/auth/login", json={"email": email, "password": pwd}).json()["token"]
H = {"Authorization": f"Bearer {tok}"}
u = DB.users.find_one({"email": email})
a = DB.attempts.find_one({"user_id": str(u["_id"]), "finished": False}, sort=[("created_at", DESCENDING)])
done = {x["question_id"] for x in a["answers"]}
for qid in a["question_ids"]:
    if qid in done:
        continue
    q = DB.questions.find_one({"_id": ObjectId(qid)})
    sel = [i for i, j in enumerate(a["perms"][qid]) if q["options"][j].get("correct")]
    requests.post(f"{API}/attempts/{a['_id']}/answer", json={"question_id": qid, "selected": sel}, headers=H)
r = requests.post(f"{API}/attempts/{a['_id']}/finish", headers=H)
print(a["mode"], a["course_id"], r.status_code, {k: r.json().get(k) for k in ("score", "total", "passed")})
for cat in ("SUAP", "JSP"):
    lv = requests.get(f"{API}/me/path", params={"category": cat}, headers=H).json()["levels"][0]
    print(cat, [c["done"] for ch in lv["chapters"] for c in ch["courses"]][:3])
