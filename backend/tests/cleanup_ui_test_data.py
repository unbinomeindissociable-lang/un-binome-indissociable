# Cleanup helper: deletes the TEST_UI_ hierarchy created by the UI test run (by ids, leaf-first)
import os
import sys
import requests

API = (os.environ.get("EXPO_BACKEND_URL") or os.environ["EXPO_PUBLIC_BACKEND_URL"]).rstrip("/") + "/api"
tok = requests.post(f"{API}/auth/login", json={"email": "admin@binome-indissociable.fr", "password": "Binome-87IOw5xSBmaX0lI"}).json()["token"]
H = {"Authorization": f"Bearer {tok}"}
theme_id = sys.argv[1]
chapters = requests.get(f"{API}/content/chapters", params={"parent_id": theme_id}, headers=H).json()
for ch in chapters:
    for sc in requests.get(f"{API}/content/subchapters", params={"parent_id": ch["id"]}, headers=H).json():
        for c in requests.get(f"{API}/content/courses", params={"parent_id": sc["id"]}, headers=H).json():
            for q in requests.get(f"{API}/content/questions", params={"parent_id": c["id"]}, headers=H).json():
                print("q", requests.delete(f"{API}/admin/content/questions/{q['id']}", headers=H).status_code)
            print("course", requests.delete(f"{API}/admin/content/courses/{c['id']}", headers=H).status_code)
        print("sub", requests.delete(f"{API}/admin/content/subchapters/{sc['id']}", headers=H).status_code)
    print("chapter", requests.delete(f"{API}/admin/content/chapters/{ch['id']}", headers=H).status_code)
print("theme", requests.delete(f"{API}/admin/content/themes/{theme_id}", headers=H).status_code)
