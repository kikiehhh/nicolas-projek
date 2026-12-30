"""Owner-approved reblock: physical long morgue, door right, safe cartoon action."""
from PIL import Image,ImageDraw,ImageEnhance,ImageFilter
import math
from functools import lru_cache
import nicol8_opening_renderer as R
import nicol8_opening_timeline as TL
import drama_rig as Rig
W,H=R.W,R.HGT
def lerp(a,b,q):return a+(b-a)*q
def clamp(x):return max(0.,min(1.,x))
# Three continuous authored spans, no stretched bitmap. Same actual prior room colors.
def make_room():
 im=Image.new('RGB',(5760,H),'#606e76');d=ImageDraw.Draw(im)
 d.rectangle((0,0,5760,105),fill='#55616b')
 d.rectangle((0,105,5760,795),fill='#52616b')
 d.rectangle((0,795,5760,819),fill='#3c5060')
 for x in range(0,5761,160):d.line((x,820,x,H),fill='#52616a',width=2)
 for y in range(820,H,65):d.line((0,y,5760,y),fill='#52616a',width=2)
 # existing institutional morgue cabinets on west wall, separated banks.
 for base in (140,1950,3490):
  for r in range(3):
   for c in range(5):
    x=base+c*180;y=250+r*145
    d.rectangle((x,y,x+166,y+132),fill='#677986',outline='#334650',width=5)
    d.rounded_rectangle((x+55,y+55,x+111,y+66),3,fill='#b7c1c2',outline='#34424a',width=2)
    d.text((x+24,y+24),str((base//100+r*5+c)%30+1).zfill(2),font=R.SMALL,fill='#293a42')
 for x in (1710,3330,4830):
  d.rectangle((x,105,x+30,800),fill='#43545e')
 for x in (830,2630,4400):
  d.rounded_rectangle((x,112,x+290,136),7,fill='#8d9a9d',outline='#34444a',width=5)
 # physical wall on far left; bed/props only in far west.
 d.rectangle((0,100,120,800),fill='#3f4e58')
 for x in (160,720):
  d.rounded_rectangle((x,691,x+460,780),12,fill='#8c9ca0',outline='#34434d',width=6)
  d.rounded_rectangle((x+18,705,x+430,766),10,fill='#b5bac0',outline='#6f7e85',width=4)
  for xx in (x+35,x+420): d.line((xx,780,xx,890),fill='#4d626c',width=12)
 d.rectangle((505,820,775,970),fill='#56636c',outline='#2e373e',width=4)
 d.rectangle((490,799,790,836),fill='#8d9ca4',outline='#343d45',width=4)
 d.rectangle((4910,155,5590,242),fill='#707e82',outline='#29343a',width=5)
 d.text((5250,198),'RUANG JENAZAH LAMA',font=R.BOLD,anchor='mm',fill='#592629')
 return im
ROOM=make_room()
def door(im,x,op):
 d=ImageDraw.Draw(im);left=x-126;right=x+126;top=216;bot=818
 d.rectangle((left,top,right,bot),fill='#1e2e33',outline='#303d45',width=7)
 w=(right-left-15)*math.cos(clamp(op)*math.pi/2)
 d.polygon([(right-5,top+6),(right-5-w,top+6+35*op),(right-5-w,bot-6-28*op),(right-5,bot-6)],fill='#75828a',outline='#39434b',width=6)
 if w>55:d.rounded_rectangle((right-12-w,530,right+14-w,548),4,fill='#b7aa80',outline='#454136',width=2)
def nurse(im,x,t,direction,moving,expr,line,recoil=0.):
 # Static low silhouette and subtle alternating arm drag, not the high-frequency walk bob.
 q=(t*.72)%1;reach=.5-.5*math.cos(2*math.pi*q) if moving else .0
 hands=((direction*(17+7*reach),-25),(direction*(11+4*(1-reach)),-26))
 st=dict(pose='stand',dirn=direction,phase=0.,turn=.60*direction,look=.5*direction,
          expr=expr, hands=hands,hand_kind=('open','open'),mouth=R.mouth(line,t),blink=0,ara_without_doll=True,tilt=8.*recoil,head_dy=2.*recoil)
 # rig's special ngesot conversion preserves seated leg/cloth and anchors to floor.
 return Rig.draw_character(im,'suster_ngesot',5.35,x,934,st)
def throwing_hand(age,throws):
 idle=Rig.GESTURES['idle'][0]
 def between(a,b,u):return tuple(lerp(x,y,TL.smooth(u)) for x,y in zip(a,b))
 for st in throws:
  dt=age-st
  if -.75<=dt<-.40:return between(idle,(-16.,-29.),(dt+.75)/.35)
  if -.40<=dt<0:return between((-16.,-29.),(23.,-57.),(dt+.40)/.40)
  if 0<=dt<.25:return between((23.,-57.),(28.,-39.),dt/.25)
  if .25<=dt<.65:return between((28.,-39.),idle,(dt-.25)/.40)
 return idle
@lru_cache(maxsize=8)
def launch_anchor(x,off):
 im=Image.new('RGBA',(1,1))
 return R.draw_actor(im,'nicol',x-off,934,0.,False,1,'scared','idle',None,None,hand_target=(23.,-57.))['hand_r']
def room_frame(b,t,l):
 age=t-b['start'];dur=b['end']-b['start'];ident=b['id'];xs,moving=TL.progress(b,t)
 off=round(max(0,min(3840,sum(xs)/len(xs)-960)))
 if ident in ('locked','suster'):off=3840
 if ident=='morgue_chase':off=round(lerp(3840,off,clamp(age/3.0)))
 if ident in ('dead_end','soft_objects','pinset','nurse_leaves'):off=0
 im=ROOM.crop((off,0,off+W,H)).copy()
 openness=0.
 if ident=='locked':openness=1-clamp(age/.9)
 if ident=='door_attempt':openness=clamp((age-(dur-1.1))/.6)
 door(im,5500-off,openness)
 d=ImageDraw.Draw(im)
 # Five soft props only in the left-hand bed area. Remove each exactly when thrown.
 throws=b.get('throws',[]);count=sum(age>=x for x in throws) if ident=='soft_objects' else 5 if ident in ('pinset','nurse_leaves','return_door','door_attempt') else 0
 for n in range(count,5):
  R.pillow(d,535+(n%2)*137-off,790-(n//2)*44,['#a9b5be','#c9c2b3','#8fa9b5','#e0dbcf','#a9b5be'][n])
 # all heroes stand on same world floor; running uses exact previous Bayu source,
 # movement ~160px/s matches the short-stride stance so feet don't skate.
 direction=-1 if ident in ('locked','morgue_chase','dead_end') else 1
 if ident=='suster':direction=1
 run=ident=='morgue_chase' and moving
 hands={}
 for i,cid in enumerate(R.IDS):
  x=xs[i]-off;dist=abs(xs[i]-b['positions'][0][i]);gesture='idle'
  if ident=='soft_objects' and cid=='nicol':gesture='idle'
  if ident=='door_attempt' and cid=='nicol':gesture='point_r'
  target=throwing_hand(age,throws) if cid=='nicol' and ident=='soft_objects' else None
  if cid=='nicol' and ident=='door_attempt':
   k=5.35*Rig.CAST[cid]['height'];target=((5394-xs[i])/k,(540-934)/k)
  hands[cid]=R.draw_actor(im,cid,x,934,t,moving,direction,'scared' if ident not in ('pinset','return_door') else 'worried',
        gesture,'senter' if cid=='iqbal' else None,l if l and l['cid']==cid else None,
        crouch=.18 if cid=='nicol' and ident=='door_attempt' else 0.,run=run,hand_target=target,
        gait=dist/(40.*5.35*Rig.CAST[cid]['height']),run_elapsed=age if run else None,run_distance=dist if run else None,run_duration=b.get('move_window',[0,dur])[1] if run else None)
 gx=None;gd=-1;gm=False;expr='worried'
 if ident=='suster': gx=lerp(5700,b['ghost'],TL.smooth(age/2.0));gm=age<2.
 elif ident in ('morgue_chase','dead_end','nurse_leaves'):
  gx=lerp(b['ghost_from'],b['ghost_to'],clamp(age/dur));gm=True;gd=1 if ident=='nurse_leaves' else -1
 elif ident in ('soft_objects','pinset'):gx=b['ghost']
 if gx is not None and -250<gx-off<W+250:
  hits=sum(age>=x+.75 for i,x in enumerate(throws) if b['hit'][i]) if throws else 0
  expr='sad' if hits>0 or ident in ('pinset','nurse_leaves') else 'worried'
  recoil=max([math.sin(math.pi*clamp((age-st-.75)/.4)) for i,st in enumerate(throws) if b['hit'][i] and st+.75<=age<=st+1.15] or [0.])
  nurse_anchor=nurse(im,gx-off,t,gd,gm,expr,l if l and l['cid']=='suster_ngesot' else None,recoil)
 # Physical trajectories: first two overshoot/miss, next three reach real head.
 if ident=='soft_objects':
  d=ImageDraw.Draw(im)
  for i,st in enumerate(throws):
   if st<=age<st+.82:
    q=clamp((age-st)/.75);hx,hy=launch_anchor(xs[0],off);tx=(gx-off+240 if not b['hit'][i] else gx-off)
    head=nurse_anchor.get('head',(gx-off,690))
    tx=(gx-off+330 if not b['hit'][i] else head[0])
    ty=(1050 if i==0 else head[1]-190 if i==1 else head[1])
    R.pillow(d,lerp(hx,tx,q),lerp(hy,ty,q)-140*math.sin(math.pi*q))
 if ident=='pinset':
  d=ImageDraw.Draw(im)
  if age<3.5:d.rounded_rectangle((620-off,780,652-off,792),2,fill='#c6cfd1',outline='#596970',width=2)
  else:
   hx,hy=hands['nicol']['hand_r'];d.line((hx-10,hy+4,hx,hy-19,hx+10,hy+4),fill='#c6cfd1',width=5)
 if b.get('carry_pinset'):
  hx,hy=hands['nicol']['hand_l'];ImageDraw.Draw(im).line((hx-10,hy+4,hx,hy-19,hx+10,hy+4),fill='#c6cfd1',width=5)
 out=R.darken(im,hands['iqbal']['hand_r'],direction,ambient=.22)
 if ident=='door_attempt' and age>dur-.4:out=ImageEnhance.Brightness(out).enhance(1-clamp((age-(dur-.4))/.4))
 return out
def doctor_frame(b,t,l):
 age=t-b['start'];dur=b['end']-b['start'];x=TL.progress(b,t)[0][0]
 # Adjacent corridor only, visually distinct from occupied room.
 off=max(0,min(1920,int(x-900)));im=R.EAST.crop((R.PREFIX+off,0,R.PREFIX+off+W,H)).copy()
 st=R.BM.reference_pose('hantu_dokter',-1,min(age,dur-.04),2450-x,dur,25)
 st.update(hands=Rig.GESTURES['fist_up'],arm_free=(False,True),arm_front=(True,False),expr='angry',mouth=R.mouth(l,t))
 a=Rig.draw_character(im,'hantu_dokter',5.35,x-off,934,st)
 hx,hy=a['hand_r'];d=ImageDraw.Draw(im)
 d.rounded_rectangle((hx-9,hy-65,hx+10,hy-3),4,fill='#b9d8dc',outline='#303d45',width=3);d.line((hx,hy-65,hx,hy-79),fill='#e4e9eb',width=3)
 return ImageEnhance.Brightness(im).enhance(.40)
def reunion_frame(b,t,l):
 age=t-b['start'];xs,moving=TL.progress(b,t)
 # new location after actual blue door, use distinct canonical west corridor.
 im=R.M.hospital_strip('west').crop((0,0,W,H)).convert('RGB')
 hands={}
 for cid,x in zip(R.IDS,xs):
  hands[cid]=R.draw_actor(im,cid,x,934,t,moving,-1,'worried','idle','senter' if cid=='iqbal' else None,l if l and l['cid']==cid else None,gait=abs(x-b['positions'][0][R.IDS.index(cid)])/(40.*5.35*Rig.CAST[cid]['height']))
 return R.darken(im,hands['iqbal']['hand_r'],-1,ambient=.2)
def entry_corridor(b,t,l):
 age=t-b['start'];dur=b['end']-b['start'];ident=b['id'];xs,moving=TL.progress(b,t)
 off=TL.camera(xs);im=R.EAST.crop((off+R.PREFIX,0,off+R.PREFIX+W,H)).copy()
 # Door is in world space, its visual panel behind the moving actors.
 dx=(2660 if ident=='wrong_door' else 5260)-off
 op=clamp((age-(dur-3.1))/.65)
 door(im,dx,op)
 d=ImageDraw.Draw(im)
 if ident=='real_door':
  px=dx;py=200;pts=[]
  for n in range(10):
   r=28 if n%2==0 else 12;ang=-math.pi/2+n*math.pi/5
   pts.append((px+r*math.cos(ang),py+r*math.sin(ang)))
  d.polygon(pts,fill='#76acf7',outline='#3765ac')
 hands={}
 for i,cid in enumerate(R.IDS):
  x=xs[i]-off;dist=abs(xs[i]-b['positions'][0][i]);u=clamp((age-(dur-2.3)-.30*(2-i))/.95)
  # Travel toward the open threshold in depth, distinct from the long chase.
  if u>=.999:continue
  if u>0:x=lerp(x,dx,TL.smooth(u))
  layer=Image.new('RGBA',im.size)
  hand=R.draw_actor(layer,cid,x,934-45*u,t,moving or 0<u<1,1,'worried','idle',
    'senter' if cid=='iqbal' else None,l if l and l['cid']==cid else None,run=moving and u<=0,
    gait=dist/(40.*5.35*Rig.CAST[cid]['height']),run_elapsed=age if moving and u<=0 else None,run_distance=dist,
    run_duration=b.get('move_window',[0.,dur])[1],depth_walk=u)
  if u>.35:layer.putalpha(layer.getchannel('A').point(lambda a:round(a*(1-clamp((u-.35)/.65)))))
  im.paste(layer,(0,0),layer);hands[cid]=hand
 torch=hands.get('iqbal',{}).get('hand_r')
 out=R.darken(im,torch,1,ambient=.2)
 if age>dur-.5:out=ImageEnhance.Brightness(out).enhance(1-clamp((age-(dur-.5))/.5))
 return out
def frame(beats,t):
 b=next((b for b in beats if b['start']<=t<b['end']),beats[-1]);l=R.speaker(b,t)
 if b['location']=='annex':im=room_frame(b,t,l)
 elif b['location']=='doctor_hall':im=doctor_frame(b,t,l)
 elif b['location']=='reunion':im=reunion_frame(b,t,l)
 elif b['id'] in ('wrong_door','real_door'):im=entry_corridor(b,t,l)
 else:return R.frame(beats,t)
 return R.overlays(im,b,t,l)
