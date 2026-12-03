"""MAKINA: every object of the three pages (FRONT, VOICE, MIXER) as the panel editor draws it, at the place the user gave it.

This is the panel editor's build script (the pictures the user arranged), kept as the one source of the objects: the
keys, name boxes, screens and printed words are drawn here; the layouts the user exported (layout/*.json) are applied
in the order they were made. tools/skin.py turns the result into the plugin's skin. GPL-3.0."""
import sys, os, json, numpy as np
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'
sys.path.insert(0,ROOT+'tools')
import zynth_panel as P, knob_inv
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage as ndi
W,H=1280,628
REDT=(0xd4,0x29,0x2c); RED=np.array(REDT,float)
rng=np.random.default_rng(3)
n=ndi.gaussian_filter1d(rng.normal(0,1,(H,W)),40,axis=1); n/=n.std()
n2=ndi.gaussian_filter1d(rng.normal(0,1,(H,W)),6,axis=1); n2/=n2.std()
BG=np.array([0xcd,0xcb,0xc6],float)[None,None,:]+(n*5+n2*2.5+np.linspace(8,-8,H)[:,None])[...,None]
def F(sz,f='Michroma-Regular.ttf'): return ImageFont.truetype(ROOT+'art/fonts/'+f,sz)
SRC={'panel':'zynth_panel.png','voice':'zynth_voice_clean.png','mixer':'zynth_mixer_clean.png'}   # LXRXXL ZYNTH's pages: the display's place, the fader slots (without their caps)
def src(name): return np.asarray(Image.open(ROOT+'art/src/'+SRC[name]).convert('RGB')).astype(float)
PAD=40
class L:
    def __init__(s): s.img=Image.new('RGBA',(W+2*PAD,H+2*PAD),(0,0,0,0)); s.dr=ImageDraw.Draw(s.img,'RGBA')
    def button(s,cx,cy,w,h,lit=False,label=None,fs=20):
        cx+=PAD; cy+=PAD; x0,y0,x1,y1=cx-w/2,cy-h/2,cx+w/2,cy+h/2; r=7; dr=s.dr
        s.btn=(cx,cy,w,h)
        sh=Image.new('L',s.img.size,0); ImageDraw.Draw(sh).rounded_rectangle((x0-1,y0+1,x1+1,y1+4),r+2,fill=153); sh=sh.filter(ImageFilter.GaussianBlur(2.6)); s.img.paste((0,0,0),(0,0),sh.point(lambda v:1 if v>0 else 0))   # shadow is no longer baked in: the editor casts it (SHADE controls); this keeps the sprite box the same
        dr.rounded_rectangle((x0-2,y0-2,x1+2,y1+2),r+2,fill=(8,8,8,255))
        top=(0xe6,0x3a,0x3c) if lit else (58,58,56); bot=(0xb0,0x1c,0x20) if lit else (30,30,29)
        ga=np.linspace(0,1,int(h))[:,None,None]
        g=Image.fromarray((np.array(top)*(1-ga)+np.array(bot)*ga).repeat(int(w),1).astype('uint8'))
        mk=Image.new('L',g.size,0); ImageDraw.Draw(mk).rounded_rectangle((0,0,g.size[0]-1,g.size[1]-1),r,fill=255)
        s.img.paste(g,(int(x0),int(y0)),mk); dr.line((x0+r,y0+1.5,x1-r,y0+1.5),fill=(255,255,255,150 if lit else 70),width=1)
        if label:
            f=F(fs); l_,t_,r_,b_=dr.textbbox((0,0),label,font=f); dr.text((cx-(l_+r_)/2,cy-(t_+b_)/2),label,font=f,fill=(240,240,238,255))
    def knob(s,cx,cy,sz,ang,ring=True):
        cx+=PAD; cy+=PAD; r=sz*0.525
        if ring:
            for t in range(-135,136,18):
                t_=np.radians(t); s.dr.line((cx+np.sin(t_)*(r-5),cy-np.cos(t_)*(r-5),cx+np.sin(t_)*r,cy-np.cos(t_)*r),fill=(20,20,20,255),width=3)
        rr=sz*0.47; d=int(rr*2*400/(2*172)); kn=knob_inv.render((.06,.06,.065),ang).resize((d,d),Image.LANCZOS)
        sh=Image.new('L',(d+40,d+40),0); ImageDraw.Draw(sh).ellipse((20,26,20+d*0.93,26+d*0.93),fill=150)
        sh=sh.filter(ImageFilter.GaussianBlur(7)); s.img.paste((40,38,36),(int(cx-d/2-20+d*0.035),int(cy-d/2-20+d*0.035)),sh)
        s.img.paste(kn,(int(cx-d/2),int(cy-d/2)),kn)
    def box(s,cx,cy,w,h,text='',fs=22,font='Michroma-Regular.ttf'):
        cx+=PAD; cy+=PAD
        if text:      # the box grows sideways so the text never sits tight against its edges
            f=F(fs,font); l_,t_,r_,b_=s.dr.textbbox((0,0),text,font=f); w=max(w,(r_-l_)+(22 if fs>=20 else 10))
        s.dr.rounded_rectangle((cx-w/2,cy-h/2,cx+w/2,cy+h/2),5,fill=(10,6,6,255),outline=(0x8a,0x1c,0x1e,255),width=2)
        if text: s.dr.text((cx-(l_+r_)/2,cy-(t_+b_)/2),text,font=f,fill=REDT)
    def text(s,cx,y,t,fs=14): 
        f=F(fs); tw=s.dr.textlength(t,font=f); s.dr.text((cx+PAD-tw/2,y+PAD),t,font=f,fill=(18,18,18,255))
    def led(s,x,y,word,fs=22,pitch=30):
        x+=PAD; y+=PAD; f=F(fs,'DSEG14Classic-Italic.ttf')
        s.dr.rounded_rectangle((x,y,x+len(word)*pitch+12,y+fs+7),4,fill=(8,5,5,255),outline=(0x8a,0x1c,0x1e,255),width=2)
        for i,ch in enumerate(word):
            s.dr.text((x+9+i*pitch,y+3),'~',font=f,fill=(42,9,10,255)); s.dr.text((x+9+i*pitch,y+3),ch,font=f,fill=(0xf0,0x30,0x32,255))
    def fader(s,a,x,y0,y1,half=10,src=None):
        x=int(round(x)); X=x+PAD; Y0=y0+PAD; Y1=y1+PAD; sx,sy=src or (x,y0)
        s.dr.rounded_rectangle((X-19,Y0,X+19,Y1),6,fill=(190,188,183,255),outline=(120,118,114,255),width=1)
        s.dr.line((X-18,Y0+6,X-18,Y1-6),fill=(245,245,243,200),width=1)
        crop=Image.fromarray(a[sy+8:sy+(y1-y0)-8,sx-half:sx+half+1].astype('uint8'))
        mk=Image.new('L',crop.size,0); ImageDraw.Draw(mk).rounded_rectangle((0,0,crop.size[0]-1,crop.size[1]-1),5,fill=255)
        s.img.paste(crop,(X-half,Y0+8),mk)
    def poly(s,pts): s.dr.polygon([(x+PAD,y+PAD) for x,y in pts],fill=(18,18,18,255))
    def rect(s,b): s.dr.rectangle((b[0]+PAD,b[1]+PAD,b[2]+PAD,b[3]+PAD),fill=(18,18,18,255))
    def ell(s,b): s.dr.ellipse((b[0]+PAD,b[1]+PAD,b[2]+PAD,b[3]+PAD),fill=(18,18,18,255))
    def paste(s,im,x,y): s.img.paste(im,(x+PAD,y+PAD))
