# Body, hands, feet

Basis: joint positions tested through `k.joints`; `body_kit.py` tested on one full character; loop advice is standard practice.

- Pose: A-pose, arms about 45 degrees down, palms facing the thighs, feet flat and slightly apart. VRM export converts to T-pose by itself.
- Start from `k.joints(height)`, change the joints to match the art, then build limbs through them, so that mesh and skeleton agree.
- `body_kit.Body` makes body, hands with five fingers and feet with toes in one smooth surface, with weights. Change its rows, not the mesh.
- Limbs are never straight tubes: the thigh bows forward, the calf backward, the widest calf point is in the upper third. Taper at knee, ankle, elbow and wrist.
- Shoulders: the slope from neck to arm must be one curve. A step where a sleeve or arm starts is the most common body defect.
- Loops: 3 at each elbow and knee, 2 per finger joint, a ring at the wrist, armpit and hip crease.
- Hands are read right after the face. Finger lengths differ (middle longest, little finger ends at the last joint of the ring finger), the thumb starts low and turns 40-60 degrees from the palm. Avoid mitten shapes even in blockout: they hide scale errors.
- Feet: heel, arch and toe are three volumes. High heels move the ankle joint, so set it before rigging.
- Delete body faces that clothing always covers. It saves polygons and prevents skin showing through. Keep a full copy in the master, hidden from render.
