import bpy,time,sys
s=bpy.context.scene
print("ENGINES",[e.identifier for e in s.render.bl_rna.properties['engine'].enum_items])
p=bpy.context.preferences.addons['cycles'].preferences
for t in ('HIP','ONEAPI','OPTIX','CUDA'):
    try: p.compute_device_type=t; p.get_devices(); print(t,[(d.name,d.type) for d in p.devices])
    except Exception as e: print(t,"no",e)
bpy.ops.mesh.primitive_torus_add(location=(0,0,2)); m=bpy.data.materials.new("g"); m.use_nodes=True
b=m.node_tree.nodes["Principled BSDF"]; b.inputs["Metallic"].default_value=1; b.inputs["Base Color"].default_value=(1,.6,.15,1); b.inputs["Roughness"].default_value=.2
bpy.context.object.data.materials.append(m)
s.render.resolution_x,s.render.resolution_y=1920,1080
for e in ('BLENDER_EEVEE','CYCLES'):
    try:
        s.render.engine=e
        if e=='CYCLES': s.cycles.samples=32; s.cycles.use_denoising=True
        else: s.eevee.taa_render_samples=32
        for i in range(2):
            t=time.time(); s.render.filepath=f"//../renders/test/{e}.png"; s.render.filepath=sys.argv[-1]+f"/{e}.png"; bpy.ops.render.render(write_still=True); print("TIME",e,round(time.time()-t,2))
    except Exception as x: print("FAIL",e,x)
