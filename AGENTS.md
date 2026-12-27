# Working in this repo

This repo holds skills. Work products (characters, models, renders) belong in the owner's project workspace, never here.

- **Using a skill:** if the skills are not listed in your session, read `plugins/<plugin>/skills/<skill>/SKILL.md` directly and follow it. For 3D anime characters start with `anime3d-pipeline`.
- **Paths** inside a SKILL.md are relative to that skill's folder. Sibling skills are reached with `../<skill>/`.
- **Changing a skill:** follow `docs/skill-standard.md`. Work on a branch; the owner merges.
- **Before a commit:** `python3 tools/lint_skills.py` must report no errors.
- **Evals** cost real usage. Ask the owner before a full run. Do not read cases tagged `holdout` while editing skills.
- Never commit keys, tokens, licensed models, or textures from existing games.
