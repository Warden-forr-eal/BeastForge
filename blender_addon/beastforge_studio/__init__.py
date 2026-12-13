"""BeastForge Studio: native editable Blender meshes, no external dependencies."""
bl_info = {'name':'BeastForge Studio','author':'BeastForge contributors','version':(0,2,0),
           'blender':(4,2,0),'location':'3D View > Sidebar > BeastForge',
           'description':'Generate and customize original procedural creature presets','category':'Add Mesh'}
import bpy
from bpy.props import EnumProperty, FloatProperty, BoolProperty, PointerProperty
from .core.studio_core import Settings, PRESETS, PALETTES, build, validate_mesh, material_role


def linear(v):
    return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4


def create_material(name, color, profile, s):
    role=material_role(name,profile)
    mat=bpy.data.materials.new('BF '+name)
    rgb=tuple(linear(c) for c in color)
    mat.diffuse_color=(*rgb,1)
    mat.use_nodes=True
    n=mat.node_tree.nodes; links=mat.node_tree.links
    n.clear(); output=n.new('ShaderNodeOutputMaterial'); output.location=(650,80)
    bs=n.new('ShaderNodeBsdfPrincipled');bs.location=(370,80)
    links.new(bs.outputs['BSDF'],output.inputs['Surface'])
    bs.inputs['Base Color'].default_value=(*rgb,1)
    base_rough={'metal':.30,'gloss':.25,'horn':.48,'fur':.78,'marine':.38,'shell':.48}[role]
    bs.inputs['Roughness'].default_value=max(.05,min(.97,base_rough+(s.roughness-.5)*.6))
    bs.inputs['Metallic'].default_value=s.metallic if role=='metal' else 0
    if s.grain==0 or role=='gloss':return mat
    coord=n.new('ShaderNodeTexCoord');coord.location=(-800,100)
    mapping=n.new('ShaderNodeVectorMath');mapping.operation='MULTIPLY';mapping.location=(-610,-40)
    mapping.inputs[1].default_value={'fur':(4,1.1,5),'shell':(1,3,1),'marine':(2,1,2),'horn':(3,3,.8),'metal':(1,1,1)}[role]
    links.new(coord.outputs['Object'],mapping.inputs[0])
    noise=n.new('ShaderNodeTexNoise');noise.location=(-380,100);noise.inputs['Scale'].default_value=12
    noise.inputs['Detail'].default_value=3;noise.inputs['Roughness'].default_value=.65
    links.new(mapping.outputs['Vector'],noise.inputs['Vector'])
    broad=n.new('ShaderNodeTexNoise');broad.location=(-610,250);broad.inputs['Scale'].default_value=2.2
    broad.inputs['Detail'].default_value=2;links.new(coord.outputs['Object'],broad.inputs['Vector'])
    ramp=n.new('ShaderNodeValToRGB');ramp.location=(-100,260)
    amp=s.grain*({'metal':.16,'horn':.22,'fur':.38,'marine':.24,'shell':.30}[role])
    ramp.color_ramp.elements[0].position=.15;ramp.color_ramp.elements[0].color=(*(c*(1-amp) for c in rgb),1)
    ramp.color_ramp.elements[1].position=.85;ramp.color_ramp.elements[1].color=(*(min(1,c*(1+amp)) for c in rgb),1)
    links.new(broad.outputs['Fac'],ramp.inputs['Fac']);links.new(ramp.outputs['Color'],bs.inputs['Base Color'])
    bump=n.new('ShaderNodeBump');bump.location=(80,-100);bump.inputs['Strength'].default_value=s.grain*.45
    bump.inputs['Distance'].default_value={'fur':.022,'shell':.030,'marine':.016,'horn':.014,'metal':.008}[role]
    links.new(noise.outputs['Fac'],bump.inputs['Height']);links.new(bump.outputs['Normal'],bs.inputs['Normal'])
    return mat


