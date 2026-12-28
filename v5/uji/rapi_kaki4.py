F = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/tangkap.py"
t = open(F, encoding="utf8").read()
L = [
('''    # berhenti tepat saat kedua kaki menapak, bukan di tengah ayunan
    pijak = np.zeros((2, total))
    HS = [sk.fk(p)[1] for p in src]
    for i, S in enumerate(("Left", "Right")):
        for a, b in kaki.tapakan(np.array([h[S + "ToeBase"][:] for h in HS])):
            pijak[i, a:b + 1] = 1
    mulai = CATCH - 30
    dua = [i for i in range(F0 + mulai + 12, total - 2) if pijak[:, i - 1].all()]
    henti = min(dua, key=lambda i: abs(i - (F0 + mulai + 19)))      # frame rekaman tempat ia berhenti
''', '''    # berhenti tepat saat kaki depan baru mendarat, bukan di tengah ayunan
    HS = [sk.fk(p)[1] for p in src]
    mulai = CATCH - 30
    darat = [a + 2 for S in ("Left", "Right") for a, _ in kaki.tapakan(np.array([h[S + "ToeBase"][:] for h in HS])) if a > F0 + mulai + 8]
    henti = min(darat, key=lambda i: abs(i - (F0 + mulai + 19)))      # frame rekaman tempat ia berhenti
'''),
]
for a, b in L:
    assert t.count(a) == 1, (t.count(a), a[:80])
    t = t.replace(a, b)
open(F, "w", encoding="utf8").write(t)
print("DIUBAH")
