# Lessons

Raw log, newest first. Not loaded during character work. Read and promoted by anime3d-improve.
Format: date | character | what happened | cause | what worked | promoted to

| Date | Character | What happened | Cause | What worked | Promoted to |
|---|---|---|---|---|---|
| 2026-12-27 | chizuru | Owner: eyelids look highlighted against the face | orange tint up to 30 steps from the skin plus a painted glint; the first fix looked fine open, not closed | tint down to 5-11 steps, glint off by default; measure the closed lid on the render | anime3d-face |
| 2026-12-27 | chizuru | Hair far below the level of the eyes: flat colour, even shine band, blunt locks | strips of one width in one colour, painted detail impossible without UVs | new skill: lock table, blades, cells with painted edges, streaked shine | anime3d-hair |
| 2026-12-27 | chizuru | A comment pasted into a long code line silenced the rest of it, the old model was rendered and judged | one-line code; the build error was printed but the render ran anyway | comments on their own line; stop when the build fails | |
| 2026-12-27 | chizuru | Owner: eye shape "still too round", lids and proportions not modern, iris good | outline made of ovals, eyes 25% too tall and too close, full lower line, one fold arc | corner angles as settings, measured proportions from the owner's examples, lash wedge with strands, shaded lid plane | anime3d-face |
| 2026-12-27 | chizuru | Hair tips blunt although their width was 0 | roundness and outline did not shrink with the width | taper width, thickness, roundness and outline together (`blade` in build_head.py) | |
| 2026-12-27 | chizuru | Owner: eyes "too cartoony and uncanny" although all checks passed | flat strips on the skin, evenly thick lash, four-colour iris, no skin painting | recessed eye, layered iris, lid over the iris, painted face | anime3d-face |
| 2026-12-27 | chizuru | Skin around the eyes disappeared | outline shell with thickness 0 lies exactly on the skin | thickness factor .12 | anime3d-face, face-build |
| 2026-12-27 | chizuru | Better eyes made the straight bangs look worse | parts at different quality levels | plan the next part as soon as one improves | |
| 2026-12-27 | chizuru | Each face test needed a full build | no partial build | head-only test script, 25 s for 12 pictures | anime3d-face |
| 2026-12-27 | eval run | Moving a side lock 4 mm outward moved it only about 2 mm at eye height | only the second `off` value of `k.flow` was raised | raise both values (measured by an eval agent) | |
| 2026-12-27 | mannequin | GLB invalid (`texCoord -1`) after joining parts | first joined mesh had no UV set | give every mesh `UVMap` before joining | export script |
| 2026-12-27 | mannequin | Bald crown, all technical checks passed | clumps start below the crown, no layer under them | `k.scalp`, look from above | kit, QA rule, eval |
| 2026-12-27 | code test | VRM compared with its master scored .65 | VRM export converts to T-pose | `iou_core` | compare script, export notes |
| 2026-12-27 | code test | Thighs through the skirt when seated | hip and thigh weights only | nothing yet | case card (open) |
| 2026-12-27 | code test | 14 materials, limit 8 | one material per colour | palette atlas | surface script |
| 2026-12-27 | code test | Hair wrapped round the neck | clump path followed the jaw | hold skull width below t=.40 | kit, case card |
| 2026-12-27 | code test | Ledge at the sleeve start | sleeve began at the joint at full radius | start inside the shell, smaller | case card |
| 2026-12-27 | code test | Raised hand cut off in the pose picture | fixed camera | fit the camera to each pose | render script |
| 2026-12-27 | code test | VRM export: "No add-on preferences" | add-on imported, not enabled | install into the add-ons folder | setup script |
| 2026-12-27 | code test | One frame took over a minute | EEVEE on software graphics | Cycles CPU | setup script, environments |
