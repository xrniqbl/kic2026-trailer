f = "v5/uji/kemas_uji_film.py"
L = open(f, encoding="utf8").read().split("\n")
i = next(i for i, x in enumerate(L) if "sleep 6" in x)
L[i:i + 1] = ['for i, x in enumerate(B):                                    # paling banyak empat proses Blender sekaligus',
              '    S.append(f"cat > kerja{i:02d}.sh <<\'AKHIR\'\nB=/content/blender/blender\n" + x.replace("; ", "\n") + "\nAKHIR")',
              'S.append("ls kerja*.sh | xargs -P 4 -I{} bash {}")']
t = "\n".join(L)
compile(t, f, "exec")
open(f, "w", encoding="utf8", newline="\n").write(t)
