---
name: anime3d-rigging
description: Adds and repairs humanoid skeletons, skin weights, facial expressions and hair or cloth physics bones for 3D anime characters, using VRM-compatible names. Use when a character must be posed, animated, blink or speak, when joints deform badly or clothes clip in poses, or when humanoid bones are missing.
---

# Rigging

**Purpose:** make the character move without breaking, with a skeleton that every target understands.
**Done when:** `inspect_model.py --stage rig` has no FAIL and the `poses` and `expressions` sheets hold up when opened (G5).

## Constraints

- **VRM humanoid names in the master** (`hips`, `leftUpperArm`...). Exports rename; the master does not.
- **Fingers, toes and eyes always get bones,** even if the first target ignores them. Adding them later means weighting again.
- **Max 4 bones per vertex.** Every vertex weighted.
- **Explicit weights before automatic.** Overlapping clothes confuse automatic weights. Use `k.chain` and `k.rigid` per part.
- **Clothing copies the body's weights** where it lies close, so that both bend together. Loose tops and wide sleeves need their own function.
- **Judge in poses, not at rest.** The rest pose always looks fine.
- **Do not hide a mesh problem with weights.** Too few loops at a joint goes back to modelling.

## Workflow

1. Fit `k.joints` to the mesh, build with `k.humanoid`. Joints sit in the middle of the limb; knees and elbows slightly off the straight line so that they know which way to bend.
2. Weight part by part, `k.bind`, then outlines last.
3. Physics bones: `k.add_chain` for hair tails, long locks, skirts, ribbons.
4. Expressions: the VRM presets below, then extras from `character.json`.
5. Run `../anime3d-qa/scripts/inspect_model.py MODEL --stage rig`, render `--sheets poses,expressions`, open both.
6. Fix the worst joint, render the same pose again.

## Expressions

- Needed: `blink`, `happy`, `angry`, `sad`, `relaxed`, `surprised`, and the mouth set `aa ih ou ee oh`. Add `blinkLeft`, `blinkRight` for tracking.
- Apply all modifiers except the armature before adding shape keys; afterwards it is no longer possible.
- Check combinations: `blink` + `happy`, `aa` + `happy`. Two shapes that both move the lids add up and push through the face.
- A smile that passes every number can still look tired or older. Look at it.

## Load when needed

- [references/deformation.md](references/deformation.md): joint by joint fixes, physics settings
