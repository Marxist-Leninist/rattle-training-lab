from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
from pathlib import Path
import subprocess as s, tempfile, json, math, wave, textwrap, os
os.chdir(Path(__file__).resolve().parent)
W,H,FPS=1280,720,24
C='#0b131a'; PANEL='#14232c'; WHITE='#f3f6ec'; MUTED='#aabcbe'; MINT='#99edcb'; GOLD='#fec878'; LINE='#2d454c'
sans='/usr/share/fonts/truetype/dejavu/DejaVuSans'
mono='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
@lru_cache(None)
def font(n,b=False,m=False): return ImageFont.truetype(mono if m else sans+('-Bold' if b else '')+'.ttf',n)

scenes=[
("RATTLE GRAVITY LAB","What did we actually check?",[
"Can we distinguish a mathematical result from evidence about the universe? We used Rattle to check both kinds of claim, without confusing them.",
"The proof checker verified an identity for weak gravity. The linearised field equation is unchanged by a gauge shift. This is not a theory of quantum gravity."]),
("OBSERVATIONS","Three screens. No unification.",[
"The empirical tool checks predictions against wave timing, differential free fall, and gravitational clock shift. Passing is compatibility with those screens, not proof of a theory.",
"Rattle also read all one hundred and one rows of the O four C release. The speed constraint comes from a separate event: G W seventeen oh eight seventeen, and its light signal."]),
("TIME AND CAUSALITY","Different ages, same reunion.",[
"In the ideal round trip at zero point eight times light speed, Earth ages ten years. The traveller ages six. Neither goes back in time.",
"The Pantheon Plus redshifts contradict the original homogeneous Gödel universe with comoving sources. That prediction is zero redshift. Other spacetime geometries are not ruled out by this test."]),
("A FUTURE EXPERIMENT","What could rule a model out?",[
"A Bell fidelity above one half, caused only by gravity, would rule out a mediator limited to local operations and classical messages under the stated assumptions.",
"The conditional bound is not an observation that spacetime is quantum."]),
("SUBLIGHT GEOMETRY","A steady shell is not a drive.",[
"The Fuchs shell solution has positive energy and a constant speed of four per cent of light speed. The example mass is two point three seven Jupiters.",
"It supplies no acceleration mechanism. A reflected light pulse has an ideal incident energy budget. An equal mass recoiler gives a different number: total final kinetic energy. Neither calculation says how to keep the shell geometry intact."]),
("OPTICAL ANALOGUE","Match a delay, not gravity.",[
"Over twenty metres, the chosen optical index adds about zero point six seven four nanoseconds. That reproduces a light travel delay, not gravitational time dilation, and it provides no thrust.",
"The useful results are the exact limits and the observations that can test them."])
]
captions={
"Rattle also read all one hundred and one rows of the O four C release. The speed constraint comes from a separate event: G W seventeen oh eight seventeen, and its light signal.":"Rattle also read all 101 rows of the O4c release. The speed constraint comes from a separate event: GW170817 and its light signal.",
"In the ideal round trip at zero point eight times light speed, Earth ages ten years. The traveller ages six. Neither goes back in time.":"In the ideal round trip at 0.8c, Earth ages 10 years. The traveller ages 6. Neither goes back in time.",
"The Fuchs shell solution has positive energy and a constant speed of four per cent of light speed. The example mass is two point three seven Jupiters.":"The Fuchs shell solution has positive energy and a constant speed of 0.04c. The example mass is 2.37 Jupiter masses.",
"Over twenty metres, the chosen optical index adds about zero point six seven four nanoseconds. That reproduces a light travel delay, not gravitational time dilation, and it provides no thrust.":"Over 20 metres, the chosen optical index adds about 0.674 nanoseconds. That reproduces a light travel delay, not gravitational time dilation, and it provides no thrust."}
notes=[
"Source: Tong, General Relativity §5  •  Rattle / AnTT proof receipt",
"Sources: GWOSC GWTC-6.0 O4c; Abbott et al. (2017); Touboul and Bothwell et al. (2022)",
"Sources: Einstein (1905); Gödel (1949); Scolnic et al., Pantheon+ Data Release",
"Sources: Bose et al.; Marletto & Vedral (2017)  •  Rattle / AnTT identity check",
"Source: Fuchs et al. (2024)  •  Rattle endpoint budgets, schematic only",
"Sources: Pendry et al. (2006); Philbin et al. (2008)  •  Rattle optical timing calculation",
]
def run(argv,**kw): return s.run(argv,check=True,**kw)
def ts(t):
    o=round(t*1000)
    return '%02d:%02d:%02d.%03d'%(o//3600000,o//60000%60,o//1000%60,o%1000)
def render(i,t,dur):
 im=Image.new('RGB',(W,H),C); d=ImageDraw.Draw(im)
 def txt(x,y,st,n=23,col=WHITE,b=False,m=False):
    assert d.textlength(st,font=font(n,b,m))<=W-x-25,st
    d.text((x,y),st,fill=col,font=font(n,b,m),anchor='lt')
 def r(x,y,w,h,col=PANEL,outline=None):
    d.rounded_rectangle((x,y,x+w,y+h),14,fill=col,outline=outline,width=2)
 def line(a,b,col=LINE,w=4):d.line((*a,*b),fill=col,width=w)
 def dot(x,y,col=MINT,r=6):d.ellipse((x-r,y-r,x+r,y+r),fill=col)
 def card(x,y,w,k,v,sub=None):
    r(x,y,w,119);txt(x+17,y+15,k,17,GOLD,m=True);txt(x+17,y+45,v,32,WHITE,True)
    if sub:txt(x+18,y+85,sub,17,MUTED)
 def foot(st):txt(76,574,st,24,MUTED)
 d.rectangle((0,0,W,7),fill=MINT)
 txt(74,37,'SG RESEARCH  /  GRAVITY NOTEBOOK',18,MINT,m=True)
 txt(1130,37,f'{i+1} / 06',16,MUTED,m=True)
 txt(74,103,scenes[i][0],19,GOLD,m=True)
 txt(74,146,scenes[i][1],51,WHITE,True)
 if i==0:
    r(74,243,1132,281)
    txt(107,280,'WEAK GRAVITY',21,GOLD,m=True)
    txt(106,342,'G⁽¹⁾[h + ∂ξ + (∂ξ)ᵀ] = G⁽¹⁾[h]',44,MINT,True)
    txt(108,436,'Same linearised field equation after a change of gauge.',26,WHITE)
    foot('Proved: the encoded algebra. Not proved: a quantum theory of gravity.')
 if i==1:
    card(74,243,359,'SCREEN 01','Wave speed','GW170817 + light')
    card(461,243,359,'SCREEN 02','Free fall','MICROSCOPE: titanium vs platinum')
    card(848,243,358,'SCREEN 03','Clock shift','Strontium atomic clock')
    r(74,390,1132,133)
    txt(104,419,'101 O4c catalogue rows',34,MINT,True)
    txt(104,472,'Catalogue scan only. Not strain analysis or an independent speed bound.',23,WHITE)
    foot('Passing the three screens means the predictions fit these selected checks.')
 if i==2:
    r(74,233,554,291); r(656,233,550,291)
    txt(102,251,'IDEAL ROUND TRIP  /  0.8c',18,GOLD,m=True)
    for j,(a,b,l) in enumerate([((119,466),(549,466),'Earth · 10 y'),((119,466),(334,333),'Traveller · 6 y'),((334,333),(549,466),'')]):
        line(a,b,[MUTED,MINT,MINT][j]);dot(*a);dot(*b)
        if l:txt(156 if j==0 else 241,478 if j==0 else 296,l,20,WHITE,True)
    txt(681,251,'SUPERNOVA REDSHIFTS',18,GOLD,m=True)
    txt(681,307,'1,701 Pantheon+ rows',31,WHITE,True)
    txt(681,379,'955 clear the stated cut',29,MINT,True)
    txt(681,436,'Original Gödel model predicts zero.',21,MUTED)
    txt(681,469,'Not a test of every time-loop geometry.',20,MUTED)
    foot('Reunited after the same trip, not returned to the departure event.')
 if i==3:
    r(74,240,1132,281)
    txt(111,267,'LOCAL OPERATIONS + CLASSICAL MESSAGES',21,GOLD,m=True)
    txt(110,341,'Bell fidelity ≤ ½',52,MINT,True)
    txt(110,434,'Initially unentangled systems; no other coherent interaction.',24,WHITE)
    foot('A conditional discriminator. No signal of quantum spacetime measured here.')
 if i==4:
    card(74,231,541,'FUCHS ET AL.  /  CONSTANT SPEED','0.04c','Example mass: 2.37 Jupiter masses')
    card(665,231,541,'MISSING DYNAMICS','No acceleration shown','Positive energy is not a thrust mechanism')
    card(74,380,541,'IDEAL PHOTON REFLECTION','8.24 × 10⁴² J','Gross incident energy')
    card(665,380,541,'IDEAL EQUAL-MASS RECOIL','6.46 × 10⁴¹ J','Total final kinetic energy')
    foot('Different quantities under different assumptions. Not engineering budgets.')
 if i==5:
    r(74,236,1132,277);txt(107,262,'20 m OPTICAL PATH',18,GOLD,m=True)
    for j,k in enumerate(['Vacuum','Optical medium  •  n = 100/99']):
        y=337+j*91;txt(107,y-27,k,21,WHITE,True)
        line((110,y+10),(872,y+10),LINE,w=7)
        dot(110+762*(0.12+0.76*min(1,t/4))*[1,.97][j],y+10)
    txt(918,337,'+0.674 ns',41,MINT,True)
    txt(921,404,'extra light travel time',20,MUTED)
    foot('An optical analogue, not a gravitational field or propulsion system.')
 for j in range(6):
    x=74+j*191
    d.rectangle((x,631,x+177,635),fill=LINE)
    if j<=i:d.rectangle((x,631,x+round(177*(1 if j<i else max(.01,t/dur))),635),fill=MINT)
 txt(74,659,notes[i],16,MUTED)
 return im


def build():
 with tempfile.TemporaryDirectory(prefix='rattle-render-') as td:
  p=Path(td); cues=[]; sections=[]; parts=[]; frame=0; sr=16000
  wav=p/'narration.wav'
  with wave.open(str(wav),'wb') as out:
   out.setparams((1,2,sr,0,'NONE','not compressed'))
   for i,(_,_,script) in enumerate(scenes):
    start=out.tell()
    out.writeframes(b'\0\0'*int(sr*.38))
    for j, line in enumerate(script):
     cap=captions.get(line,line)
     speech=line
     fn=p/'line.txt';fn.write_text(speech); clip=p/'line.wav'
     run(['ffmpeg','-loglevel','error','-y','-f','lavfi','-i',f'flite=voice=awb:textfile={fn}','-af','atempo=1.02','-c:a','pcm_s16le',str(clip)])
     cue_start=out.tell()/sr
     with wave.open(str(clip),'rb') as v:
      assert v.getframerate()==sr
      out.writeframes(v.readframes(v.getnframes()))
     cue_end=out.tell()/sr
     lines=textwrap.wrap(cap,55,break_long_words=False,break_on_hyphens=False)
     chunks=['\n'.join(lines[k:k+2]) for k in range(0,len(lines),2)]
     denom=sum(map(len,chunks))
     at=cue_start
     for chunk in chunks:
      nxt=at+(cue_end-cue_start)*len(chunk)/denom
      cues.append((at,nxt,chunk))
      at=nxt
     out.writeframes(b'\0\0'*int(sr*.15))
    out.writeframes(b'\0\0'*int(sr*.68))
    end=math.ceil(out.tell()*FPS/sr)
    sections.append((i,frame,end))
    frame=end
  duration=frame/FPS
  print('Runtime',duration,sections,flush=True)
  assert 100 <= duration <= 150
  args=['ffmpeg','-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate',str(FPS),'-i','-','-i',str(wav),'-af','highpass=f=80,loudnorm=I=-19:LRA=7:TP=-4,apad','-t',str(duration),'-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-b:a','96k','-ar','48000','-movflags','+faststart','gravity-video.mp4']
  proc=s.Popen(args,stdin=s.PIPE)
  for i,start,end in sections:
    print('Rendering scene',i+1,flush=True)
    for f in range(start,end): proc.stdin.write(render(i,(f-start)/FPS,(end-start)/FPS).tobytes())
  proc.stdin.close(); assert proc.wait()==0
  with open('gravity-video.vtt','w') as v:
    print('WEBVTT\n',file=v)
    for a,b,c in cues:print(f'{ts(a)} --> {ts(b)}\n{c}\n',file=v)
  Path('transcript.txt').write_text('\n\n'.join(k+'  '+title+'\n'+' '.join(captions.get(line,line) for line in script) for k,title,script in scenes)+'\n')
  Path('scenes.json').write_text(json.dumps([{'scene':i+1,'start_seconds':start/FPS,'end_seconds':end/FPS} for i,start,end in sections],indent=2)+'\n')
  assert Path('gravity-video.mp4').stat().st_size < 19*1024**2
if __name__=='__main__':build()
