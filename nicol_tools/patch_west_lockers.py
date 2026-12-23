"""Mirror exact approved V9 west plate in the canonical master; preserve actual exits."""
from pathlib import Path
import json,sys
base=Path(sys.argv[1]) if len(sys.argv)>1 else Path(".")
p=base/"drama_master_locations.json";d=json.loads(p.read_text(encoding="utf8"));h=d["maps"]["hospital"];w=h["locations"]["west"]
if d.get("version",0)<4:
    w["doors"]=[{"x":90,"label":"GUDANG","to":"morgue_store"},{"x":730,"label":"BANGSAL ANAK","to":"ward"},{"x":4350,"label":"TANGGA DARURAT","to":"lobby"}]
    w["lockers"]=[{"x":2660,"label":"LOKER 1","id":"ordinary_1"},{"x":1950,"label":"LOKER 2","id":"ordinary_2"},{"x":4130,"label":"LOKER 3","id":"ordinary_3"}]
    w["windows"]=[{"x":4580,"right":5030,"top":330,"bottom":574,"id":"honde_window"}]
    w["key_tray"]={"x":5185,"y":710};w["wall_corner"]=5500
    w["note"]="V9: three ordinary lockers are not room doors. Warehouse/bangsal/lobby exits remain fixed; Honde passes outside the window only. Same exact west artwork as Bayu22."
    h["links"]=[edge for edge in h["links"] if set(edge) not in ({"west","service"},{"west","laundry"})]
    h["locations"]["laundry"]["note"]="Stored room asset; not an active entry in west V9. Register a new real connection before using."
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
p=base/"drama_master_world.py";s=p.read_text(encoding="utf8")
def edit(a,b):
 global s
 if b in s:return
 if s.count(a)!=1:raise RuntimeError("West master anchor mismatch: "+a)
 s=s.replace(a,b,1)
a='    loc=location("hospital",wing)\n    im=Image.new("RGB",(loc["width"],1080),"#63786f")'
edit(a,'''    loc=location("hospital",wing)
    if wing=="west":
        from drama_side_hall import plate,tray,TRAY_WORLD_X
        im=plate().copy()
        if im.size!=(loc["width"],1080):raise ValueError("West master size mismatch")
        tray(im,TRAY_WORLD_X)
        return im
    im=Image.new("RGB",(loc["width"],1080),"#63786f")''')
a='    if loc["strip"]=="stock":'
edit(a,'''    if loc["strip"]=="west":
        from drama_side_hall import view as west_view,tray,TRAY_WORLD_X
        crop=west_view(x,1920,1080,time=time)
        tx=TRAY_WORLD_X-x
        if -125<tx<VIEW+125:tray(crop,tx)
        return crop.resize(size,Image.Resampling.BILINEAR)
    if loc["strip"]=="stock":''')
compile(s,str(p),"exec");p.write_text(s,encoding="utf8")
print("Canonical west mirrors V9 lockers/window/props, keeps all three actual exits; east/stock/Kenari unchanged")
