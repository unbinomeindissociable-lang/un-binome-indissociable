"""Parse the RTN PSE PDF text (pdftotext raw output) into a JSON seed for SUAP."""
import json
import re
import sys

raw = open(sys.argv[1], encoding="utf-8").read()
out_path = sys.argv[2]

FICHE_RE = re.compile(r"\[(\d\d)(AC|PR|FT)(\d\d) / ([\d-]+)\]\s*(PSE[①②]+)?\s*(.+?)\s*_+\s*(\d+)\s*$")
CHAP_RE = re.compile(r"^-?\s*([A-ZÉÈÀÇ’' ,/-]{5,}?)\s*_+\s*\d+\s*$")

# ---- sommaire
start = raw.find("PREFACE ____")
som_end = raw.find("\f[01AC01", start)
fiches, chapters, chap = [], {}, None
for line in raw[start:som_end].split("\n"):
    line = line.strip()
    m = FICHE_RE.match(line)
    if m:
        num, typ, idx, date, lvl, title, page = m.groups()
        title = title.lstrip("①② ").strip()
        lvl = lvl or ""
        if "①" in lvl or (lvl == "PSE" and "②" in title):
            level = "PSE1"
        elif "②" in lvl:
            level = "PSE2"
        else:
            level = "PSE2"  # fiches complémentaires (non obligatoires)
        if chap:
            chapters.setdefault(num, chap)
        fiches.append({"code": f"{num}{typ}{idx}", "chapter": num, "type": typ, "date": date, "level": level,
                       "mandatory": bool(lvl), "title": title, "page": int(page)})
        continue
    c = CHAP_RE.match(line)
    if c and "PREFACE" not in line and "SOMMAIRE" not in line:
        chap = c.group(1).strip().strip("-").strip()

# ---- bodies: split document body on fiche headers
body = raw[som_end:]
HDR = re.compile(r"^\f?\[(\d\d(?:AC|PR|FT)\d\d) / [\d-]+\][^\n]*$", re.M)
parts = {}
marks = list(HDR.finditer(body))
for i, m in enumerate(marks):
    end = marks[i + 1].start() if i + 1 < len(marks) else len(body)
    chunk = body[m.end():end]
    if len(chunk) > len(parts.get(m.group(1), "")):
        parts[m.group(1)] = chunk

CHAP_TITLES = {v for v in chapters.values()}
HEADING_HINT = re.compile(r"^[A-ZÉÈÀÂÎÔÇ][^.;:!?]{1,58}$")


def clean(text: str, title: str) -> str:
    lines = [l.rstrip() for l in text.replace("\f", "\n").split("\n")]
    # drop page numbers, chapter cover titles, the fiche title itself
    tmp = []
    title_skipped = False
    for l in lines:
        s = l.strip()
        if re.fullmatch(r"\d{1,3}", s):
            continue
        if s.strip("- ").strip() in CHAP_TITLES or s in ("PSE①", "PSE②", "PSE①②"):
            continue
        if not title_skipped and s:
            title_skipped = True
            if s[:20].lower() == title[:20].lower() or len(s) < 90:
                continue
        tmp.append(s)
    out, pending_bullets, para, bullet_mode = [], 0, "", False

    def flush():
        nonlocal para
        if para.strip():
            out.append(para.strip())
        para = ""

    for i, s in enumerate(tmp):
        if s in ("¥", "•", "o", "▪", "§"):
            flush()
            pending_bullets += 1
            bullet_mode = True
            continue
        if not s:
            flush()
            if pending_bullets == 0:
                bullet_mode = False
            continue
        if s.startswith(("¥ ", "• ", "o ", "▪ ", "§ ")):
            flush()
            para = "- " + s[2:].strip()
            continue
        if bullet_mode and pending_bullets > 0 and not para:
            para = "- " + s
            pending_bullets -= 1
            continue
        if bullet_mode and para.startswith("- "):
            if para.rstrip().endswith((";", ".", ":", "!", "?")) and pending_bullets > 0:
                flush()
                para = "- " + s
                pending_bullets -= 1
            elif para.rstrip().endswith((";", ".", ":")):
                flush()
                bullet_mode = pending_bullets > 0
                para = s
            else:
                para += " " + s
            continue
        prev_blank = i == 0 or not tmp[i - 1]
        next_line = tmp[i + 1] if i + 1 < len(tmp) else ""
        if prev_blank and HEADING_HINT.match(s) and next_line and len(s.split()) <= 8 and not para:
            out.append("# " + s)
            continue
        if para and para.rstrip().endswith((".", ":", "!", "?")):
            flush()
        para = (para + " " + s) if para else s
    flush()
    # remove footnote-like trailing noise
    return "\n".join(l for l in out if not re.fullmatch(r"\d\s.*", l) or len(l) > 40)


TYPE_LABELS = {"AC": "Apports de connaissances", "PR": "Procédures", "FT": "Fiches techniques"}
for f in fiches:
    f["content"] = clean(parts.get(f["code"], ""), f["title"])

json.dump({"chapters": chapters, "types": TYPE_LABELS, "fiches": fiches}, open(out_path, "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
missing = [f["code"] for f in fiches if len(f["content"]) < 200]
print(len(fiches), "fiches;", len(chapters), "chapitres; vides/courtes:", missing)
