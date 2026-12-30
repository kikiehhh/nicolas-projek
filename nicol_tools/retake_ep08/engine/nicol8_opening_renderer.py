"""Render only the Nicol-exclusive opening using the actual drama assets and locked dialogue.
Visual preflight uses provisional timings and never makes a final video.
"""
from PIL import Image,ImageDraw,ImageFilter,ImageEnhance,ImageFont
import numpy as np
import math, bisect, subprocess, pathlib, argparse
from functools import lru_cache
import drama_rig as R
import drama_master_world as M
import drama_rescue_art as H
import nicol8_opening_timeline as TL
import nicol_bayu_motion_contract as BM
from nicol8_wrong_room_preview import pillow,rect
import drama_sets
W,HGT=1920,1080;FPS=24
FONTS=pathlib.Path(__file__).parent/'drama_assets/fonts'
BOLD=ImageFont.truetype(str(FONTS/'Poppins-Bold.ttf'),36)
SMALL=ImageFont.truetype(str(FONTS/'Poppins-Bold.ttf'),24)
# Extend only the western approach of the canonical east corridor. Every existing
# door keeps its original world coordinate; no relabeling or teleport.
PREFIX=3840
original=M.hospital_strip('east').copy()
EAST=Image.new('RGB',(PREFIX+original.width,HGT),'#63786f')
d=ImageDraw.Draw(EAST)
d.rectangle((0,0,PREFIX,126),fill='#777b79')
d.rectangle((0,126,PREFIX,594),fill='#687d73')
d.rectangle((0,594,PREFIX,760),fill='#52645c')
d.line((0,594,PREFIX,594),fill='#7b8a81',width=3)
d.rectangle((0,762,PREFIX,HGT),fill='#858f8b')
for x in range(0,PREFIX,118):d.line((x,762,x,HGT),fill='#66726c',width=3)
for y in range(762,HGT,60):d.line((0,y,PREFIX,y),fill='#68736e',width=3)
for x in range(80,PREFIX,520):d.rounded_rectangle((x,94,x+176,116),3,fill='#707570',outline='#252928',width=3)
for x,name in ((330,'LORONG TIMUR / A'),(1440,'LORONG TIMUR / B'),(2910,'LORONG TIMUR / C')):
    d.rectangle((x,250,x+330,291),fill='#b1b4ac',outline='#292d2b',width=4)
    d.text((x+165,270),name,font=SMALL,anchor='mm',fill='#263731')
for x in (980,2460,3400):
    d.rectangle((x,285,x+34,751),fill='#61746b',outline='#45554c',width=4)
for x in (430,1920,3180):
    d.rounded_rectangle((x,750,x+210,782),6,fill='#89948b',outline='#303e38',width=4)
    for xx in (x+24,x+185):d.line((xx,782,xx,852),fill='#586c61',width=7)
EAST.paste(original,(PREFIX,0))
ANNEX=drama_sets.plate('rs_kamar_mayat',1.,True).convert('RGB')
IDS=TL.IDS
def clamp(v):return max(0,min(1,v))
def local(b,t):return t-b['start']
def phase(b,t):return clamp(local(b,t)/(b['end']-b['start']))
def speaker(b,t):
    return next((l for l in b['lines'] if l['start']<=t<l['end']),None)
@lru_cache(maxsize=80)
def envelope(path):
    import wave
    with wave.open(path) as f:
        arr=np.frombuffer(f.readframes(f.getnframes()),np.int16).astype(np.float32)/32768
    return [float(np.sqrt(np.mean(arr[n:n+960]**2)+1e-10)) for n in range(0,len(arr),960)]
def mouth(l,t):
    if not l or l.get('internal'):return 0
    p=l.get('file')
    if not p:return 1 if int(t*5)%2 else 0
    env=envelope(p);idx=min(len(env)-1,max(0,int((t-l['start'])/.04)))
    return min(5,int(env[idx]*34))
