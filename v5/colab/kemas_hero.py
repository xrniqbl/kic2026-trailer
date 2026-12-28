"""Kemas adegan hero Musashi menjadi potongan 4 MB. Pakai dari folder proyek."""
import glob, hashlib, json, os, shutil, zipfile
P = "v5/colab/hero"
F = [f"v5/scripts/{n}.py" for n in ("kotak", "kenangan", "tangkap", "kertas", "reruntuhan", "panggung")] + ["v3/scripts/intro3d.py", "v5/altar.blend", "v5/orang.blend"]
F += [f"v5/hero_{n}.blend" for n in ("kotak", "tangkap", "kenangan0", "kenangan1", "kenangan2")]
F += ["v5/scripts/arena.py", "v5/scripts/akhir.py", "v5/jalan.blend", "v5/aset/aula.jpg", "v5/aset/kartu.jpg", "v5/aset/poster_bus_biru_kic2026.png", "v5/scripts/garuda_film.py"]      # arena dan ending tanpa kertas melayang
F += [f.replace("\\", "/") for f in glob.glob("v3/dl/polyhaven/island_tree_02/**/*", recursive=True) if os.path.isfile(f)]
F += ["v5/scripts/lorong.py"] + [f.replace("\\", "/") for f in sorted(glob.glob("v5/aset/panji/*.png"))]      # panji arena dan 16 panji tim
F += ["v5/scripts/dinding.py", "v5/scripts/penonton.py", "v3/scripts/venue3d.py", "v5/aset/baju/4b.png"] + [f.replace("\\", "/") for f in sorted(glob.glob("assets/stage/*.png") + glob.glob("assets/photos/*.jpg"))]
F += ["v5/scripts/garuda.py", "v5/scripts/jakarta.py", "v5/uji/uji_garuda.py"] + [f"v5/dl/jakarta/{n}" for n in ("denah.npz", "tinggi.json", "senayan.json", "jalan.json", "alam.json", "nama.json")]
F += ["v5/scripts/intro.py", "v5/scripts/nyata.py", "v5/aset/layar_ponsel.jpg"]
A = [f"v5/dl/nyata/{n}" for n in ("kloppenheim_07_puresky", "bulan", "gunung", "mountainside", "namaqualand_cliff_02", "rock_face_01", "rock_face_02", "namaqualand_boulders_01",
                                   "rock_moss_set_02", "shrub_04", "weed_plant_02", "dry_branches_medium_01", "namaqualand_stones_01", "asphalt_02")] + ["v3/dl/polyhaven/grass_medium_01"]
for d in A:                                                  # langit, bulan, gunung, batu, dan tanaman nyata
    q = [f.replace("\\", "/") for f in glob.glob(d + "/**/*", recursive=True) if os.path.isfile(f)]
    assert q, "ASET KOSONG " + d
    F += q
F += ["v5/scripts/film5.py", "v5/scripts/piala.py", "v5/hasil/lacak_kotak.json", "v5/hasil/lacak_tangkap.json", "audio/film_final.wav", "assets/bg/smoke.png", "assets/bg/gold.png"]
shutil.rmtree(P, ignore_errors=True); os.makedirs(P)
with zipfile.ZipFile("v5/colab/hero.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in F: z.write(f, f)
d = open("v5/colab/hero.zip", "rb").read()
n, names = 4 * 1024 * 1024, []
for i in range(0, len(d), n):
    names.append(f"h{i // n:03d}"); open(f"{P}/{names[-1]}", "wb").write(d[i:i + n])
json.dump(dict(sha256=hashlib.sha256(d).hexdigest(), potongan=names), open(P + "/hero.json", "w"))
print(round(len(d) / 1e6), "MB", len(names), "potongan")
