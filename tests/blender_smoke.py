"""Run using Blender 4.2+ in background, no GUI required."""
import bpy,sys,tempfile,zipfile
from pathlib import Path
with tempfile.TemporaryDirectory() as d:
    archive=Path(sys.argv[sys.argv.index('--')+1]).resolve()
    with zipfile.ZipFile(archive) as z:z.extractall(d)
    sys.path.insert(0,d)
    import beastforge_studio as bf
    bf.register()
    try:
        initial=set(o.name for o in bpy.data.objects)
        for preset in bf.PRESETS:
            p=bpy.context.scene.beastforge;p.preset=preset;p.palette='frost';p.width=1.1
            assert bpy.ops.beastforge.generate()=={'FINISHED'}
            obj=bpy.context.active_object
            assert obj['beastforge_preset']==preset
            assert len(obj.data.polygons)==obj['beastforge_triangles']
            assert len(obj.vertex_groups)>20
            assert len(obj.data.materials)>5
            assert all(m.use_nodes for m in obj.data.materials)
            assert any(n.bl_idname=='ShaderNodeBump' for m in obj.data.materials for n in m.node_tree.nodes)
            assert initial.issubset(set(o.name for o in bpy.data.objects))
        print('BeastForge Blender smoke: all three presets passed')
    finally:bf.unregister()
