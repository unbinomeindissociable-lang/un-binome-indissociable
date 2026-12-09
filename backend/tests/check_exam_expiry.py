# Manual check: exam answer rejected after time limit (backdates created_at of a TEST-owned attempt only)
import os, uuid, requests
from datetime import datetime, timedelta, timezone
from bson import ObjectId
from pymongo import MongoClient
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
API = os.environ["EXPO_PUBLIC_BACKEND_URL"].rstrip("/") + "/api"
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
tok = requests.post(f"{API}/auth/register", json={"email": f"test_exp_{uuid.uuid4().hex[:6]}@example.com", "password": "Passw0rd!", "pseudo": "TEST_exp", "statut": "autre"}).json()["token"]
H = {"Authorization": f"Bearer {tok}"}
suap = next(s for s in requests.get(f"{API}/content/specialties").json() if s["code"] == "SUAP")
th = requests.get(f"{API}/content/themes", params={"parent_id": suap["id"]}).json()[0]["id"]
a = requests.post(f"{API}/attempts", json={"mode": "exam", "theme_id": th}, headers=H).json()
db.attempts.update_one({"_id": ObjectId(a["attempt_id"])}, {"$set": {"created_at": (datetime.now(timezone.utc) - timedelta(minutes=31)).isoformat()}})
r = requests.post(f"{API}/attempts/{a['attempt_id']}/answer", json={"question_id": a["questions"][0]["id"], "selected": [0]}, headers=H)
print("late answer:", r.status_code, r.text)
f = requests.post(f"{API}/attempts/{a['attempt_id']}/finish", headers=H)
print("finish:", f.status_code, f.json().get("score"), f.json().get("total"), len(f.json().get("details", [])))
# challenge from an exam attempt -> is the challenge attempt timed?
ch = requests.post(f"{API}/challenges", json={"attempt_id": a["attempt_id"]}, headers=H).json()
c = requests.post(f"{API}/attempts", json={"mode": "challenge", "challenge_code": ch["code"]}, headers=H).json()
print("challenge from exam: mode", c["mode"], "time_limit", c["time_limit"], "n", len(c["questions"]))
# review attempt creation from user with no mistakes but empty answers list
print("review w/o mistakes:", requests.post(f"{API}/attempts", json={"mode": "review"}, headers=H).status_code)
