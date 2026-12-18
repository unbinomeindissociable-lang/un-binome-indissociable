# Helper (iteration 5): list PSC 1 path courses with their video count/owner, and one PSE course videos
import os, requests
from dotenv import load_dotenv
load_dotenv("/app/frontend/.env")
API = os.environ["EXPO_PUBLIC_BACKEND_URL"].rstrip("/") + "/api"
adm = requests.post(f"{API}/auth/login", json={"email": "admin@binome-indissociable.fr", "password": "Binome-87IOw5xSBmaX0lI"}).json()["token"]
H = {"Authorization": f"Bearer {adm}"}
levels = requests.get(f"{API}/me/path", headers=H).json()["levels"]
for li, lv in enumerate(levels[:2]):
    cs = [c for ch in lv["chapters"] for c in ch["courses"]]
    shown = 0
    for i, c in enumerate(cs):
        d = requests.get(f"{API}/content/courses/{c['id']}", headers=H).json()
        v = d.get("videos") or []
        if li == 0 or (v and shown < 2):
            if li == 1:
                shown += 1
            print(lv["short"], i, c["id"], d.get("code"), d.get("title")[:40], len(v), [(x.get("owner"), x.get("channel"), x.get("youtube_id") or x.get("id")) for x in v][:2])
        if li == 1 and shown >= 2:
            break
print("keys", list((requests.get(f"{API}/content/courses/{[c for ch in levels[0]['chapters'] for c in ch['courses']][0]['id']}", headers=H).json().get("videos") or [{}])[0].keys()))
