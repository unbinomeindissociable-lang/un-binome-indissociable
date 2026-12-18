"""Fetch PSE1/PSE2 YouTube playlist metadata (titles/channels only, no download) into /tmp/playlists.json."""
import json
import os
import subprocess
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")
out = {}
for k in ["PSE1_PLAYLIST_ID", "PSE2_PLAYLIST_ID", "PSC_PLAYLIST_ID"]:
    pid = os.environ.get(k)
    print(k, "set" if pid else "MISSING")
    if not pid:
        continue
    pid = pid.strip()
    if "list=" in pid:  # a full playlist URL was pasted
        pid = pid.split("list=", 1)[1].split("&", 1)[0]
    print("  id length", len(pid))
    r = subprocess.run(["yt-dlp", "--flat-playlist", "-J", f"https://www.youtube.com/playlist?list={pid}"],
                       capture_output=True, text=True, timeout=150)
    if r.returncode:
        print(r.stderr[-400:])
        continue
    d = json.loads(r.stdout)
    out[k] = [{"id": e["id"], "title": e.get("title"),
               "channel": e.get("channel") or e.get("uploader") or d.get("channel") or d.get("uploader")}
              for e in d["entries"]]
    print(len(out[k]))
Path("/tmp/playlists.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
