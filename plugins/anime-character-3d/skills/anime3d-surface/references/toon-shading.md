# Toon shading

Basis: thresholds and outline method tested here. Engine notes are standard practice, not yet tested by this project.

## Dirty shadows on the face

Try in this order and render after each step:
1. Lower the face threshold so that shadow appears only under the jaw and at the far side.
2. Replace the normals: copy them from a smooth ellipsoid around the head (Data Transfer modifier, custom normals), keeping the real ones at the jaw line.
3. Paint a face shadow map (threshold per pixel, light angle against pixel value). This is how large anime games get the clean triangle under the eye. It needs engine shader support.

Adding polygons does not help, and usually makes it worse.

## Hair

- One broad shine band that follows the head's curve, broken by the clumps. Not one streak per clump.
- Paint the band in the texture for portability, or use a matcap for engines that support it.

## Outlines

- Inverted hull: tested, works everywhere geometry works. Costs double triangles while active, so the exporter removes it and the engine or MToon draws its own.
- Vary the width: thinner at the face and fingers. Colour: dark hue of the material, not black.

## Per engine

| Target | Shader | Take over by hand |
|---|---|---|
| VRM apps | MToon, written by our exporter | nothing, but check outline width |
| VRChat PC | lilToon or Poiyomi | assign lit and shade textures, threshold, outline |
| VRChat mobile | VRChat's own mobile toon shader | one texture, no outline; redraw shading into it if needed |
| Unity or Unreal game | project toon shader | everything: pass on the values table from `character.json` |
| Game mods | the game's own shader | read the mod project's rules first |
