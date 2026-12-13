# BeastForge

Experimental Python toolkit for procedural creature modeling, anatomical volumes, surface detailing, mesh optimization, skeletal deformation and material baking. This is a public-release **candidate**, not a finished game-ready asset generator or a hosted AI service.

![Moonmantle geometry comparison](examples/moonmantle-comparison.png)

## Quick start

Python 3.10+; use a virtual environment. On macOS or Linux:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
mkdir output
python scripts/moonmantle_v03.py output/moonmantle.obj
python scripts/audit_obj.py output/moonmantle.obj --closed
python scripts/material_bake.py output/moonmantle.obj output/textured --profile shell --resolution 2048
```

On Windows, activate the environment with `.venv\Scripts\Activate.ps1` in PowerShell. Inspect the exported OBJ and MTL in a compatible 3D application. Blender and game-engine import have not been verified. The sample uses closed overlapping shells.

## Toolkit map

| Area | Modules |
| --- | --- |
| Geometry | `geometry`, `sculpt`, `organic`, `surface` |
| Anatomy | `anatomy`, `bodyplan`, `face`, `functional_anatomy` |
| Surface detail | `detail`, `creative`, `art_surface` |
| Mesh audit and optimization | `audit_obj`, `component_audit`, `optimize` |
| Experimental rigging | `rig`, `biological_rig`, `adaptive_binding`, `rig_export`, `motion_validation` |
| Texture baking | `material_bake` |

All modules are under `scripts/`. Import them from that directory for custom experiments. See their docstrings and included tests for examples.

![Texture experiments](examples/material-preview.png)

## Tests

```sh
cd scripts
python -m unittest discover -p 'test_*.py'
python selftest.py
```

This compact release retains selected independent tests rather than the complete development archive. See [release checks](docs/RELEASE_CHECKS.md) and [test log](docs/test-results.txt).

## Limitations

- Artist-authored parameters are required; there is no automatic text-to-creature interface.
- Basic topology checks do not detect all intersections or prove artistic quality.
- Rigging and animation are experimental, with limited validated motion ranges.
- UV mapping uses padded individual triangle charts; no normal-map baking is implemented.
- No Blender, Roblox or other engine import/playback validation is claimed.

## License status

No public license has been selected. Review source and asset rights and add an approved license before publishing or redistributing. Third-party dependencies have their own licenses.
