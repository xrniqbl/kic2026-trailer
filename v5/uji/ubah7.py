p = "v5/scripts/orang.py"; s = open(p, encoding="utf8").read()
def r(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:90]); s = s.replace(a, b)
r("import hero_base as HB\n", "import hands as HANDS\nimport hero_base as HB\n")
i = s.index("    if tint:                  # warna baju"); j = s.index("    for o in parts:           # bekukan")
s = s[:i] + '''    dye = f"{ROOT}/v5/aset/baju/{i}.png"
    if os.path.exists(dye):       # tekstur baju yang sudah diwarnai ulang oleh baju.py
        for m in parts[1].data.materials:
            for k in m.node_tree.nodes:
                if k.type == "TEX_IMAGE" and k.image and "diffuse" in k.image.filepath.lower():
                    k.image = bpy.data.images.load(dye, check_existing=True)
''' + s[j:]
r("    TargetService.bake_targets(body)\n", '    TargetService.bake_targets(body)\n    HANDS.curl(body, f"{ROOT}/v3/blender_user/extensions/user_default/mpfb/data")\n    axes = {k: (v[0].copy(), v[1].copy()) for k, v in HANDS.AXES.items()}\n')
r("    return rig, parts\n", "    return rig, parts, axes\n")
r("def pose_clip(rig, move, seed):", "def pose_clip(rig, move, seed, axes):")
i = s.index("    b = rig.data.bones\n    AX = {}"); j = s.index("    P = []\n    for f in range(LONG):")
s = s[:i] + '''
    def hand(s, tip, face):
        """tip = arah jari, face = arah telapak."""
        HANDS.AXES.update(axes)
        return HANDS.orient(s, sk.rest[s + "Hand"], V(tip), V(face))
''' + s[j:]
r('"tinju":\n            T["Right"] = (V((-.24, -.20, .30 + .20 * beat * power)), (0, -.15, 1), (.6, -.6, 0), (-.8, .2, -.4))',
  '"tinju":\n            T["Right"] = (V((-.22, -.16, .26 + .20 * beat * power)), (.05, -.10, 1), (.3, -1, 0), (-.8, .1, -.5))')
r("(.45 * wave, -.15, 1), (-sx * .5, -.8, 0), (sx * .8, .2, -.4))", "(.40 * wave + sx * .10, -.05, 1), (-sx * .25, -1, 0), (sx * .8, .1, -.5))")
r("(-sx * .15, -.55, .8), (0, -.25, 1), (sx * .8, .3, -.9))", "(-sx * .05, -.45, .9), (-sx, 0, 0), (sx * .7, .25, -1))")
r("(-sx * .45, -.30, .85), (-sx * .2, .75, .6), (sx * .7, .3, -.9))", "(-sx * .55, -.25, .80), (-sx * .6, .8, 0), (sx * .6, .2, -1))")
r("        rig, parts = person(i)\n", "        rig, parts, axes = person(i)\n")
r("off = pose_clip(r2, move, i * 10 + j)", "off = pose_clip(r2, move, i * 10 + j, axes)")
r('"female_sportsuit01", "shoes06", "bob01"', '"female_casualsuit01", "shoes06", "bob01"')
open(p, "w", encoding="utf8").write(s)
