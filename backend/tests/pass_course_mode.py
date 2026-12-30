# Helper (iter 14): log in and pass a course-mode QCM on <course_id>; prints the JSP theme id containing the link
import os, sys, requests
from bson import ObjectId
from dotenv import load_dotenv
from pymongo import MongoClient
load_dotenv("/app/frontend/.env"); load_dotenv("/app/backend/.env")
API = os.environ["EXPO_PUBLIC_BACKEND_URL"].rstrip("/") + "/api"
DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
email, pwd, cid = sys.argv[1:4]
tok = requests.post(f"{API}/auth/login", json={"email": email, "password": pwd}).json()["token"]
H = {"Authorization": f"Bearer {tok}"}
att = requests.post(f"{API}/attempts", json={"mode": "course", "course_id": cid}, headers=H).json()
a = DB.attempts.find_one({"_id": ObjectId(att["attempt_id"])})
for q in att["questions"]:
    st = DB.questions.find_one({"_id": ObjectId(q["id"])})
    sel = [i for i, j in enumerate(a["perms"][q["id"]]) if st["options"][j].get("correct")]
    requests.post(f"{API}/attempts/{att['attempt_id']}/answer", json={"question_id": q["id"], "selected": sel}, headers=H)
print(requests.post(f"{API}/attempts/{att['attempt_id']}/finish", headers=H).json().get("score"))
link = DB.courses.find_one({"link_of": cid, "merged_into": {"$exists": False}})
if link:
    print("link", link["_id"], "theme", link.get("theme_id"), "spec", link.get("specialty_id"))