SS=2
_kc={}; _bc={}
def knob_img(sz,ang):
    if (sz,ang) in _kc: return _kc[(sz,ang)]
    d=int(round(sz*0.47*2*400/344)); tl=max(3,int(round(sz*0.05))); gap=2
    RW=d+2*(gap+tl)+6                                # the sprite size of the previous version (ticks, centred halo)
    mg=max(gap+tl+3,int(d*0.24)+2); D=d+2*mg         # room for a cast shadow
    big=knob_inv.render((.06,.06,.065),ang).resize((d*SS,d*SS),Image.LANCZOS)
    im=Image.new('RGBA',(D*SS,D*SS),(0,0,0,0)); o=mg*SS; c=D*SS/2
    A=4; T=Image.new('L',(D*SS*A,D*SS*A),0); td=ImageDraw.Draw(T); ca=D*SS*A/2; r0=(d/2+gap)*SS*A; r1=r0+tl*SS*A; wd=max(2,int(round(max(1.3,sz*0.014)*SS*A)))
    for i in range(11):
        t_=np.radians(-135+27*i); td.line((ca+np.sin(t_)*r0,ca-np.cos(t_)*r0,ca+np.sin(t_)*r1,ca-np.cos(t_)*r1),fill=255,width=wd)
    im.paste((22,22,22),(0,0),T.resize((D*SS,D*SS),Image.LANCZOS))
    # shadow: small, smooth, falling straight down, the same idea as the keys
    def blob(dx,dy,rr,blur,a_):
        s_=Image.new('L',(D*SS,D*SS),0); ImageDraw.Draw(s_).ellipse((c+dx*SS-rr*SS,c+dy*SS-rr*SS,c+dx*SS+rr*SS,c+dy*SS+rr*SS),fill=a_)
        return s_.filter(ImageFilter.GaussianBlur(blur*SS))
    k_=d/400.0; sh=np.asarray(blob(0,9*k_,165.7*k_,max(0.8,9*k_),153))      # exactly the shadow of the user's own knob script (VARIANT tools/knob_render.py): disc the size of the knob, 9/400 down, blur 9/400, strength 0.6
    L2=Image.new('RGBA',im.size,(0,0,0,0));  im.alpha_composite(big,(o,o))
    _kc[(sz,ang)]=(im,D,d+16,RW); return _kc[(sz,ang)]
