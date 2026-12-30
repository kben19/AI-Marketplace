---
name: anime3d-pipeline
description: Runs an original 3D anime character project from 2D art to exported model across sessions. Covers setup, stages, owner approval gates, saved state, and briefs for fresh agents. Use when starting, resuming, planning or handing over a 3D anime character, or when it is unclear which anime3d skill comes next.
---

# Anime character pipeline

**Purpose:** any session, with no memory of earlier ones, can pick up a character and move it forward.
**Done when:** the owner accepted the character at G7 and every listed target has a checked export.

## Constraints

- **Original characters only.** Known games may guide proportions, shading and material feel. Never rebuild an existing character or reuse its model, textures or signature features.
- **The files are the memory.** `STATE.md` and `character.json` hold every decision. If it is only in the chat, it is lost.
- **Owner gates are the owner's.** G1, G3, G4 and G7 need the owner's own words. Show the evidence, ask, stop. A passing script is not approval.
- **The maker does not grade the work.** Do QA in a fresh session or agent where possible; otherwise run the anime3d-qa scripts first and look before remembering what was intended.
- **Never overwrite a master.** Save `work/<id>_v###.blend` with the next number.

## Start or resume

1. `python3 scripts/setup_env.py --check`; run it without `--check` if `ok` is false.
2. New: `python3 scripts/new_character.py WORKSPACE char_id --ref art.png`. The workspace is the owner's project folder, never this skills repo. Ask where it is if it is not known.
3. Resume: read `STATE.md`, then `character.json`, then the newest file in `reviews/`. Do the "Next action". Do not redo a passed gate.

## Stages

| # | Stage | Skill to load | Result | Gate |
|---|---|---|---|---|
| 1 | Concept | anime3d-concept | `character.json` passes `check_spec.py` | G1 owner |
| 2 | Blockout | anime3d-modeling | body, head and hair masses; front and side match the reference | G2 QA |
| 3 | Face and hair | anime3d-face, anime3d-hair | finished head | G3 owner |
| 4 | Outfit and surface | anime3d-cloth, anime3d-surface | full look, all angles | G4 owner |
| 5 | Rig | anime3d-rigging | skeleton, weights, expressions, physics bones | G5 QA |
| 6 | Export | anime3d-export | one checked file per target | G6 QA |
| 7 | Acceptance | anime3d-qa | final sheets | G7 owner |

The owner sends a 3D model or preset to learn from: anime3d-study, before the stage that it helps.

Load this skill plus the one for the current stage, not all of them. Every gate runs anime3d-qa. A failed gate returns to the stage that caused the defect.

**Stop rule:** after 3 rounds on the same defect without visible gain, stop. Log it under "Dead ends" and offer the owner another source for that part (VRoid base, generated mesh, artist).

## End of every session

1. Save the master and the review sheets.
2. Update `STATE.md`: stage, gates with evidence paths, defects, dead ends, and one concrete next action.
3. If something surprised you, record it with anime3d-improve.
4. Cloud workspaces are temporary: commit and push the character folder, or deliver the files.

## Load when needed

- [references/dispatch.md](references/dispatch.md): writing a brief for a fresh agent or session
- [references/environments.md](references/environments.md): what runs in the cloud, what needs the owner's PC, known tool traps
