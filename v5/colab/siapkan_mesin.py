"""Dijalankan di mesin Colab: pasang Blender 5.3, buka paket, cek GPU."""
import os, subprocess, zipfile
sh = lambda c: subprocess.run(c, shell=True, check=True)
print(subprocess.run("nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader; nproc; free -g | sed -n 2p", shell=True, capture_output=True, text=True).stdout)
if not os.path.exists("/content/blender/blender"):
    sh("apt-get -qq update && apt-get -qq install -y libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libegl1 libxkbcommon0 libsm6 xz-utils > /dev/null")
    sh("curl -sSL -o /content/b.tar.xz https://download.blender.org/release/Blender5.3/blender-5.3.0-linux-x64.tar.xz")
    sh("mkdir -p /content/blender && tar -xf /content/b.tar.xz -C /content/blender --strip-components=1")
if os.path.exists("/content/paket.zip"):
    zipfile.ZipFile("/content/paket.zip").extractall("/content/kerja")
cek = """
import bpy
p = bpy.context.preferences.addons['cycles'].preferences
for t in ('OPTIX', 'CUDA'):
    p.compute_device_type = t
    p.refresh_devices()
    print('PERANGKAT', t, [d.name for d in p.devices if d.type == t])
"""
open("/content/cek.py", "w").write(cek)
print(subprocess.run("/content/blender/blender -b --python /content/cek.py 2>&1 | grep -E 'PERANGKAT|Blender 5|rror'", shell=True, capture_output=True, text=True).stdout)
print("MESIN SIAP")