def create_creature(context,s):
    source=build(s);report,groups=validate_mesh(source)
    if report['errors']:raise ValueError('; '.join(report['errors'][:5]))
    label,_,profile=PRESETS[s.preset]
    mesh=bpy.data.meshes.new(label+' mesh'); obj=None; mats=[]
    try:
        mesh.from_pydata(source.vertices,[],[(a-1,b-1,c-1) for a,b,c,_,_ in source.faces]);mesh.update()
        if mesh.validate(verbose=False):raise ValueError('Blender corrected unexpected mesh errors')
        ids={}
        for name,color in source.materials.items():
            mat=create_material(name,color,profile,s);mats.append(mat);ids[name]=len(mesh.materials);mesh.materials.append(mat)
        for poly,face in zip(mesh.polygons,source.faces):
            poly.material_index=ids[face[4]];poly.use_smooth=s.smooth
        obj=bpy.data.objects.new(label,mesh)
        for group,indices in groups.items():obj.vertex_groups.new(name=group).add(sorted(indices),1.,'REPLACE')
        obj['beastforge_preset']=s.preset;obj['beastforge_triangles']=report['triangles']
        import json
        obj['beastforge_settings']=json.dumps(s.to_dict())
        context.collection.objects.link(obj);obj.location=context.scene.cursor.location
        for other in context.selected_objects:other.select_set(False)
        obj.select_set(True);context.view_layer.objects.active=obj
        return obj,report
    except Exception:
        if obj is not None:bpy.data.objects.remove(obj,do_unlink=True)
        if mesh.users==0:bpy.data.meshes.remove(mesh)
        for mat in mats:
            if mat.users==0:bpy.data.materials.remove(mat)
        raise


class BFSettings(bpy.types.PropertyGroup):
    preset:EnumProperty(name='Creature',items=[(p,label,'Original '+label+' preset') for p,(label,_,_) in PRESETS.items()])
    palette:EnumProperty(name='Palette',items=[(p,p.title(),'Preserve material roles') for p in PALETTES])
    width:FloatProperty(name='Width',default=1,min=.75,max=1.25)
    length:FloatProperty(name='Length',default=1,min=.75,max=1.25)
    height:FloatProperty(name='Height',default=1,min=.75,max=1.25)
    head_width:FloatProperty(name='Front width',default=1,min=.75,max=1.25,description='Gradually change front-region width; not independent head sculpting')
    span:FloatProperty(name='Outer span',default=1,min=.75,max=1.25,description='Adjust outer limbs, fins or antlers using a continuous deformation')
    grain:FloatProperty(name='Surface detail',default=.65,min=0,max=1)
    roughness:FloatProperty(name='Roughness bias',default=.5,min=0,max=1)
    metallic:FloatProperty(name='Metal accents',default=.65,min=0,max=1)
    smooth:BoolProperty(name='Smooth shading',default=True)


class BFGenerate(bpy.types.Operator):
    bl_idname='beastforge.generate';bl_label='Generate creature';bl_options={'REGISTER','UNDO'}
    @classmethod
    def poll(cls,context):return context.mode=='OBJECT'
    def execute(self,context):
        props=context.scene.beastforge
        s=Settings(**{k:getattr(props,k) for k in Settings.__dataclass_fields__})
        try:obj,report=create_creature(context,s)
        except Exception as exc:self.report({'ERROR'},str(exc));return {'CANCELLED'}
        self.report({'INFO'},f"{obj.name}: {report['triangles']:,} triangles, {report['groups']} named regions")
        return {'FINISHED'}


class BFPanel(bpy.types.Panel):
    bl_label='BeastForge Studio';bl_idname='BEASTFORGE_PT_studio';bl_space_type='VIEW_3D';bl_region_type='UI';bl_category='BeastForge'
    def draw(self,context):
        layout=self.layout;p=context.scene.beastforge
        layout.prop(p,'preset');box=layout.box();box.label(text='Proportions')
        for key in ('width','length','height','head_width','span'):box.prop(p,key,slider=True)
        box=layout.box();box.label(text='Materials')
        for key in ('palette','grain','roughness','metallic','smooth'):box.prop(p,key)
        layout.operator('beastforge.generate',icon='MESH_DATA');layout.label(text='Creates a new editable mesh.')
        obj=context.active_object
        if obj and 'beastforge_triangles' in obj:layout.label(text=f"{obj['beastforge_triangles']:,} source triangles")
        layout.label(text='Use Material Preview to see shaders.')


CLASSES=(BFSettings,BFGenerate,BFPanel)
def register():
    for cls in CLASSES:bpy.utils.register_class(cls)
    bpy.types.Scene.beastforge=PointerProperty(type=BFSettings)
def unregister():
    del bpy.types.Scene.beastforge
    for cls in reversed(CLASSES):bpy.utils.unregister_class(cls)
