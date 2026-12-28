import bpy,sys
from pathlib import Path
base=Path(__file__).resolve().parent
for job in sys.argv[sys.argv.index('--')+1:]:
    name,scene,frame,w,samples=job.split(',')
    s=bpy.data.scenes[int(scene)-1]
    bpy.context.window.scene=s
    s.frame_set(int(frame))
    if name.startswith('Potret') or 'portrait' in name:
        for marker in s.timeline_markers:marker.camera=None
        s.camera=bpy.data.objects['Potret Garuda | 440']
    s.render.resolution_x=int(w)
    s.render.resolution_y=round(int(w)*9/16)
    s.render.resolution_percentage=100
    s.cycles.device='CPU'
    s.cycles.samples=int(samples)
    s.cycles.use_denoising=True
    s.cycles.denoiser='OPENIMAGEDENOISE'
    s.cycles.use_adaptive_sampling=False
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGB'
    s.render.image_settings.color_depth='8'
    s.render.filepath=str(base/(name+'.png'))
    print('JOB',name,s.name,s.camera.name,s.frame_current,flush=True)
    bpy.ops.render.render(write_still=True,scene=s.name)