def old_bbox(cx,cy,sz,ring):
    if (sz,ring) not in _bc:
        l=L(); l.knob(300,300,sz,0,ring); bb=l.img.getbbox(); _bc[(sz,ring)]=(bb[0]-PAD-300,bb[1]-PAD-300,bb[2]-bb[0])
    ox,oy,bw=_bc[(sz,ring)]; return cx+ox,cy+oy,bw
def conv_key(o,r):
    pw,ph,pax,pay=o['kp']; ax,ay=o['ka']; sx=r['w']/pw; sy=r['h']/ph; Ax=r['x']+pax*sx; Ay=r['y']+pay*sy
    o.update(x=int(round(Ax-ax*sx)),y=int(round(Ay-ay*sy)),w=int(round(o['sw']*sx)),h=int(round(o['sh']*sy)))
PAGES=[]
class Pg:
    def __init__(s,name): s.name=name; s.objs=[]; PAGES.append(s)
    def add(s,id,typ,fn,text=None):
        l=L(); fn(l); bb=l.img.getbbox()
        if not bb: return
        d_=dict(id=id,type=typ,x=bb[0]-PAD,y=bb[1]-PAD,w=bb[2]-bb[0],h=bb[3]-bb[1],text=text,_im=l.img.crop(bb),_fn=fn,_bb=bb)
        if getattr(l,'btn',None):      # a key: where its centre sits in the picture now, and where it sat in the previous picture
            cx,cy,w,h=l.btn; l2=Image.new('L',l.img.size,0); ImageDraw.Draw(l2).rounded_rectangle((cx-w/2-3,cy-h/2-2,cx+w/2+3,cy+h/2+5),10,fill=255); ob=l2.getbbox()
            d_.update(ka=[round(cx-bb[0],1),round(cy-bb[1],1)],kp=[ob[2]-ob[0],ob[3]-ob[1],round(cx-ob[0],1),round(cy-ob[1],1)])
        s.objs.append(d_)
    def knob(s,id,cx,cy,sz,ang,text,pub):
        im,D,qw,rw=knob_img(sz,ang); bx,by,bw=old_bbox(*pub)      # pub: the geometry of the version already published (cx,cy,sz,ring)
        s.objs.append(dict(id=id,type='knob',x=int(round(cx-D/2)),y=int(round(cy-D/2)),w=D,h=D,text=text,_im=im,_sz=sz,_ang=ang,nw=D,qw=qw,rw=rw,pw=bw,pcx=round(pub[0]-bx,1),pcy=round(pub[1]-by,1)))
