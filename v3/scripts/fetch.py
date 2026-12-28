"""Unduh bahan bebas lisensi: MPFB (hash diperiksa), gerak CMU, dan aset CC0 Poly Haven."""
import urllib.request,json,os,sys,hashlib,time,concurrent.futures as cf
R=sys.argv[1]
def g(u):
    for n in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0 kic-trailer"}),timeout=120).read()
        except Exception as e: err=e; time.sleep(2)
    raise err
h="c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad"
b=g(f"https://extensions.blender.org/download/sha256:{h}/add-on-mpfb-v2.0.18.zip"); assert hashlib.sha256(b).hexdigest()==h; open(R+"/mpfb/mpfb.zip","wb").write(b); print("mpfb",len(b),"hash cocok")
for s,c in (("007","07_01"),("007","07_02"),("008","08_01"),("035","35_01"),("115","115_01"),("115","115_02")):
    try: d=g(f"https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/master/data/{s}/{c}.bvh"); open(f"{R}/mocap/{c}.bvh","wb").write(d); print("gerak",c,len(d),d[:9])
    except Exception as e: print("gerak",c,"GAGAL",e)
try: print(g("https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/master/README.md").decode()[:1800])
except Exception as e: print("readme",e)
def asset(a,kind,res):
    f=json.loads(g("https://api.polyhaven.com/files/"+a)); o=f"{R}/polyhaven/{a}"; os.makedirs(o,exist_ok=True)
    if kind=="hdri": x=f["hdri"][res]["hdr"]; J=[(x["url"],f"{o}/{a}.hdr",x["md5"])]
    else:
        x=f["blend"][res]["blend"]; J=[(x["url"],f"{o}/{a}.blend",x["md5"])]+[(v["url"],os.path.normpath(f"{o}/{k}"),v["md5"]) for k,v in x.get("include",{}).items()]
    t=0
    for u,p,m in J:
        assert os.path.abspath(p).startswith(os.path.abspath(o)); os.makedirs(os.path.dirname(p),exist_ok=True); d=g(u); assert hashlib.md5(d).hexdigest()==m,p; open(p,"wb").write(d); t+=len(d)
    return f"{a} {len(J)} file {t//1024} KB"
L=[(a,"model","1k") for a in ("fir_tree_01","pine_tree_01","island_tree_02","jacaranda_tree","fern_02","grass_medium_01","grass_medium_02","moss_01","boulder_01","dead_tree_trunk_02","pine_roots","nettle_plant")]
L+=[(a,"tex","2k") for a in ("forrest_ground_01","castle_wall_slates","concrete_moss")]+[(a,"hdri","2k") for a in ("autumn_forest_04","ahornsteig")]
with cf.ThreadPoolExecutor(5) as ex:
    J={ex.submit(asset,*l):l[0] for l in L}
    for k in cf.as_completed(J):
        try: print(k.result())
        except Exception as e: print(J[k],"GAGAL",repr(e)[:150])
