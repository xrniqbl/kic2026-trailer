"""
Unreal Engine 5.4 / 5.5+ Auto Import & Cinematic Blue Hour Setup (KIC 2026)
Dijalankan di dalam Unreal Editor (Tools > Execute Python Script)
atau langsung via Antigravity MCP `unreal-mcp` -> `editor_run_python`.

PRASYARAT UE5:
  1. Edit > Plugins > aktifkan "Python Editor Script Plugin" (dan "USD Importer" untuk file .usd).
  2. Edit > Project Settings > Python > centang "Enable Remote Execution".
  3. Sesuaikan EXPORT_DIR di bawah jika folder UE5_Export dipindah ke mesin GPU / Cloud GPU.
"""

import os
import unreal


EXPORT_DIR = r"C:\Users\Iqbal\Documents\kic2026-trailer\out\UE5_Export"
DEST_PATH = "/Game/KIC_Trailer"


def import_fbx(filename, subfolder, skeletal=False):
    src = os.path.join(EXPORT_DIR, filename)
    if not os.path.exists(src):
        unreal.log_warning(f"[KIC] File tidak ditemukan, dilewati: {src}")
        return None
    task = unreal.AssetImportTask()
    task.filename = src
    task.destination_path = f"{DEST_PATH}/{subfolder}"
    task.automated = True
    task.save = True
    task.replace_existing = True

    opts = unreal.FbxImportUI()
    opts.import_mesh = True
    opts.import_textures = True
    opts.import_materials = True
    opts.import_as_skeletal = skeletal
    if not skeletal:
        opts.static_mesh_import_data.combine_meshes = False
        opts.static_mesh_import_data.auto_generate_collision = False
    task.options = opts

    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    unreal.log(f"[KIC] Imported FBX: {filename} -> {task.destination_path}")
    return task.get_editor_property("imported_object_paths")


def import_usd_stage(filename):
    src = os.path.join(EXPORT_DIR, filename)
    if not os.path.exists(src):
        unreal.log_warning(f"[KIC] USD tidak ditemukan, coba fallback FBX: {src}")
        fbx_alt = os.path.splitext(filename)[0] + ".fbx"
        return import_fbx(fbx_alt, "Hero_Garuda", skeletal=True)
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    stage_cls = getattr(unreal, "UsdStageActor", None)
    if stage_cls is None:
        unreal.log_warning("[KIC] Plugin USD Importer belum aktif; aktifkan USD Importer terlebih dahulu.")
        return None
    actor = actor_sub.spawn_actor_from_class(stage_cls, unreal.Vector(0, 0, 0))
    actor.set_actor_label("KIC_Garuda_Hero_USD")
    actor.set_editor_property("root_layer", unreal.FilePath(src))
    unreal.log(f"[KIC] Spawned USD Stage: {src}")
    return actor