# ------------------------------------------------ FRONT
pg=Pg('FRONT'); a=src('panel')
SND=['drive','timbre','morph','vcf_env','resonance','cutoff','lfo_rate','lfo_lvl']; EFX=['vca_atk','vca_env','sustain','vca_rel','dly_wet','dly_time','chaos_depth','shift_mix']
NS=['PTCH','SCAL','KEY','DTUN','CUT','RES','ENV','DEC']; NE=['TIME','FB','LOFI','DRIV','DAMP','LOW','FEEL','TRK']
MOVE={'chaos_depth':(0,-4),'shift_mix':(0,-4),'vca_atk':(0,-8),'vca_env':(0,-8),'sustain':(0,-8),'vca_rel':(0,-8),'lfo_rate':(0,-7),'lfo_lvl':(13,-5),'sub_lvl':(0,-7)}
SIZE={'lfo_rate':80,'lfo_lvl':80,'sub_lvl':80}; kn={}
ROLE={**{k:'S%d %s'%(i+1,nm) for i,(k,nm) in enumerate(zip(SND,NS))},**{k:'E%d %s'%(i+1,nm) for i,(k,nm) in enumerate(zip(EFX,NE))},'sub_lvl':'LVL','sel':'SELECT','note':'VELOCITY','srnd_amt':'STEP RND AMT','rnd_amt':'SOUND RND AMT'}
for i,k in enumerate(P.KNOBS):
    if k[0]==0:
        cx,cy=P.page(0,k[2],k[3]); dx,dy=MOVE.get(k[1],(0,0)); kn[k[1]]=(cx+dx,cy+dy,SIZE.get(k[1],k[4]),-120+(i*67)%240)
for k,(cx,cy,sz,ang) in kn.items():
    pg.knob('knob_'+k,cx,cy,sz,ang,ROLE.get(k),(cx,cy,sz,k not in('sel','note')))
for lst,names,pre in ((SND,NS,'S'),(EFX,NE,'E')):
    for i,(k,nm) in enumerate(zip(lst,names)):
        cx,cy,sz,_=kn[k]; r=sz*0.525
        yy_=cy-r-15 if k in('dly_wet','dly_time') else cy+r+15
        pg.add('name_%s%d'%(pre,i+1),'namebox',lambda l,cx=cx,yy_=yy_,sz=sz,nm=nm: l.box(cx,yy_,96 if sz<110 else 112,28,nm),nm)
cx,cy,sz,_=kn['sub_lvl']; pg.add('name_LVL','namebox',lambda l: l.box(cx,cy+80*0.525+15,96,28,'LVL'),'LVL')
for i in range(8):
    cx,_=P.page(0,P.KEYS['trk%d'%(i+1)][1],0)
    pg.add('trk%d'%(i+1),'key',lambda l,cx=cx,i=i: l.button(cx,38,58,33,i==0,str(i+1)),str(i+1))
    pg.add('trk%d'%(i+9),'key',lambda l,cx=cx,i=i: l.button(cx,82,58,33,i==4,str(i+9)),str(i+9))
