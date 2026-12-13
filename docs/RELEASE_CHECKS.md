# v0.2.0 release candidate checks

- Existing toolkit retained, new preset and material scripts added.
- Repository MIT license retained. Review rights to included contributions and assets before publishing.
- 75 selected unit tests and six original self-tests passed locally (81 total). These include 11 new tests covering presets, control bounds, deterministic output, palette preservation and portable maps. The historical development archive and fixture-dependent tests are not bundled.
- Three original preset variants generated and audited: no boundary, nonmanifold or inconsistent edges in the reported checks. See `examples/studio-reports.json`.
- Four 2048 x 2048 maps baked per example, without changing geometry. The gallery shows actual software previews of solid and baked base colors. It does not visualize roughness, metallic or height, and is not a Blender render.
- Standalone Blender zip assembled with dependency-free geometry modules. Native Blender execution is pending; the headless smoke test is provided. Blender UI, import/export, deformation and Roblox integration must still be tested separately.
- The public repository was not modified by the local release build. Review the update, push and wait for GitHub CI before creating a release.
- No claims of production quality, community adoption or sponsorship-program eligibility are made.