def draw_actor(im,cid,x,y,t,walk=False,direction=1,expr='worried',gest='idle',prop=None,line=None,crouch=0,run=False,gait=None,back=False,depth_walk=0.,run_elapsed=None,run_distance=None,short_access=False,hand_target=None,run_duration=None):
    ppu=5.35 if cid!='ara_hantu' else 3.65
    if walk and run and run_elapsed is not None:
        # Direct unchanged original actor_state, source scene 25 (the approved
        # Bayu/Suzuki access sprint). Never approximate with a new gait timer.
        st=BM.reference_pose(cid,direction,run_elapsed,run_distance or 0.,run_duration or 5.,25)
        st.update(ara_without_doll=True,prop=prop,mouth=mouth(line,t),expr=expr)
        if prop in ('senter','senter_left'):
            st["prop"]="senter_left" if direction<0 else "senter"
            st["hands"]=((-15.,-52.) if direction<0 else R.GESTURES["point_r"][0],st["hands"][1])
            st["arm_free"]=(False,True);st["arm_front"]=(direction<0,False)
        return R.draw_character(im,cid,ppu,x,y,st)
    # Exact accepted Bayu23 drama_yt actor_state movement contract:
    # STRIDE=40, PPU=6.4, run scale=1.35; V9/V10 articulated gate
    # uses max(world travel phase, elapsed*1.55); access sprint is 1.35 Hz.
    h=R.CAST[cid]['height'];pants=R.CAST[cid].get('lower')=='pants'
    if walk and run and run_elapsed is not None:
        gait=max((run_distance or 0.)/(40.*6.4*h*1.35),run_elapsed*1.55)
        if short_access:gait=run_elapsed*1.35+(.24 if cid=='iqbal' else 0.)
    # Matching original hand targets, free arm state and grip. A torch hand
    # remains fixed to the physical actor; the other arm swings with the gait.
    if walk:gest='idle' if not prop else 'point_r'
    hands=R.GESTURES[gest]
    arm_free={'idle':(True,True),'talk_r':(False,True),'talk_l':(True,False),'phone_low':(False,True)}.get(gest,(False,True))
    arm_front=(False,False)
    if hand_target is not None:
        hands=(hand_target,hands[1]);arm_free=(False,True);arm_front=(True,False)
    if prop in ('senter','senter_left'):
        if direction<0:
            prop='senter_left';hands=((-15.,-52.),hands[1]);arm_front=(True,False)
        else:hands=(R.GESTURES['point_r'][0],hands[1])
        arm_free=(False,arm_free[1])
    st=dict(pose='walk' if walk else 'stand',running=bool(walk and run),articulated_run=bool(walk and run and pants),access_sprint=bool(short_access and pants),
        phase=(gait if gait is not None else t*(1.05 if walk else 1.0))%1,dirn=direction,expr=expr,turn=.60*direction,
        look=.55*direction,hands=hands,arm_free=arm_free,arm_front=arm_front,hand_kind=R.HAND_KIND.get(gest,('fist','fist')),
        ara_without_doll=True,prop=prop,mouth=mouth(line,t),blink=1 if int(t*19)%89 in (0,1) else 0,crouch_strength=crouch,depth_walk_strength=depth_walk)
    if back:st['view']='back'
    return R.draw_character(im,cid,ppu,x,y,st)
# The lockers are wall-mounted at the exact chase destination; each has
# a real interior, door hinge and fixed threshold. No foreground teleport.
LOCKERS=TL.LOCKERS
LOCKER_OFF=-2010
LW=296
TOP=295
BOTTOM=950
def locker_open(ident,age,index):
    if ident=='cover':
        if index==2:
            u=age-.35;return clamp(u/.55) if u<.55 else 1. if u<2.55 else 1-clamp((u-2.55)/.55)
        if index==4:
            u=age-21.0;return clamp(u/.85) if u<.85 else 1. if u<2.5 else 1-clamp((u-2.5)/.7)
        # Locked doors never open. A slight handle jiggle is drawn separately.
        return 0.
    if ident=='clear' and index in (2,4):
        u=age-(.16 if index==4 else 0.)
        return clamp(u/.45) if u<.45 else 1. if u<1.65 else 1-clamp((u-1.65)/.55)
    return 0.
def locker_depth(ident,age,index):
    # actor indices [Nicol,Iqbal,Ara], not locker indices
    if ident=='cover':
        return clamp((age-22.5)/.85) if index==0 else clamp((age-1.15-index*.38)/1.15)
    if ident=='clear':
        return 1-clamp((age-.45-(.16 if index==0 else .1*index))/.96)
    return 0.
