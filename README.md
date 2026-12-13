# BeastForge Studio

**v0.2.0 release candidate** — an experimental, open-source creature modeling toolkit and a standalone Blender add-on. Build editable creature presets, adjust their proportions and colors, and generate portable texture maps. No API key or paid service is required.

![Three generated creature presets, solid and textured](examples/studio-gallery.png)

Software-rendered geometry and baked base color, not Blender screenshots or engine renders.

## Install in Blender

Target: Blender 4.2 or newer. Download `BeastForge-Studio-Blender.zip` from the release assets when published, or build it locally with `python3 tools/build_addon.py dist/BeastForge-Studio-Blender.zip`. Do not extract the add-on zip for normal installation.

1. Open Blender, then **Edit > Preferences > Add-ons**.
2. Use the upper-right menu and **Install from Disk** (legacy add-on), choose the zip, and enable **BeastForge Studio**.
3. Open the 3D View, press **N**, and select the **BeastForge** tab.
4. Choose a creature, adjust proportions and materials, then select **Generate creature**. Use Material Preview to inspect shaders.

The operator creates a new mesh at the 3D cursor, leaves existing objects intact, and assigns named anatomical vertex groups. Slider changes apply to the next generated mesh; they do not live-edit existing meshes. Native Blender verification is pending. See [installation and smoke testing](docs/BLENDER.md).

## Presets

| Creature | Design | Default triangles |
| --- | --- | ---: |
| Moonmantle | Armored scarab | 11,964 |
| Tideveil | Aquatic ray | 8,048 |
| Vesperhart | Antlered frost stag | 11,844 |

The add-on includes width, length, height, front width and outer-span controls, four palettes, surface grain, roughness bias and metallic accents. Presets retain their authored topology; proportion changes are continuous coordinate deformations. These are original existing designs repackaged as editable presets, not newly hand-sculpted AAA assets.

## Command-line quick start

Python 3.10+. Create a virtual environment for optional material-baking dependencies:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
mkdir -p output
python scripts/studio_cli.py moonmantle output/moonmantle.obj --palette ember --width 1.12
python scripts/audit_obj.py output/moonmantle.obj --closed
python scripts/studio_materials.py output/moonmantle.obj output/moonmantle-textured --profile shell --resolution 2048
```

Use `python scripts/studio_cli.py --help` for other presets and controls. Windows PowerShell activation: `.venv\Scripts\Activate.ps1`. Geometry generation itself uses only the standard library. Portable material baking needs NumPy and Pillow. The textured output includes an OBJ, MTL and four PNG maps (base color, roughness, metallic, height); keep them together. The native Blender node materials are a separate workflow, not automatically baked into the portable maps.

## Toolkit map

| Area | Modules |
| --- | --- |
| Presets & customization | `studio_core`, `studio_cli`, `moonmantle_v03`, `tideveil_v04`, `vesperhart` |
| Geometry | `geometry`, `sculpt`, `organic`, `surface` |
| Anatomy | `anatomy`, `bodyplan`, `face`, `functional_anatomy` |
| Surface detail | `detail`, `creative`, `art_surface` |
| Mesh audit & optimization | `audit_obj`, `component_audit`, `optimize` |
| Experimental rigging | `rig`, `biological_rig`, `adaptive_binding`, `rig_export`, `motion_validation` |
| Texture baking | `material_bake`, `studio_materials` |
| Blender integration | `blender_addon`, `tools/build_addon.py` |

## Tests

```sh
cd scripts
python -m unittest discover -p 'test_*.py'
python selftest.py
```

Local selected tests passed; see [release checks](docs/RELEASE_CHECKS.md) and [test log](docs/test-results.txt). Run the included Blender smoke test separately before claiming Blender compatibility.

## Limitations

- Preset-based generation, not text-to-3D AI. No arbitrary species generator or live slider editing of existing objects.
- Geometry uses closed overlapping shells; checks do not establish self-intersection-free geometry, deformation readiness or artistic quality.
- Rigging remains experimental and is not exposed through this add-on.
- Portable UVs use padded triangle charts, which are inefficient compared with hand-authored UV islands. Height maps are not tangent-space normal maps.
- Blender add-on runtime, Roblox importing and in-engine playback have not been verified here.

## License

BeastForge is released under the MIT License. See [LICENSE](LICENSE) for details. Third-party dependencies retain their respective licenses.
