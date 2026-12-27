#!/usr/bin/env python3
"""Validate character.json before modelling.  python3 check_spec.py characters/<id>/character.json
ERROR blocks gate G1. ASK lines are what to put to the owner. Exit 0 = no ERROR."""
import json, os, re, sys
if len(sys.argv) != 2: sys.exit(__doc__)
f = sys.argv[1]
try: s = json.load(open(f, encoding="utf-8"))
except (OSError, ValueError) as e: sys.exit(f"ERROR: cannot read {f}: {e}")
E, W, Q = [], [], []; root = os.path.dirname(os.path.abspath(f))
T = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "anime3d-qa", "assets", "targets.json")))
for k in ("id", "summary", "original_design", "references", "targets", "proportions", "face", "palette", "parts", "assumptions"):
    if k not in s or s[k] in ("", None): E.append(f"missing: {k}")
if str(s.get("summary", "")).startswith("One line:"): E.append("summary is still the template text")
if s.get("original_design") is not True: E.append("original_design must be true: this pipeline makes original characters, not copies of existing ones")
views = set()
for r in s.get("references", []):
    if not os.path.isfile(os.path.join(root, r.get("file", ""))): E.append(f"reference file not found: {r.get('file')}")
    else: views.add(r.get("view"))
for t in s.get("targets", []):
    if t not in T or t[0] == "_": E.append(f"unknown target {t}. Known: {[k for k in T if k[0] != '_']}")
p = s.get("proportions", {})
for k, lo, hi in (("height_m", .8, 2.3), ("heads_tall", 2, 9)):
    v = p.get(k)
    if not isinstance(v, (int, float)) or not lo <= v <= hi: E.append(f"proportions.{k} must be a number from {lo} to {hi}")
for c in s.get("palette", []):
    for k in ("lit", "shade"):
        if not re.fullmatch(r"[0-9a-fA-F]{6}", str(c.get(k, ""))): E.append(f"palette {c.get('name')}: {k} must be a 6-digit hex colour")
ids = [x.get("id") for x in s.get("parts", [])]
if len(ids) != len(set(ids)): E.append("part ids repeat")
for x in s.get("parts", []):
    if not x.get("description"): E.append(f"part {x.get('id')}: no description")
    if not x.get("tags"): W.append(f"part {x.get('id')}: no tags, so no case card will be found for it")
    if x.get("source") not in ("base", "code", "generated", "artist"): E.append(f"part {x.get('id')}: source must be base, code, generated or artist")
if not any(x.get("type") == "hair" for x in s.get("parts", [])): W.append("no part of type hair")
known = " ".join(a.get("about", "") for a in s.get("assumptions", [])).lower()
for v in ("back", "side"):
    if v not in views and v not in known: E.append(f"no {v} reference and no assumption about the {v}: write down what you will build there")
for a in s.get("assumptions", []):
    if not a.get("choice"): E.append(f"assumption '{a.get('about')}' has no choice")
    elif not a.get("confirmed"): Q.append(f"{a['about']}: {a['choice']}")
Q += [str(q) for q in s.get("open_questions", [])]
for n, L in (("ERROR", E), ("WARN", W), ("ASK", Q)):
    for x in L: print(n, x)
print("SPEC", "BLOCKED" if E else "READY FOR OWNER REVIEW", f"errors={len(E)} warnings={len(W)} to_confirm={len(Q)}"); sys.exit(1 if E else 0)