def locker_base(im,x):
    d=ImageDraw.Draw(im); left=x-LW/2;right=x+LW/2
    for base_x in (left+16,right-34):d.rectangle((base_x,BOTTOM-2,base_x+18,BOTTOM+13),fill='#343f3a',outline='#25312c',width=2)
    d.rounded_rectangle((left,TOP,right,BOTTOM),9,fill='#687e81',outline='#191f27',width=7)
    d.rectangle((left+13,TOP+15,right-13,BOTTOM-13),fill='#18222a',outline='#86948a',width=4)
    d.rectangle((left+17,BOTTOM-34,right-17,BOTTOM-13),fill='#54655e')
    d.line((left+15,TOP+125,right-15,TOP+125),fill='#34463e',width=3)
def locker_leaf(im,x,openness,index=None):
    d=ImageDraw.Draw(im);left=x-LW/2;right=x+LW/2
    # The hinge stays at the left edge in world space; the panel rotates around it.
    # A narrow projecting edge at fully open conveys depth without crossing the walkway.
    width=(LW-12)*math.cos(openness*math.pi/2)+9
    end=left+6+width
    d.polygon([(left+6,TOP+8),(end,TOP+8+25*openness),(end,BOTTOM-8-16*openness),(left+6,BOTTOM-8)],fill='#5c717a',outline='#191f27',width=5)
    if width>65:
        if index is not None and width>130:d.text((left+width/2,TOP+35),str(index+1),font=SMALL,anchor='mm',fill='#c3c8b9')
        for yy in (TOP+45,TOP+61,TOP+77):d.line((left+22,yy,end-19,yy),fill='#45574c',width=3)
        d.rounded_rectangle((end-27,TOP+310,end-12,TOP+341),3,fill='#b4ad91',outline='#44483c',width=2)
        if openness<.005:
            d.rounded_rectangle((x-46,TOP+172,x+46,TOP+202),4,fill='#18222a',outline='#263239',width=3)
def draw_locker_frames(im,off,ident,age,draw_doors=True):
    for i,cx in enumerate(LOCKERS):
        x=cx-off
        if -LW<x<W+LW:
            if draw_doors:locker_leaf(im,x,locker_open(ident,age,i),i)
            else:locker_base(im,x)
def chase_ghost_x(xs):
    # Ghost starts physically behind the trio after the turn. Its world
    # progress is slower than the fleeing group; position is continuous.
    return 5480-.30*(TL.APPROACH[0]-xs[0])
def beam_power(age):
    u=age/2.4
    return 0. if (.11<=u<.20 or .29<=u<.38 or .53<=u<.91) else 1.
def darken(im,origin=None,dirn=1,reveal=0,power=1.,ambient=.12):
    dark=ImageEnhance.Brightness(im).enhance(ambient if origin is None else .21)
    if origin is None:return dark
    x,y=origin;mask=Image.new('L',im.size,0);d=ImageDraw.Draw(mask)
    edge=W-1 if dirn>0 else 0
    d.polygon([(x,y),(edge,160),(edge,1040)],fill=220)
    d.ellipse((x-190,y-230,x+190,y+290),fill=125)
    mask=mask.filter(ImageFilter.GaussianBlur(28)).point(lambda v:round(v*power))
    return Image.composite(im,dark,mask)
