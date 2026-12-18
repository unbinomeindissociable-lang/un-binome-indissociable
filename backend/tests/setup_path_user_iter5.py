# Helper (iteration 5): register a TEST_ user and validate the first N PSC path courses with 100 % (path mode)
import os, sys, uuid, requests
from dotenv import load_dotenv
load_dotenv("/app/frontend/.env")
API = os.environ["EXPO_PUBLIC_BACKEND_URL"].rstrip("/") + "/api"
n = int(sys.argv[1]) if len(sys.argv) > 1 else 2
email = f"test_ui_{uuid.uuid4().hex[:8]}@example.com"
tok = requests.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!", "pseudo": "TEST_ui_path",
                                                    "statut": "civil", "avatar": "shield-account"}).json()["token"]
adm = requests.post(f"{API}/auth/login", json={"email": "admin@binome-indissociable.fr", "password": "Binome-87IOw5xSBmaX0lI"}).json()["token"]
H, A = {"Authorization": f"Bearer {tok}"}, {"Authorization": f"Bearer {adm}"}
cs = [c for ch in requests.get(f"{API}/me/path", headers=H).json()["levels"][0]["chapters"] for c in ch["courses"]]
for c in cs[:n]:
    s = requests.post(f"{API}/attempts", json={"mode": "path", "course_id": c["id"]}, headers=H).json()
    for q in s["questions"]:
        ok = {o["text"] for o in requests.get(f"{API}/content/questions/{q['id']}", headers=A).json()["options"] if o["correct"]}
        requests.post(f"{API}/attempts/{s['attempt_id']}/answer", json={"question_id": q["id"], "selected": [i for i, o in enumerate(q["options"]) if o["text"] in ok]}, headers=H)
    print(c["title"], requests.post(f"{API}/attempts/{s['attempt_id']}/finish", headers=H).json()["path_passed"])
print("EMAIL", email)
