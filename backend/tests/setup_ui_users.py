# Helper: create 2 TEST_ learners for UI tests and print the oxygen course id
import os, uuid, json, requests
API = os.environ["EXPO_PUBLIC_BACKEND_URL"].rstrip("/") + "/api"
out = {}
for k, p in [("a", "TEST_Alice"), ("b", "TEST_Bob")]:
    e = f"test_ui_{uuid.uuid4().hex[:6]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": e, "password": "Passw0rd!", "pseudo": p, "statut": "autre"})
    out[k] = e
    out[k + "_tok"] = r.json()["token"]
suap = next(s for s in requests.get(f"{API}/content/specialties").json() if s["code"] == "SUAP")
tree = requests.get(f"{API}/specialties/{suap['id']}/tree", headers={"Authorization": "Bearer " + out["a_tok"]})
def walk(n):
    if isinstance(n, dict):
        if "oxyg" in (n.get("title") or "").lower() and "inhalation" in (n.get("title") or "").lower():
            out["course"] = n["id"]
        for v in n.values():
            walk(v)
    elif isinstance(n, list):
        for v in n:
            walk(v)
walk(tree.json() if tree.ok else [])
print(json.dumps({k: v for k, v in out.items() if not k.endswith("_tok")}), tree.status_code)
