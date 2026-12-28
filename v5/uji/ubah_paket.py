def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline=chr(10)).write(s)
edit("v5/colab/kemas_hero.py", [
    ('("kotak", "kenangan", "tangkap", "kertas", "reruntuhan")', '("kotak", "kenangan", "tangkap", "kertas", "reruntuhan", "panggung")'),
    ('"v5/altar.blend"]', '"v5/altar.blend", "v5/orang.blend"]'),
])
edit("v5/colab/pratinjau_mesin.py", [('{"kotak": 367, "tangkap": 168}', '{"kotak": 367, "tangkap": 186, "panggung": 180}')])
edit("v5/colab/pratinjau.sh", [
    ("render lima adegan hero", "render lima adegan hero dan stage"),
    ("for a in kotak kenangan0 kenangan1 kenangan2 tangkap; do", "for a in tangkap kotak panggung kenangan0 kenangan1 kenangan2; do"),
    ("[ $a = tangkap ] || ambil", "[ $a = tangkap ] || [ $a = panggung ] || ambil"),
])
s = open("v5/pratinjau.sh", encoding="utf8").read()
s = s.replace("for a in kotak kenangan0 kenangan1 kenangan2 tangkap; do", "for a in kotak kenangan0 kenangan1 kenangan2 tangkap panggung; do")
s = s.replace("tangkap:168; do", "tangkap:186 panggung:180; do")
assert "panggung:180" in s and "tangkap panggung; do" in s
open("v5/pratinjau.sh", "w", encoding="utf8", newline=chr(10)).write(s)
print("paket ok")
