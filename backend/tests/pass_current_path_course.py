# Helper (iteration 5): pass the current PSC path course of a TEST_ user via API, print the attempt id (for results UI check)
import os, sys, requests
from dotenv import load_dotenv
load_dotenv("/app/frontend/.env")
API = os.environ["EXPO_PUBLIC_BACKEND_URL"].rstrip("/") + "/api"
tok = requests.post(f"{API}/auth/login", json={"email": sys.argv[1], "password": "Passw0rd!"}).json()["token"]
adm = requests.post(f"{API}/auth/login", json={"email": "admin@binome-indissociable.fr", "password": "Binome-87IOw5xSBmaX0lI"}).json()["token"]
H, A = {"Authorization": f"Bearer {tok}"}, {"Authorization": f"Bearer {adm}"}
cs = [c for ch in requests.get(f"{API}/me/path", headers=H).json()["levels"][0]["chapters"] for c in ch["courses"]]
c = next(x for x in cs if x["unlocked"] and not x["done"])
s = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": c["id"]}, headers=H).json()
for q in s["questions"]:
    ok = {o["text"] for o in requests.get(f"{API}/content/questions/{q['id']}", headers=A).json()["options"] if o["correct"]}
    requests.post(f"{API}/attempts/{s['attempt_id']}/answer", json={"question_id": q["id"], "selected": [i for i, o in enumerate(q["options"]) if o["text"] in ok]}, headers=H)
f = requests.post(f"{API}/attempts/{s['attempt_id']}/finish", headers=H).json()
print(c["title"], f["percent"], f["path_passed"], "ATTEMPT", s["attempt_id"])
print("hearts", requests.get(f"{API}/me/hearts", headers=H).json())
