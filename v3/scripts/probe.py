import bpy,os,sys
R=sys.argv[-1]
print("ADDON",[a for a in bpy.context.preferences.addons.keys() if "mpfb" in a])
import importlib
m=importlib.import_module("bl_ext.user_default.mpfb"); root=os.path.dirname(m.__file__); print("ROOT",root)
for d,_,f in os.walk(root+"/data"):
    if d.count(os.sep)-root.count(os.sep)<=3: print("DATA",os.path.relpath(d,root),len(f),f[:5])
from bl_ext.user_default.mpfb.services.humanservice import HumanService
print("HS",[x for x in dir(HumanService) if not x.startswith("_")])
from bl_ext.user_default.mpfb.services.targetservice import TargetService
print("TS",[x for x in dir(TargetService) if not x.startswith("_")])
o=HumanService.create_human(); print("HUMAN",o.name,len(o.data.vertices),tuple(round(v,2) for v in o.dimensions),"VG",len(o.vertex_groups),[g.name for g in o.vertex_groups][:60])
try:
    rig=HumanService.add_builtin_rig(o,"cmu_mb"); print("RIG",rig.name,[(b.name,tuple(round(v,2) for v in b.head_local)) for b in rig.data.bones])
except Exception as e: print("RIGERR",repr(e))
bpy.ops.wm.save_as_mainfile(filepath=R+"/v3/probe.blend")