def overlays(im,b,t,l):
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((25,24,244,66),14,fill='#ffcd5d',outline='#473426',width=3)
    d.text((135,45),'KISAH NICOL',font=SMALL,anchor='mm',fill='#33201c',stroke_width=1,stroke_fill='#ffd27e')
    if l:
        # keep captions below actor feet and wrap to the same generous width
        words=l['text'].split(); lines=[]; row=''
        for word in words:
            test=(row+' '+word).strip()
            if d.textlength(test,font=BOLD)>1500 and row:lines.append(row);row=word
            else:row=test
        if row:lines.append(row)
        py=HGT-38-(len(lines)-1)*41
        for row in lines:
            d.text((W//2,py),row,font=BOLD,anchor='mm',fill='#f7f4ea',stroke_width=3,stroke_fill='#151719')
            py+=41
    return im
def locker_wide(b,t,l):
    ident=b['id'];age=local(b,t);xs,moving=TL.progress(b,t)
    off=LOCKER_OFF if ident=='cover' or age<2.5 else TL.camera(xs)
    im=EAST.crop((off+PREFIX,0,off+PREFIX+W,HGT)).convert('RGB')
    # Fixed, numbered lockers. Draw unused/closed doors behind actors.
    memberships=(4,2,2)
    depths=[locker_depth(ident,age,i) for i in range(3)]
    for index,cx in enumerate(LOCKERS):
        locker_base(im,cx-off)
        if not any(m==index and depths[i]>0 for i,m in enumerate(memberships)):
            locker_leaf(im,cx-off,locker_open(ident,age,index),index)
    # Ara goes into 3 behind Iqbal; Nicol attempts 2 then 1 then crosses to 5.
    anchors={};foreground=[]
    for i in (2,1,0):
        cid=IDS[i];x=xs[i];depth=depths[i];index=memberships[i]
        if depth>=.999 and locker_open(ident,age,index)<=.005:continue
        inside=depth>0
        run_segment=None
        if ident=='cover':
            if i==0:
                for aa,zz,x0,x1 in ((3.5,6.5,TL.COVER[0],LOCKERS[1]),(10.,11.8,LOCKERS[1],LOCKERS[0]),(15.2,21.,LOCKERS[0],LOCKERS[4])):
                    if aa<=age<zz:run_segment=(aa,zz,x0,x1);break
            walking=bool(run_segment) or (i==0 and 22.5<age<23.35) or (i!=0 and .5<age<3.1)
            running=False
            if run_segment:direction=1 if run_segment[3]>run_segment[2] else -1
            elif i!=0:direction=1
            else:direction=1 if age>=15.2 or 6.5<=age<10. or 11.8<=age<15.2 else -1
            attempt=i==0 and (6.5<=age<9.7 or 11.8<=age<14.9 or 21.<=age<22.5)
        else:
            walking=age<1.8 or moving;running=False;direction=1;attempt=False
        floor=934-18*depth
        if i==2 and inside:floor-=10*depth
        # The same physical threshold and aperture govern entering and exiting.
        # Foreground actors must ALWAYS composite after all background locker
        # doors, even when another person is hidden in a different locker.
        layer=Image.new('RGBA',im.size)
        gest='idle'
        target=None
        if attempt:
            start,index_try=(6.5,1) if age<10. else (11.8,0) if age<15.2 else (21.,4)
            cx=LOCKERS[index_try]
            op=locker_open(ident,age,index_try)
            panel=(LW-12)*math.cos(op*math.pi/2)+9
            hx=cx-LW/2+6+panel-20;hy=TOP+325
            k=5.35*R.CAST[cid]['height']
            idle=R.GESTURES['idle'][0]
            weight=TL.smooth((age-start)/.35)
            if index_try!=4:weight*=1-TL.smooth((age-(start+1.35))/.45)
            else:weight*=1-TL.smooth((age-21.6)/.25)
            tug=2.5*math.sin((age-start)*math.tau*2.) if index_try!=4 and weight>.85 else 0.
            want=((hx-x+tug)/k,(hy-floor)/k)
            target=tuple(idle[i]+(want[i]-idle[i])*weight for i in (0,1))
        anchor=draw_actor(layer,cid,x-off,floor,t,walking,direction,'scared' if ident=='cover' else 'worried',
                          gest,'senter' if cid=='iqbal' else None,l if l and l['cid']==cid else None,run=running,
                          gait=(abs(x-run_segment[2])/(40.*5.35*R.CAST[cid]['height']) if run_segment else t*1.05),depth_walk=1. if inside else 0.,run_elapsed=age-run_segment[0] if running else None,
                          run_distance=abs(x-run_segment[2]) if running else None,run_duration=run_segment[1]-run_segment[0] if running else None,hand_target=target)
        anchors[cid]=anchor
        if inside:
            from PIL import ImageChops
            if depth>.72:
                mask=Image.new('L',im.size);d=ImageDraw.Draw(mask);cx=LOCKERS[index]-off
                d.rectangle((cx-LW/2+13,TOP+15,cx+LW/2-13,BOTTOM-8),fill=255)
                layer.putalpha(ImageChops.multiply(layer.getchannel('A'),mask))
            im.paste(layer,(0,0),layer)
        else:foreground.append(layer)
        if attempt and age<15.2:
            # A tiny handle tremor does not open either locked door.
            cx=(LOCKERS[1] if age<10 else LOCKERS[0])-off
            d=ImageDraw.Draw(im);hx=cx+LW/2-38;hy=TOP+325
            d.line((hx-10,hy-9,hx-15,hy-14),fill='#c4c2b4',width=3)
            d.line((hx+13,hy+7,hx+19,hy+13),fill='#c4c2b4',width=3)
    for index,cx in enumerate(LOCKERS):
        if any(m==index and depths[i]>0 for i,m in enumerate(memberships)):
            locker_leaf(im,cx-off,locker_open(ident,age,index),index)
    # Show only actual eyes of the hidden adult behind the closed panel.
    # No body or feet are visible. The same aperture is fixed on every door.
    for index,cid in ((2,'iqbal'),(4,'nicol')):
        i=IDS.index(cid);cx=LOCKERS[index]-off
        if depths[i]>=.999 and locker_open(ident,age,index)<=.005:
            eyes=Image.new('RGBA',im.size)
            draw_actor(eyes,cid,cx,934-18,t,False,1,'worried','idle')
            from PIL import ImageChops
            mask=Image.new('L',im.size);md=ImageDraw.Draw(mask)
            md.rectangle((cx-43,TOP+175,cx+43,TOP+199),fill=255)
            eyes.putalpha(ImageChops.multiply(eyes.getchannel('A'),mask))
            im.paste(eyes,(0,0),eyes)
    for layer in foreground:im.paste(layer,(0,0),layer)
    if ident=='cover':
        gx=chase_ghost_x(TL.COVER)-150*age
        if -280<gx-off<W+280:
            ghost=Image.new('RGBA',im.size)
            H.costumed_spirit(ghost,'sundel_bolong_merah',gx-off,934,5.35,age,.91,direction=-1,walking=True)
        else:ghost=None
        beam=anchors.get('iqbal',{}).get('hand_r') if age<1.5 else None
        out=darken(im,beam,1,power=1-clamp((age-1.10)/.40),ambient=.21)
        if ghost is not None:
            g=np.asarray(ghost,dtype=np.float32);a=g[:,:,3:]/255.;v=np.asarray(out,dtype=np.float32)
            out=Image.fromarray(np.clip(v*(1.-a)+g[:,:,:3]*.35*a,0,255).astype(np.uint8))
        return out
    torch=anchors.get('iqbal',{}).get('hand_r') if age>=2.25 else None
    return darken(im,torch,1,ambient=.20)
def locker_inside(b,t,l):
    # Owner's latest direction: dark interior, whispers AFTER the visible departure.
    return Image.new('RGB',(W,HGT),'#050708')
def east_frame(b,t,l):
    ident=b['id'];age=local(b,t);q=phase(b,t);xs,moving=TL.progress(b,t)
    off=TL.camera(xs)
    if ident=='sundel_reveal':
        run_age=age-(b['end']-b['start']-b['tail'])
        off=round(off+(3680-TL.camera(TL.APPROACH))*max(0.,1.-max(0.,run_age)/4.0)*TL.smooth(age/.9))
    im=EAST.crop((off+PREFIX,0,off+PREFIX+W,HGT)).convert('RGB')
    direction=-1 if ident=='sundel_reveal' and moving else 1
    # The three lockers already exist behind the corridor's running track.
    draw_locker_frames(im,off,ident,age,False)
    if ident not in ('cover','clear'):draw_locker_frames(im,off,ident,age,True)
    else:
        for i,cx in enumerate(LOCKERS):
            if locker_depth(ident,age,i)<=.001:locker_leaf(im,cx-off,locker_open(ident,age,i))
    gx=None;ghost_layer=None
    reveal_at=b.get('ghost_reveal_at',b['start']+2.184)
    reveal_age=reveal_at-b['start']
    if ident=='sundel_reveal' and t>=reveal_at:
        gx=chase_ghost_x(xs)
        if -300<gx-off<W+300:
            ghost_layer=Image.new('RGBA',im.size)
            fade=TL.smooth((t-reveal_at)/.68)
            H.costumed_spirit(ghost_layer,'sundel_bolong_merah',gx-off,934,5.35,t-reveal_at,.91*(.10+.90*fade),direction=-1,running=moving,walking=moving,shadow_mix=1.-fade,voice_mouth=mouth(l,t) if l and l['cid']=='sundel_voice' else 0)
    if ident=='cover':
        # Same exact world coordinate at chase end; ghost crosses and leaves
        # only after everyone has entered and closed their locker.
        gx0=chase_ghost_x(TL.COVER)
        gx=gx0-340*max(0,age)
    hands={}
    running=moving and ident in ('sundel_reveal','wrong_door','real_door')
    for i,(cid,x) in enumerate(zip(IDS,xs)):
        depth=locker_depth(ident,age,i)
        # Closed doors completely occlude hidden cast; while stepping in or
        # out, visible torso/legs move back through the physical threshold.
        if depth>=.999 and locker_open(ident,age,i)<=.005:continue
        inside=ident in ('cover','clear') and depth>0
        hidden=ident=='cover' or (ident=='clear' and age<2.05)
        gest='idle' if inside else ('phone_low' if cid=='iqbal' and not hidden else ('explain' if l and l['cid']==cid else 'idle'))
        foot=934-58*depth
        if ident in ('wrong_door','real_door','handoff'):foot=934
        walking=moving or (ident in ('cover','clear') and 0<depth<1)
        # Phase is tied to distance travelled, not an unrelated three-Hz timer.
        # Full stride of original articulated gait is about 44 rig units.
        distance=abs(x-b['positions'][0][i])
        gait=distance/(40.*6.4*R.CAST[cid]['height'])
        if ident in ('cover','clear'):gait+=depth*.7
        layer=Image.new('RGBA',im.size) if inside else im
        anch=draw_actor(layer,cid,x-off,foot,t,walking,direction,'scared' if ident in ('sundel_reveal','cover','wrong_door') else 'worried',gest,'senter' if cid=='iqbal' and not hidden else None,l if l and l['cid']==cid else None,run=running,gait=gait,back=False,depth_walk=1.0 if inside else 0.,run_elapsed=max(0.,age-(b['end']-b['start']-b['tail'])) if ident=='sundel_reveal' and running else age if running else None,run_distance=distance if running else None,run_duration=b['tail'] if ident=='sundel_reveal' and running else (b.get('move_window') or [0,b['lead']])[1] if running else None)
        hands[cid]=anch
        if inside:
            # At the back wall the locker aperture masks only the part already
            # inside; the door leaf is then composited on top.
            if depth>.75:
                mask=Image.new('L',im.size);md=ImageDraw.Draw(mask)
                cx=LOCKERS[i]-off
                md.rectangle((cx-LW/2+14,TOP+15,cx+LW/2-14,BOTTOM-11),fill=255)
                from PIL import ImageChops
                layer.putalpha(ImageChops.multiply(layer.getchannel('A'),mask))
            im.paste(layer,(0,0),layer)
    if ident in ('cover','clear'):
        for i,cx in enumerate(LOCKERS):
            if locker_depth(ident,age,i)>.001:locker_leaf(im,cx-off,locker_open(ident,age,i))
    if ident=='cover' and gx is not None and -280<gx-off<W+280:
        # Foreground ghost passes in front of closed locker doors, never behind them.
        H.costumed_spirit(im,'sundel_bolong_merah',gx-off,934,5.35,age,1,direction=-1,walking=True)
    if ident in ('wrong_door','real_door') and t>=b['end']-.8:
        u=clamp((t-b['end']+.8)/.45);x=(2660 if ident=='wrong_door' else 5260)-off
        d=ImageDraw.Draw(im);d.rectangle((x,294,x+204,758),fill='#202d30',outline='#25282a',width=4)
        thick=int(198*(1-.88*u));d.polygon([(x+4,298),(x+4+thick,298+int(34*u)),(x+4+thick,754-int(28*u)),(x+4,754)],fill='#66747a',outline='#25282a',width=4)
        im=ImageEnhance.Brightness(im).enhance(1-clamp((t-b['end']+.35)/.35))
    elif ident=='handoff' and q>.94:
        im=ImageEnhance.Brightness(im).enhance(1-clamp((q-.94)/.06))
    torch=hands.get('iqbal',{}).get('hand_r')
    if ident=='cover' or (ident=='clear' and age<2.05):torch=None
    power=beam_power(age-max(0.,reveal_age-2.184)) if ident=='sundel_reveal' else 1.
    out=darken(im,torch,1 if direction>0 else -1,power=power,ambient=.19 if ident=='cover' else .12)
    if ghost_layer is not None:
        # Like accepted V10, only ghost pixels get a .35 visibility floor.
        # Keep the room itself dark; don't brighten the full frame.
        g=np.asarray(ghost_layer,dtype=np.float32);alpha=g[:,:,3:]/255.
        raw=np.asarray(im,dtype=np.float32);lit=np.asarray(out,dtype=np.float32)
        gain=np.maximum(.35,np.divide(lit,np.maximum(raw,1.)))
        out=Image.fromarray(np.clip(lit*(1.-alpha)+g[:,:,:3]*gain*alpha,0,255).astype(np.uint8))
    return out
def annex_plate():
    im=ANNEX.copy();d=ImageDraw.Draw(im)
    d.rectangle((1250,795,1919,819),fill='#3c5060');d.rectangle((1250,820,1919,1079),fill='#606e76');d.line((1250,820,1919,820),fill='#32383c',width=4)
    d.rectangle((0,0,310,818),fill='#52616b');d.line((309,0,309,818),fill='#26323a',width=6)
    rect(d,(65,235,278,818),'#6c767c');d.rectangle((83,254,258,806),outline='#39434b',width=7)
    d.rounded_rectangle((226,550,257,564),5,fill='#b4a36c',outline='#454136',width=2)
    d.rectangle((1240,94,1882,230),fill='#707e82',outline='#29343a',width=5)
    d.text((1560,162),'RUANG JENAZAH LAMA',font=BOLD,anchor='mm',fill='#592629')
    return im
def annex_frame(b,t,l,beats):
    ident=b['id'];q=phase(b,t);im=annex_plate();d=ImageDraw.Draw(im);xs,moving=TL.progress(b,t)
    hands={}
    for cid,x in zip(IDS,xs):
        gesture=('phone_low' if ident=='locked' else 'point_r') if cid=='iqbal' else 'idle'
        if cid=='nicol':
            if ident=='soft_objects':gesture='wave_r'
            elif ident in ('door_attempt','doctor_arrives','locked'):gesture='point_l'
            elif l and l['cid']==cid:gesture='explain'
        hands[cid]=draw_actor(im,cid,x,1005,t,moving,-1 if moving or ident in ('locked','door_attempt','doctor_arrives') else 1,'scared' if ident not in ('pinset','nurse_leaves') else 'worried',gesture,('senter_left' if ident=='locked' else 'senter') if cid=='iqbal' else None,l if l and l['cid']==cid else None,crouch=.85 if cid=='nicol' and ident in ('door_attempt','doctor_arrives') else 0)
    d=ImageDraw.Draw(im)
    # Fixed physical table, five nonbreakable pillows, no glass or detachable limb.
    d.rectangle((425,820,663,1020),fill='#56636c',outline='#2e373e',width=4);d.rectangle((410,799,680,836),fill='#8d9ca4',outline='#343d45',width=4)
    order=[b['id'] for b in beats];idx=order.index(ident);throwidx=order.index('soft_objects')
    count=0 if idx<throwidx else 5 if idx>throwidx else min(5,int(q*5))
    for j in range(count,5):
        if not (ident=='soft_objects' and j==count):pillow(d,455+(j%2)*130,790-(j//2)*46,['#a9b5be','#c9c2b3','#8fa9b5','#e0dbcf','#a9b5be'][j])
    nurseidx=order.index('suster');leaveidx=order.index('nurse_leaves')
    if nurseidx<=idx<=leaveidx:
        gx=2080-530*TL.smooth(q) if ident=='suster' else 1550
        if ident=='nurse_leaves':gx=1550+640*TL.smooth(q)
        draw_actor(im,'suster_ngesot',gx,935,t,ident in ('suster','nurse_leaves'),1 if ident=='nurse_leaves' else -1,'sad' if idx>=order.index('pinset') else 'angry','facepalm_r' if idx>=throwidx else 'idle',None,l if l and l['cid']=='suster_ngesot' else None)
    d=ImageDraw.Draw(im)
    if ident=='soft_objects' and count<5:
        p=(q*5)%1;hx,hy=hands['nicol']['hand_r'];u=clamp((p-.2)/.8);pillow(d,hx+(1545-hx)*u,hy-145*math.sin(math.pi*u)+(count%2)*245*u)
    if ident=='pinset':
        # Pinset/clip becomes visible AFTER last pillow, then travels in Nicol's hand.
        if q<.6:rect(d,(550,765,580,777),'#b9c6c7')
        else:
            hx,hy=hands['nicol']['hand_r']; d.line((hx-13,hy+4,hx,hy-22,hx+12,hy+4),fill='#c4ccd2',width=6)
    if ident in ('nurse_leaves','door_attempt','doctor_arrives'):
        hx,hy=hands['nicol']['hand_l'];d.line((hx-10,hy+5,hx,hy-18,hx+10,hy+5),fill='#c6cfd1',width=5)
    if ident=='doctor_arrives':
        dx=2110-780*TL.smooth(q);a=draw_actor(im,'hantu_dokter',dx,1005,t,True,-1,'angry','wave_r',None,l if l and l['cid']=='hantu_dokter' else None)
        hx,hy=a['hand_r'];d=ImageDraw.Draw(im);d.rounded_rectangle((hx-9,hy-65,hx+10,hy-3),4,fill='#b9d8dc',outline='#303d45',width=3);d.line((hx,hy-65,hx,hy-79),fill='#e4e9eb',width=3);d.line((hx-12,hy-4,hx+12,hy-4),fill='#c7d3dd',width=4)
        if t>=b['end']-.75:
            d=ImageDraw.Draw(im);u=clamp((t-b['end']+.75)/.40);d.rectangle((65,235,278,818),fill='#1e2e33',outline='#303d45',width=5);w=int(205*(1-.88*u));d.polygon([(69,240),(69+w,240+int(30*u)),(69+w,812-int(24*u)),(69,812)],fill='#6c767c',outline='#39434b',width=5)
            im=ImageEnhance.Brightness(im).enhance(1-clamp((t-b['end']+.35)/.35))
    return darken(im,hands['iqbal']['hand_r'],-1 if ident=='locked' else 1)
def speaker_cut(im,b,t,l,beats):
    if not l or l.get('internal'):return im
    xs,moving=TL.progress(b,t);ident=b['id'];age=local(b,t)
    if moving or ident in ('sundel_reveal','cover','clear','locker_whisper','wrong_door','doctor_arrives','soft_objects','pinset','nurse_leaves'):return im
    if l['cid'] in IDS:
        x=xs[IDS.index(l['cid'])]-(TL.camera(xs) if b['location']=='east' else 0)
    elif b['location']=='annex' and l['cid']=='suster_ngesot':x=1550
    else:return im
    # Natural medium shot: stable per speaker, actor is in the center.
    iw=1350;ih=760
    left=max(0,min(W-iw,round(x-iw/2)));top=235
    return im.crop((left,top,left+iw,top+ih)).resize((W,HGT),Image.Resampling.LANCZOS)
def frame(beats,t):
    b=next((b for b in beats if b['start']<=t<b['end']),beats[-1]); l=speaker(b,t)
    if b['id'] in ('cover','clear'):im=locker_wide(b,t,l)
    elif b['id']=='locker_whisper':im=locker_inside(b,t,l)
    else:im=east_frame(b,t,l) if b['location']=='east' else annex_frame(b,t,l,beats)
    return overlays(im,b,t,l)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--preflight',action='store_true');ap.add_argument('--voices',nargs='*');ap.add_argument('--out')
    a=ap.parse_args()
    if a.preflight:
        beats=TL.make_timeline(preflight=True); folder=TL.ROOT/'opening-preflight';folder.mkdir(exist_ok=True)
        for b in beats:
            for k,u in enumerate((.18,.59,.91)):
                frame(beats,b['start']+u*(b['end']-b['start'])).resize((960,540)).save(folder/f"{b['id']}-{k}.jpg",quality=90)
        print('45 visual preflight frames generated; not final')
        return
    takes=TL.load_takes(a.voices or []);beats=TL.make_timeline(takes)
    if not a.out:raise ValueError('Output path required')
    import json
    pathlib.Path(a.out+'.timeline.json').write_text(json.dumps(beats,ensure_ascii=False,indent=2))
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','24','-i','-','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p',a.out],stdin=subprocess.PIPE)
    for i in range(math.ceil(beats[-1]['end']*FPS)):
        p.stdin.write(frame(beats,i/FPS).tobytes())
    p.stdin.close();assert p.wait()==0
if __name__=='__main__':main()
