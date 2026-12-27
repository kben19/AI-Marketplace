"""Shared loading helpers for the QA and export scripts (needs bpy)."""
import json, os, re, struct, sys
import bpy, addon_utils

REQUIRED_BONES = ["hips", "spine", "head"] + [s + b for s in ("left", "right") for b in
    ("UpperArm", "LowerArm", "Hand", "UpperLeg", "LowerLeg", "Foot")]   # VRM 1.0 required humanoid bones
RECOMMENDED_BONES = ["chest", "neck", "leftShoulder", "rightShoulder", "leftEye", "rightEye", "leftToes", "rightToes"] + [
    s + f + j for s in ("left", "right") for f, js in (("Thumb", ("Metacarpal", "Proximal", "Distal")),
    *((x, ("Proximal", "Intermediate", "Distal")) for x in ("Index", "Middle", "Ring", "Little"))) for j in js]
# common rigs -> VRM names, compared lowercase with separators and prefixes removed
_ALIAS = {"pelvis": "hips", "upperchest": "chest", "spine1": "chest", "clavicle": "Shoulder", "shoulder": "Shoulder", "upperarm": "UpperArm",
    "arm": "UpperArm", "lowerarm": "LowerArm", "forearm": "LowerArm", "elbow": "LowerArm", "hand": "Hand", "wrist": "Hand",
    "upperleg": "UpperLeg", "upleg": "UpperLeg", "thigh": "UpperLeg", "lowerleg": "LowerLeg", "leg": "LowerLeg", "calf": "LowerLeg",
    "knee": "LowerLeg", "foot": "Foot", "ankle": "Foot", "toebase": "Toes", "toes": "Toes", "toe": "Toes", "eye": "Eye", "faceeye": "Eye"}
_CENTRE = ("hips", "spine", "chest", "neck", "head")

def argv():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]

def humanoid_map(arm):
    """{vrmBoneName: actualBoneName}, from exact VRM names first, then common aliases."""
    names = [b.name for b in arm.data.bones]; out = {}
    known = set(REQUIRED_BONES + RECOMMENDED_BONES)
    for n in names:
        if n in known: out[n] = n
    for n in names:
        k = re.sub(r"^(mixamorig\d*:?|j_bip_|j_adj_|bip\d*[ _]?|def-|valvebiped\.)", "", n, flags=re.I)
        side = ""
        m = re.match(r"^(left|right|l|r|c)[_\.\- ]", k, re.I) or re.match(r"^(left|right)", k, re.I)
        if m: side = m.group(1)[0].lower(); k = k[m.end():]
        else:
            m = re.search(r"[_\.\- ]?(left|right)$|[_\.\- ](l|r)$", k, re.I)
            if m: side = (m.group(1) or m.group(2))[0].lower(); k = k[:m.start()]
        k = re.sub(r"[^a-z0-9]", "", k.lower())
        if side in ("", "c"):
            t = k if k in _CENTRE else _ALIAS.get(k)
            if t in _CENTRE: out.setdefault(t, n)
        elif k in _ALIAS and _ALIAS[k] not in _CENTRE:
            out.setdefault({"l": "left", "r": "right"}[side] + _ALIAS[k], n)
    return out

def glb_json(path):
    with open(path, "rb") as f:
        head = f.read(20)
        if head[:4] != b"glTF": return {}
        return json.loads(f.read(struct.unpack("<I", head[12:16])[0]))

def load(path):
    """Open or import a model into a clean scene. Returns (meshes, armature or None)."""
    path = os.path.abspath(path)
    if not os.path.exists(path): sys.exit(f"ERROR: no such file: {path}")
    ext = os.path.splitext(path)[1].lower()
    if ext == ".blend": bpy.ops.wm.open_mainfile(filepath=path)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if ext in (".glb", ".gltf"): bpy.ops.import_scene.gltf(filepath=path)
        elif ext == ".vrm":   # a VRM is a GLB; the plain importer keeps mesh, skin and morphs without needing the add-on
            bpy.ops.import_scene.gltf(filepath=path)
        elif ext == ".fbx": bpy.ops.import_scene.fbx(filepath=path)
        elif ext == ".obj": bpy.ops.wm.obj_import(filepath=path)
        else: sys.exit(f"ERROR: unsupported file type {ext}")
    addon_utils.enable("cycles", default_set=True)
    # the glTF importer adds an Icosphere as a bone display shape: it is not part of the model
    shapes = {pb.custom_shape for o in bpy.data.objects if o.type == "ARMATURE" for pb in o.pose.bones if pb.custom_shape}
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and o not in shapes and not o.name.startswith("Icosphere") and not o.hide_render]
    arms = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    if not meshes: sys.exit("ERROR: the file has no visible mesh")
    return meshes, (max(arms, key=lambda a: len(a.data.bones)) if arms else None)

def is_outline(mod):
    return mod.type == "SOLIDIFY" and mod.use_flip_normals