FN=['VEL',None,None,None,'LAST','MODE','TRNS','SCAL','ARP',None,'RND','CLR','COPY','PSTE','BANK','PATT']
for k,v in P.KEYS.items():
    if v[0]!=0 or k.startswith('trk'): continue
    cx,cy=P.page(0,v[1],v[2]); dd=v[3]
    if k[0]=='s' and k[1:].isdigit():
        i=int(k[1:]); pg.add('step%d'%i,'key',lambda l,cx=cx,cy=cy,dd=dd,i=i: l.button(cx,cy+1,dd*1.2,dd*0.95,i in(1,5,9,13),str(i),22),str(i))
        if FN[i-1]: pg.add('txt_step%d'%i,'text',lambda l,cx=cx,i=i: l.text(cx,579,FN[i-1],14),FN[i-1])
    else:
        pg.add('key_'+k,'key',lambda l,cx=cx,cy=cy,dd=dd,k=k: l.button(cx,cy-4,dd*1.3,dd*0.82,k=='play'),k.upper())
        lab={'shift':'SHIFT','link':'LINK','mute':'MUTE','octd':'-1 OCT','octu':'+1 OCT','tap':'TAP'}.get(k); ly=cy+19
        if lab: pg.add('txt_'+k,'text',lambda l,cx=cx,ly=ly,lab=lab: l.text(cx,ly-1,lab,13),lab)
        if k in('play','barr'): pg.add('ico_'+k,'text',lambda l,cx=cx,ly=ly: l.poly([(cx-6,ly),(cx-6,ly+14),(cx+7,ly+7)]),k)
        if k=='barl': pg.add('ico_'+k,'text',lambda l,cx=cx,ly=ly: l.poly([(cx+6,ly),(cx+6,ly+14),(cx-7,ly+7)]),k)
        if k=='stop': pg.add('ico_stop','text',lambda l,cx=cx,ly=ly: l.rect((cx-6,ly+1,cx+6,ly+13)),k)
        if k=='rec': pg.add('ico_rec','text',lambda l,cx=cx,ly=ly: l.ell((cx-7,ly,cx+7,ly+14)),k)
pg.add('key_steprnd','key',lambda l: l.button(549,176,50,40),'STEP RANDOM'); pg.add('key_soundrnd','key',lambda l: l.button(744,176,50,40),'SOUND RANDOM')
pg.add('txt_steprnd','text',lambda l: l.text(549,128,'?',18),'?'); pg.add('txt_soundrnd','text',lambda l: l.text(744,128,'!',18),'!')
cx,cy=P.page(0,505,175); pg.add('key_panic','key',lambda l,cx=cx,cy=cy: l.button(cx,cy,112,84,True),'PANIC')
x0,y0,x1,y1=536,288,746,362; d=a[y0:y1,x0:x1]; lum=np.clip((d[...,2]-40)/200,0,1)
disp=Image.fromarray((np.array([12,6,6])+(RED-np.array([12,6,6]))*lum[...,None]).astype('uint8'))
pg.add('display','screen',lambda l: l.paste(disp,x0,y0),'120')
pg.add('fx_window','screen',lambda l: l.box(400,478,150,28,'FX 13 ECHO',14),'FX 13 ECHO')
pg.add('title_led','screen',lambda l: l.led(166,598,'MAKINA'),'MAKINA')
for id_,cx,y,t,fs in (('txt_track',424,43,'TRACK',14),('txt_bar',950,494,'BAR',13),('txt_select',575,478,'SELECT / GATE',13),('txt_velocity',721,478,'VELOCITY',13)):
    pg.add(id_,'text',lambda l,cx=cx,y=y,t=t,fs=fs: l.text(cx,y,t,fs),t)
