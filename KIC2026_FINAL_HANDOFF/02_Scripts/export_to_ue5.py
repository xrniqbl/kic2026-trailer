"""
Blender -> Unreal Engine 5 Clean Asset Exporter (KIC 2026 Trailer)
Menghasilkan paket ringan (<500 MB) di folder out/UE5_Export/:
  1. Garuda_Hero_Anim.usd   (Hero Garuda + Garuda_Rig + animasi frame 1-503)
  2. Tennis_Indoor_Senayan.fbx
  3. Monas_Landmark.fbx
  4. SCBD_Skyline.fbx       (Gedung SCBD + detail atap + traffic trails)
  5. Cameras_Anim.fbx       (Shot Awan, Shot Kota, Shot Stadion, FPV 35mm)

Jalankan di Blender:
  blender.exe -b Garuda-blue-hour-v2.blend --python export_to_ue5.py
"""

import os
import bpy


EXPORT_DIR = r"C:\Users\Iqbal\Documents\kic2026-trailer\out\UE5_Export"


def select_only(objs):
    bpy.ops.object.select_all(action="DESELECT")
    valid = []
    for o in objs:
        if o is not None and o.name in bpy.context.view_layer.objects:
            o.hide_set(False)
            o.select_set(True)
            valid.append(o)
    if valid:
        bpy.context.view_layer.objects.active = valid[0]
    return valid


def collect_hierarchy(root_names):
    objs = []
    seen = set()
    stack = []
    for n in root_names:
        o = bpy.data.objects.get(n)
        if o is not None:
            stack.append(o)
    while stack:
        cur = stack.pop()
        if cur.name in seen:
            continue
        seen.add(cur.name)
        objs.append(cur)
        stack.extend(cur.children)
    return objs


def collect_from_collection(col_name, types=("MESH",)):
    col = bpy.data.collections.get(col_name)
    if col is None:
        return []
    out = []
    seen = set()

    def walk(c):
        for o in c.objects:
            if o.type in types and o.name not in seen and not o.hide_render:
                seen.add(o.name)
                out.append(o)
        for ch in c.children:
            walk(ch)

    walk(col)
    return out


def export_fbx(filepath, objs, bake_anim=False):
    valid = select_only(objs)
    if not valid:
        print(f"[SKIP] Tidak ada objek untuk {os.path.basename(filepath)}")
        return
    bpy.ops.export_scene.fbx(
        filepath=filepath,
        use_selection=True,
        apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z",
        axis_up="Y",
        use_mesh_modifiers=True,
        mesh_smooth_type="FACE",
        add_leaf_bones=False,
        bake_anim=bake_anim,
        bake_anim_use_nla_strips=False,
        bake_anim_use_all_actions=False,
        bake_anim_step=1.0,
        path_mode="AUTO",
    )
    size_mb = os.path.getsize(filepath) / (1024 * 1024) if os.path.exists(filepath) else 0.0
    print(f"[OK] {os.path.basename(filepath)} ({len(valid)} objs, {size_mb:.2f} MB)")


def export_garuda_usd(filepath, objs):
    valid = select_only(objs)
    if not valid:
        print(f"[SKIP] Garuda tidak ditemukan untuk {os.path.basename(filepath)}")
        return
    try:
        bpy.ops.wm.usd_export(
            filepath=filepath,
            selected_objects_only=True,
            export_animation=True,
            export_materials=True,
            export_normals=True,
            export_uvmaps=True,
            export_armatures=True,
            generate_preview_surface=True,
            use_instancing=False,
        )
        size_mb = os.path.getsize(filepath) / (1024 * 1024) if os.path.exists(filepath) else 0.0
        print(f"[OK] {os.path.basename(filepath)} ({len(valid)} objs, {size_mb:.2f} MB)")
    except Exception as exc:
        # Fallback ke FBX animasi jika USD exporter menolak opsi tertentu di versi Blender tertentu
        fbx_fallback = os.path.splitext(filepath)[0] + ".fbx"
        print(f"[WARN] USD export gagal ({exc}), fallback ke FBX: {os.path.basename(fbx_fallback)}")
        export_fbx(fbx_fallback, valid, bake_anim=True)


def main():
    os.makedirs(EXPORT_DIR, exist_ok=True)
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = min(scene.frame_end, 503)

    # 1. Hero Garuda + Rig + Animasi (.fbx skeletal — menghindari crash Blender 5.3 usd_writer_armature.cc)
    garuda_objs = collect_hierarchy(["Garuda_Rig", "Garuda", "Hero_Garuda"])
    usd_stale = os.path.join(EXPORT_DIR, "Garuda_Hero_Anim.usd")
    if os.path.exists(usd_stale):
        os.remove(usd_stale)
    export_fbx(os.path.join(EXPORT_DIR, "Garuda_Hero_Anim.fbx"), garuda_objs, bake_anim=True)

    # 2. Tennis Indoor Senayan (.fbx)
    stadium_objs = collect_hierarchy(["Tennis Indoor Senayan", "Tennis Indoor", "Senayan papan nama", "Senayan dinding", "Senayan plaza"])
    stadium_objs = [o for o in stadium_objs if o.type in ("MESH", "EMPTY", "FONT")]
    export_fbx(os.path.join(EXPORT_DIR, "Tennis_Indoor_Senayan.fbx"), stadium_objs, bake_anim=False)

    # 3. Monas Landmark (.fbx)
    monas_objs = [o for o in bpy.data.objects if o.name.lower().startswith("monas") and o.type in ("MESH", "EMPTY")]
    export_fbx(os.path.join(EXPORT_DIR, "Monas_Landmark.fbx"), monas_objs, bake_anim=False)

    # 4. SCBD Skyline + Detail Atap + Traffic Trails (.fbx)
    scbd_objs = collect_from_collection("SCBD_Buildings", types=("MESH",))
    for extra in ("KIC_SCBD_Roof_Parapets_HVAC", "KIC_SCBD_Roof_Antennas", "KIC_SCBD_Roof_AviationBeacons",
                  "KIC_City_Traffic_Headlights", "KIC_City_Traffic_Taillights"):
        eo = bpy.data.objects.get(extra)
        if eo is not None:
            scbd_objs.append(eo)
    export_fbx(os.path.join(EXPORT_DIR, "SCBD_Skyline.fbx"), scbd_objs, bake_anim=False)

    # 5. Kamera Animasi (.fbx)
    cam_objs = [bpy.data.objects.get(n) for n in ("Shot Awan", "Shot Kota", "Shot Stadion", "FPV 35mm")]
    cam_objs = [c for c in cam_objs if c is not None]
    export_fbx(os.path.join(EXPORT_DIR, "Cameras_Anim.fbx"), cam_objs, bake_anim=True)

    total_mb = sum(
        os.path.getsize(os.path.join(EXPORT_DIR, f))
        for f in os.listdir(EXPORT_DIR)
        if os.path.isfile(os.path.join(EXPORT_DIR, f))
    ) / (1024 * 1024)
    print(f"=== EXPORT SELESAI -> {EXPORT_DIR} (Total: {total_mb:.2f} MB) ===")


if __name__ == "__main__":
    main()
