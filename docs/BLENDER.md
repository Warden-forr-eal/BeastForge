# BeastForge Studio for Blender

## Install and generate

Use Blender 4.2+. Install `BeastForge-Studio-Blender.zip` directly from Preferences > Add-ons > Install from Disk, enable it, then press N in the 3D View and open BeastForge. In Object Mode choose a preset and press Generate creature. A new native editable mesh is created at the 3D cursor. Existing meshes are not overwritten. Move the new object away before generating another version. Use Material Preview or Rendered view for the procedural shaders. The status line reports original triangle count and named groups.

Controls act on the next generation: width, length, height, front width and outer span each range from 0.75 to 1.25. Front width and span are broad continuous deformations, not independent anatomical sculpting. Original, frost, ember and forest palettes preserve protected metal, horn and gloss materials. Surface detail, roughness bias, metallic accents and smooth shading control native Blender materials. Use Edit Mode to refine geometry. These meshes are not automatically rigged, welded or unwrapped by the add-on.

## Build and smoke-test

From the repository root:

```sh
python3 tools/build_addon.py dist/BeastForge-Studio-Blender.zip
blender -b --factory-startup --python-exit-code 1 --python tests/blender_smoke.py -- dist/BeastForge-Studio-Blender.zip
```

On macOS, if `blender` is not on PATH, replace it with `/Applications/Blender.app/Contents/MacOS/Blender` (adjust if installed elsewhere). The smoke test extracts the add-on to a temporary folder, registers it, generates all three presets, verifies object and material metadata, and checks that initial objects remain present. It does not test Preferences installation or visual quality. Test the actual zip in the GUI as well. This test is supplied but has not been executed in Blender in the release-building environment.

## Portable assets and export

The CLI can generate the same authored geometry, proportion variants and palettes without Blender. `studio_materials.py` generates a separate UV-mapped OBJ with base color, roughness, metallic and height PNGs. Use at least 2048 resolution for the bundled full-detail presets; 1024 is supported only for smaller meshes with sufficient chart padding. To use the textured sample, import its `textured.obj` with the adjacent MTL and image files. Depending on the importing application, you may need to manually connect roughness, metallic and height maps; those are non-color data. Do not connect height as if it were a tangent-space normal map. Blender-native procedural nodes do not necessarily survive OBJ or game-engine export. Bake or author a suitable export material, verify UVs, and inspect in the target application.

## Report issues

Include Blender version, OS, preset, controls, exact error text, and a minimal reproduction. Never upload private project assets or credentials. Do not publish production compatibility claims without a successful smoke test and manual import check.
