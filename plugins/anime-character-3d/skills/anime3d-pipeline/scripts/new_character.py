#!/usr/bin/env python3
"""Create a character folder.  python3 new_character.py WORKSPACE char_id [--ref image.png ...]
Refuses to touch a folder that already exists."""
import datetime, os, re, shutil, sys
args = sys.argv[1:]; refs = args[args.index("--ref") + 1:] if "--ref" in args else []; args = args[:args.index("--ref")] if "--ref" in args else args
if len(args) != 2: sys.exit(__doc__)
ws, cid = args
if not re.fullmatch(r"[a-z][a-z0-9_]{1,40}", cid): sys.exit("ERROR: id must be lowercase letters, digits and _ and start with a letter")
miss = [r for r in refs if not os.path.isfile(r)]
if miss: sys.exit(f"ERROR: reference not found: {miss}")
d = os.path.join(ws, "characters", cid)
if os.path.exists(d): sys.exit(f"ERROR: {d} exists. Read its STATE.md and continue from there.")
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
for s in ("refs", "work", "reviews", "exports"): os.makedirs(os.path.join(d, s))
for r in refs: shutil.copy(r, os.path.join(d, "refs"))
for src, dst in (("character.template.json", "character.json"), ("STATE.template.md", "STATE.md")):
    t = open(os.path.join(A, src), encoding="utf-8").read().replace("CHAR_ID", cid).replace("DATE", datetime.date.today().isoformat()); open(os.path.join(d, dst), "w", encoding="utf-8").write(t)
print("CREATED", d)