def spawn_blue_hour_environment():
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

    # 1. DirectionalLight (Low Twilight Sun -2 deg, warm horizon rim)
    sun = actor_sub.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 1000))
    sun.set_actor_label("KIC_Twilight_Sun")
    sun.set_actor_rotation(unreal.Rotator(-2.0, -35.0, 0.0), False)
    sc = sun.get_component_by_class(unreal.DirectionalLightComponent)
    sc.set_intensity(1.8)
    sc.set_light_color(unreal.LinearColor(1.0, 0.58, 0.28, 1.0))
    sc.set_editor_property("atmosphere_sun_light", True)
    sc.set_editor_property("volumetric_scattering_intensity", 2.0)

    # 2. SkyAtmosphere (Physical Blue Hour scattering)
    sky_atm = actor_sub.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0))
    sky_atm.set_actor_label("KIC_SkyAtmosphere")

    # 3. SkyLight (Real Time Capture untuk Lumen GI & reflections)
    sky_l = actor_sub.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 1200))
    sky_l.set_actor_label("KIC_SkyLight_Lumen")
    slc = sky_l.get_component_by_class(unreal.SkyLightComponent)
    slc.set_editor_property("real_time_capture", True)
    slc.set_intensity(1.2)
    slc.set_light_color(unreal.LinearColor(0.55, 0.72, 1.0, 1.0))

    # 4. ExponentialHeightFog + Volumetric Fog
    fog = actor_sub.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 100))
    fog.set_actor_label("KIC_BlueHour_VolumetricFog")
    fc = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
    fc.set_editor_property("fog_density", 0.008)
    fc.set_editor_property("fog_height_falloff", 0.12)
    fc.set_editor_property("volumetric_fog", True)
    fc.set_editor_property("volumetric_fog_scattering_distribution", 0.65)
    fc.set_editor_property("volumetric_fog_albedo", unreal.Color(122, 158, 224, 255))

    # 5. PostProcessVolume (Unbound, ACES filmic look, Bloom, Vignette, CA)
    ppv = actor_sub.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
    ppv.set_actor_label("KIC_BlueHour_PostProcess")
    ppv.set_editor_property("unbound", True)
    st = ppv.get_editor_property("settings")
    st.set_editor_property("override_bloom_intensity", True)
    st.set_editor_property("bloom_intensity", 0.55)
    st.set_editor_property("override_bloom_threshold", True)
    st.set_editor_property("bloom_threshold", 1.5)
    st.set_editor_property("override_scene_fringe_intensity", True)
    st.set_editor_property("scene_fringe_intensity", 0.35)
    st.set_editor_property("override_vignette_intensity", True)
    st.set_editor_property("vignette_intensity", 0.35)
    st.set_editor_property("override_color_gain", True)
    st.set_editor_property("color_gain", unreal.Vector4(1.04, 1.01, 0.95, 1.0))
    st.set_editor_property("override_color_offset", True)
    st.set_editor_property("color_offset", unreal.Vector4(-0.004, 0.0, 0.006, 0.0))

    # 6. 3 Hero RectLights untuk Garuda (koordinat Blender x100 cm, Y terbalik pada konversi standar UE)
    hero_center = unreal.Vector(15000.0, -12000.0, 1800.0)

    def spawn_hero_rect(label, offset, color, intensity, w, h):
        rl = actor_sub.spawn_actor_from_class(unreal.RectLight, hero_center + offset)
        rl.set_actor_label(label)
        rot = unreal.MathLibrary.find_look_at_rotation(hero_center + offset, hero_center)
        rl.set_actor_rotation(rot, False)
        rc = rl.get_component_by_class(unreal.RectLightComponent)
        rc.set_intensity(intensity)
        rc.set_light_color(unreal.LinearColor(*color, 1.0))
        rc.set_editor_property("source_width", w)
        rc.set_editor_property("source_height", h)
        return rl

    spawn_hero_rect("KIC_Hero_Golden_Rim", unreal.Vector(1800.0, 1600.0, 1400.0), (1.0, 0.68, 0.34), 85000.0, 900.0, 500.0)
    spawn_hero_rect("KIC_Hero_Soft_Key", unreal.Vector(-1400.0, -1800.0, 1200.0), (1.0, 0.89, 0.76), 28000.0, 1400.0, 1000.0)
    spawn_hero_rect("KIC_Hero_Stadium_Bounce", unreal.Vector(0.0, -250.0, -900.0), (1.0, 0.78, 0.48), 22000.0, 1800.0, 1400.0)
    unreal.log("[KIC] Blue Hour environment & Hero Garuda lights berhasil dibuat!")


def main():
    unreal.log("=== KIC 2026 UE5 SETUP MULAI ===")
    import_fbx("Tennis_Indoor_Senayan.fbx", "Landmarks")
    import_fbx("Monas_Landmark.fbx", "Landmarks")
    import_fbx("SCBD_Skyline.fbx", "Environment")
    import_usd_stage("Garuda_Hero_Anim.usd")
    spawn_blue_hour_environment()
    unreal.log("=== KIC 2026 UE5 SETUP SELESAI ===")
    unreal.log("Tips: Gunakan Movie Render Queue (MRQ) dengan ACEScg, Temporal AA & Motion Blur untuk render final.")


if __name__ == "__main__":
    main()
