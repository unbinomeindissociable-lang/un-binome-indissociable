# Helper: make a given TEST_ user pass the level exam of path level N (0=PSC1) with 100 % (for UI path tests)
import os, sys, requests
from dotenv import load_dotenv
load_dotenv("/app/frontend/.env")
API = os.environ["EXPO_PUBLIC_BACKEND_URL"].rstrip("/") + "/api"
email, level = sys.argv[1], int(sys.argv[2])
tok = requests.post(f"{API}/auth/login", json={"email": email, "password": "Passw0rd!"}).json()["token"]
adm = requests.post(f"{API}/auth/login", json={"email": "admin@binome-indissociable.fr", "password": "Binome-87IOw5xSBmaX0lI"}).json()["token"]
H, A = {"Authorization": f"Bearer {tok}"}, {"Authorization": f"Bearer {adm}"}
lv = requests.get(f"{API}/me/path", headers=H).json()["levels"][level]
s = requests.post(f"{API}/attempts", json={"mode": "exam", "theme_id": lv["theme_id"]}, headers=H).json()
for q in s["questions"]:
    ok = {o["text"] for o in requests.get(f"{API}/content/questions/{q['id']}", headers=A).json()["options"] if o["correct"]}
    requests.post(f"{API}/attempts/{s['attempt_id']}/answer", json={"question_id": q["id"], "selected": [i for i, o in enumerate(q["options"]) if o["text"] in ok]}, headers=H)
print(requests.post(f"{API}/attempts/{s['attempt_id']}/finish", headers=H).json()["percent"])
print([(l["short"], l["unlocked"], l["validated"]) for l in requests.get(f"{API}/me/path", headers=H).json()["levels"]])
