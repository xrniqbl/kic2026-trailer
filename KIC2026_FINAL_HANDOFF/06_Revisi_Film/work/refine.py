import bpy
O=bpy.data.objects
def framing(night):
    if not night:
        O['Kamera rig'].data.lens=32.5
        return
    # Single sustained lens change as we leave the orbit. No per-beat zoom.
    awan=O['Shot Awan'].data
    awan.lens=25.6
    awan.shift_y=.094
    for name,keys in [
        ('Shot Kota',[(80,21.5,.027),(195,21.5,.027),(289,26.2,.060),(349,26.2,.043)]),
        ('Shot Stadion',[(344,29.4,0.),(368,29.4,.008),(405,29.4,.104),(439,29.4,0.),(503,29.4,0.)])]:
        cam=O[name].data
        for f,mm,y in keys:
            cam.lens=mm
            cam.shift_y=y
            cam.keyframe_insert('lens',frame=f)
            cam.keyframe_insert('shift_y',frame=f)
    bpy.context.scene.frame_set(440)

night=len(bpy.data.scenes)==1
framing(night)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath,compress=True)

