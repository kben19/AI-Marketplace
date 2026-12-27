#!/usr/bin/env python3
"""Keep skills small and connected.  python3 tools/lint_skills.py   Exit 0 = no ERROR.
Budgets are in docs/skill-standard.md. No dependencies."""
import glob, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); E, W = [], []; rel = lambda p: os.path.relpath(p, R).replace(os.sep, "/")
BODY, REF, CARD, DESC = 120, 200, 40, 600   # lines, lines, lines, characters
def read(p): return open(p, encoding="utf-8").read()
total = 0
for sk in sorted(glob.glob(os.path.join(R, "plugins", "*", "skills", "*", "SKILL.md"))):
    d = os.path.dirname(sk); n = os.path.basename(d); t = read(sk); plug = os.path.dirname(os.path.dirname(d)); m = re.match(r"---\n(.*?)\n---\n(.*)", t, re.S)
    if not m: E.append(f"{rel(sk)}: no frontmatter"); continue
    name = re.search(r"^name:\s*(.+)$", m[1], re.M); desc = re.search(r"^description:\s*(.+)$", m[1], re.M); body = m[2].count("\n")
    if not name or name[1].strip() != n: E.append(f"{rel(sk)}: name must equal the folder name")
    if not desc: E.append(f"{rel(sk)}: no description")
    else:
        total += len(desc[1])
        if len(desc[1]) > DESC: E.append(f"{rel(sk)}: description {len(desc[1])} > {DESC} characters")
        if " when " not in desc[1].lower(): W.append(f"{rel(sk)}: description does not say when to use it")
    if body > BODY: E.append(f"{rel(sk)}: body {body} > {BODY} lines. Move detail to references/")
    for link in re.findall(r"\]\((?!http)([^)#]+)", t):
        if not os.path.exists(os.path.join(d, link)): E.append(f"{rel(sk)}: broken link {link}")
    for f in glob.glob(os.path.join(d, "references", "**", "*.md"), recursive=True):
        r = os.path.relpath(f, d).replace(os.sep, "/"); x = read(f); k = x.count("\n") + 1; card = "/cases/" in r and not r.endswith("INDEX.md"); lim = CARD if card else REF
        if k > lim: E.append(f"{rel(f)}: {k} > {lim} lines")
        if card:
            idx = os.path.join(os.path.dirname(f), "INDEX.md")
            if not os.path.exists(idx) or os.path.basename(f) not in read(idx): E.append(f"{rel(f)}: not listed in cases/INDEX.md")
        elif r not in t: E.append(f"{rel(f)}: not linked from SKILL.md")
    for s in re.findall(r"(?<![\w/-])((?:\.\./[\w-]+/)?scripts/[\w.-]+\.py)", t):
        if not os.path.exists(os.path.join(d, s)): E.append(f"{rel(sk)}: missing script {s}")
    ev = glob.glob(os.path.join(plug, "evals", n, "*", "prompt.md"))
    if len(ev) < 2: W.append(f"{n}: {len(ev)} eval case(s), want at least 2")
for c in glob.glob(os.path.join(R, "plugins", "*", "evals", "*", "*", "")):
    if os.path.basename(os.path.dirname(os.path.dirname(c))) == "results": continue
    if not os.path.exists(c + "prompt.md"): E.append(f"{rel(c)}: no prompt.md")
    if not glob.glob(c + "graders/*.md"): E.append(f"{rel(c)}: no graders")
    if os.path.isdir(c + "files") and "scaffold_script" not in (read(c + "case.yaml") if os.path.exists(c + "case.yaml") else ""): E.append(f"{rel(c)}: has files/ but no scaffold_script")
for x in E: print("ERROR", x)
for x in W: print("WARN ", x)
print(f"LINT {'FAIL' if E else 'OK'} errors={len(E)} warnings={len(W)}; descriptions always in context: {total} characters"); sys.exit(1 if E else 0)