# ------------------------------------------------ VOICE
pg=Pg('VOICE'); a=src('voice')
RX=[724,799,872,945,1020,1093,1167,1242]; LX=[38,112,186,260,334,408,482,556]      # both sides: two rows of 8, the right block's look
SENDS=['AMD','AMF','EQF','EQG','FLTF','FLTW','FLTQ','SRR']
TR=[(1,'REESE','RS',NS,LX),(2,'MINI ATLANTIS','AT',['PTCH','SCAL','KEY','WAVE','CUT','RES','ENV','DEC'],RX)]   # two tracks on the page: left side, right side
for t,nm,sh,pn,xs in TR:
    for i,x in enumerate(xs):
        pg.add('fader_T%d_P%d'%(t,i+1),'fader',lambda l,x=x,i=i: l.fader(a,x,42,262,11,(RX[i],42)),'T%d %s'%(t,pn[i]))
        pg.add('name_T%d_P%d'%(t,i+1),'namebox',lambda l,x=x,i=i,pn=pn: l.box(x,290,66,36,pn[i],14),pn[i])
        pg.add('fader_T%d_M%d'%(t,i+1),'fader',lambda l,x=x,i=i: l.fader(a,x,314,532,11,(RX[i],314)),'T%d %s'%(t,SENDS[i]))
        pg.add('name_T%d_M%d'%(t,i+1),'namebox',lambda l,x=x,i=i: l.box(x,559,66,36,SENDS[i],14),SENDS[i])
    x0=xs[0]-33; snd=('SUB REESE','ACID LINE')[t-1]; mc=('REESE','ATLANTIS')[t-1]       # the same header on each side
    pg.add('T%d_track'%t,'screen',lambda l,x0=x0,t=t: l.box(x0+46,21,92,34,'TRACK %d'%t,12),'TRACK %d'%t)
    pg.add('T%d_machine'%t,'screen',lambda l,x0=x0,mc=mc: l.box(x0+175,21,150,34,mc,20,'DSEG14Classic-Italic.ttf'),mc)
    pg.add('T%d_machine_prev'%t,'key',lambda l,x0=x0: l.button(x0+272,21,34,30,False,'<',16),'<'); pg.add('T%d_machine_next'%t,'key',lambda l,x0=x0: l.button(x0+310,21,34,30,False,'>',16),'>')
    pg.add('T%d_sound'%t,'screen',lambda l,x0=x0,snd=snd: l.box(x0+420,21,170,34,snd,13),snd)
    pg.add('T%d_sound_prev'%t,'key',lambda l,x0=x0: l.button(x0+527,21,34,30,False,'<',16),'<'); pg.add('T%d_sound_next'%t,'key',lambda l,x0=x0: l.button(x0+565,21,34,30,False,'>',16),'>')
