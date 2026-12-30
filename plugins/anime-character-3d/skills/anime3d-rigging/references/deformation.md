# Deformation fixes and physics

Basis: blend sizes tested on two test characters; the loose cloth rows on one full outfit. Physics values are starting points, not yet tested in an engine.

| Pose | Symptom | Fix |
|---|---|---|
| Arms up | shoulder caves in or chest is pulled | give the shoulder bone a share; blend .025-.03 m; rotate the shoulder bone 20-30 degrees with the arm |
| Elbows bent | tube pinches | 3 loops, middle one on the joint; blend about half the limb radius |
| Sit | hip folds inward | hip crease loops; split buttock weight between hips and thigh about 50/50 |
| Sit, stride | skirt clips | see the modelling case card `short-skirt-seated` |
| Arms up, T-pose | loose top tears open at the chest or armhole | do not copy the body's weights: one smooth weight function for the top, and the sleeve uses the same one at the seam |
| Arms up | wide sleeve collapses | bones down the hanging bag, share grows with the distance from the arm |
| Sit | wide long trousers clip | 82% leg, 18% skirt bones |
| Twist | waist collapses | spread over spine and chest, not one bone |
| Head turn | neck shrinks | weight chest, neck, head with a .012 m blend |
| Any | hard piece bends | `k.rigid` to one bone |
| Any | long hair goes through the shoulders | chain bones with colliders on chest and shoulders |

`k.chain(rig, bones, soft)`: larger `soft` gives a rounder bend. Too large and the limb looks like rubber.

## Physics chains

- 3-5 bones per chain. One chain per large clump, not per strand. Small clumps follow the nearest chain.
- Count them against the target: VRChat mobile at rank Good allows 4 components and 16 moving bones, PC Good 8 and 64.
- Start values (0..1): hair stiffness .4, gravity .1, drag .4. Skirt stiffness .6, gravity .2, drag .5.
- Colliders: head, chest, both thighs. Few and large.
- VRM spring bones and VRChat PhysBones are set up separately. Write the intended chains in `character.json`, so that both match.