pg.add('screen_status','screen',lambda l: l.box(640,607,1260,30,'TRACKS 1 - 2',16),'status')
# ------------------------------------------------ MIXER
pg=Pg('MIXER'); a=src('mixer'); SX=[49+141.2*i for i in range(8)]
GRID=['PAN','EC','RV','SC','FG','CR','CL','RN']
for i,x in enumerate(SX):
    n_=i+1
    pg.add('num%d'%n_,'screen',lambda l,x=x,n_=n_: l.box(x-28,29,40,38,str(n_),24,'DSEG14Classic-Italic.ttf'),str(n_))
    pg.add('name%d'%n_,'namebox',lambda l,x=x,i=i: l.box(x+20,29,50,38,['RS','AT','ST','BL','PU','PZ','WT','SW'][i],20),'machine')
    for j,g in enumerate(GRID):
        kx=x-21+48*(j%2); ky=96+92*(j//2); pkx=x-25+50*(j%2); pky=92+92*(j//2)
        kid=('pan%d'%n_) if g=='PAN' else 'send_%s%d'%(g,n_)
        pg.knob(kid,kx,ky,40,-120+(j*53)%240 if j else 0,'PAN' if g=='PAN' else 'SEND '+g,(pkx,pky,46,True))
        pg.add('txt_'+kid,'text',lambda l,kx=kx,ky=ky,g=g: l.text(kx,ky+25,g,13),g)
    pg.add('level%d'%n_,'fader',lambda l,x=x: l.fader(a,x+69,48,466,10),'LEVEL'); pg.add('txt_level%d'%n_,'text',lambda l,x=x: l.text(x+69,30,'LVL',10),'LVL')
    pg.add('mute%d'%n_,'key',lambda l,x=x,i=i: l.button(x-9,507,62,50,i==2,'M',20),'M'); pg.add('solo%d'%n_,'key',lambda l,x=x: l.button(x+60,507,62,50,False,'S',20),'S')
pg.add('master','fader',lambda l: l.fader(a,1203,52,554,12),'MASTER'); pg.add('txt_master','text',lambda l: l.text(1203,18,'MASTER',15),'MASTER')
pg.add('bank_1_8','key',lambda l: l.button(70,604,110,36,True,'1-8',18),'1-8'); pg.add('bank_9_16','key',lambda l: l.button(196,604,110,36,False,'9-16',18),'9-16')
# ------------------------------------------------ the user's saved FRONT layout becomes the starting state; TRK knob removed
USER=json.load(open(ROOT+'layout/MAKINA_layout_front_v2.json'))['pages']
for pg in PAGES:
    if pg.name=='FRONT': pg.objs=[o for o in pg.objs if o['id'] not in('knob_shift_mix','name_E8')]
    for o in pg.objs: o['sw'],o['sh']=o['_im'].size
    u={r['id']:r for r in USER.get(pg.name,[])}
    for o in pg.objs:
        if o['id'] not in u: continue
        r=u[o['id']]
        if 'pw' in o:      # a knob saved with the old sprite: keep its centre and its scale
            s=r['w']/o['pw']; cx=r['x']+o['pcx']*s; cy=r['y']+o['pcy']*s; w=int(round(o['nw']*s)); o.update(x=int(round(cx-w/2)),y=int(round(cy-w/2)),w=w,h=w)
        elif 'kp' in o: conv_key(o,r)
        else: o.update(x=r['x'],y=r['y'],w=r['w'],h=r['h'])
# ------------------------------------------------ the layout exported at 19:14 (current knob pictures) goes on top
U3=json.load(open(ROOT+'layout/MAKINA_layout_v3.json'))['pages']
for pg in PAGES:
    u={r['id']:r for r in U3.get(pg.name,[])}
    for o in pg.objs:
        if o['id'] in u:
            r=u[o['id']]
            if 'rw' in o:      # a knob saved with the previous picture: keep its centre and scale
                s=r['w']/o['rw']; w=int(round(o['nw']*s)); o.update(x=int(round(r['x']+r['w']/2-w/2)),y=int(round(r['y']+r['h']/2-w/2)),w=w,h=w)
            elif 'kp' in o: conv_key(o,r)
            else: o.update(x=r['x'],y=r['y'],w=r['w'],h=r['h'])
        if o['id']=='txt_velocity' and 'txt_note' in u:      # relabelled: keep the centre the old label had
            r=u['txt_note']; o.update(x=int(round(r['x']+r['w']/2-o['w']/2)),y=int(round(r['y']+r['h']/2-o['h']/2)))
# ------------------------------------------------ name boxes that grew wider keep the centre and height the user gave them
for pg in PAGES:
    for o in pg.objs:
        if o['type'] in('namebox','screen') and o['w']!=o['sw']:
            sc=o['h']/o['sh']; nw=int(round(o['sw']*sc)); o.update(x=int(round(o['x']+o['w']/2-nw/2)),w=nw)
# ------------------------------------------------ mixer: PAN, EC, RV, SC staggered like the lower four the user placed
for pg in PAGES:
    if pg.name!='MIXER': continue
    by={o['id']:o for o in pg.objs}
    for n_ in range(1,9):
        dx=by['send_FG%d'%n_]['x']+4
        for kid,cx,cy in (('pan%d'%n_,28,90),('send_EC%d'%n_,70,140),('send_RV%d'%n_,28,190),('send_SC%d'%n_,70,240)):
            k=by[kid]; k.update(x=int(cx+dx-k['w']/2),y=int(cy-k['h']/2)); t=by['txt_'+kid]; t.update(x=int(round(cx+dx-t['w']/2)),y=cy+32)
# ------------------------------------------------ the layout exported at 19:58 (the shade, and mixer strip 1): exact rectangles
U4=json.load(open(ROOT+'layout/MAKINA_layout_v4.json'))
SHADE=U4['shade']
for pg in PAGES:
    u={r['id']:r for r in U4['pages'].get(pg.name,[])}
    for o in pg.objs:
        if o['id'] in u: r=u[o['id']]; o.update(x=r['x'],y=r['y'],w=r['w'],h=r['h'])
