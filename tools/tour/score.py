"""Original study for electric piano, muted strings and brushes. All voices are synthesized locally."""
from pathlib import Path
import numpy as np, math, wave, sys, json
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io import wavfile
walk='--walk' in sys.argv
from walk_paths import W
OUT=W if walk else Path(__file__).resolve().parents[2]/'work'/'tour'
OUT.mkdir(parents=True,exist_ok=True)
sr=48000
duration=36 if walk else 29
n=sr*duration
t_all=np.arange(n)/sr
beat=duration/(48 if walk else 40)
rng=np.random.default_rng(436)
pi=np.pi
tau=2*pi
music=np.zeros((n,2));room=np.zeros((n,2))
def secs(d):return np.arange(int(d*sr))/sr
def ph(m):return 440*2**((m-69)/12)
def envelope(t,a,r):
    return (1-np.exp(-3.4*t/a))*np.exp(-t/r)
def band(x,f1,f2):
    return sosfilt(butter(2,[f1,f2],fs=sr,btype='band',output='sos'),x)
def noise(t,f1,f2):return band(rng.standard_normal(len(t)),f1,f2)
def place(bus,start,x,level,pan=0):
    i=round(sr*start);m=min(len(x),n-i)
    if m<=0:return
    if i<0:x=x[-i:];m+=i;i=0
    bus[i:i+m]+=x[:m,None]*level*np.array([np.sqrt(.5-.5*pan),np.sqrt(.5+.5*pan)])
def key(at,m,length,vol=1,lead=False):
    # A softly struck tine with a damped hammer, detuned pair and modulated pickup.
    f=ph(m);dur=beat*length
    t=secs(dur+1.75);damp=np.maximum(0,t-dur)
    x=0*t
    for c,v in [(-.0009,.39),(.00052,.45),(.00112,.16)]:
        w=tau*f*((1+c)*t+.000064*(1-np.exp(-t*33)))+.005*np.sin(tau*5.2*t)
        x+=v*(np.sin(w+.31*np.sin(2*w+.33)*np.exp(-t*8))*np.exp(-t*.64)+
          .208*np.sin(2*w+.43)*np.exp(-t*1.58)+.082*np.sin(3.006*w)*np.exp(-t*2.48)+
          .072*np.sin(5.039*w-.34)*np.exp(-t*5.47)+.026*np.sin(7.13*w)*np.exp(-t*7.55))
    x*= (1-np.exp(-t*(160 if lead else 100)))*np.exp(-5*damp)
    x*=.963+.04*np.sin(tau*4.85*(at+t))
    x+=.038*noise(t,410,2180)*envelope(t,.003,.027)
    x+=.046*np.sin(tau*t*208)*envelope(t,.004,.022)
    pan=np.clip(-.16+(m-60)*.012,-.42,.38)
    place(music,at,x,vol*.075,pan)
def pluck(at,m,gain,pan):
    f=ph(m);t=secs(1.34);w=tau*f*t+.031*(1-np.exp(-t*35))
    p=.178+.026*rng.random()
    sound=sum(np.sin(w*j*np.sqrt(1+j*j*.00006)+.72)*np.sin(pi*j*p)*np.sin(j*1.145)*
              np.exp(-t*(2.98+.4*j+j*j*.03))/(j**1.14) for j in range(1,13))
    sound=sound*(1-np.exp(-640*t))*np.exp(-np.maximum(t-.82,0)*11)
    sound+=.062*noise(t,380,6900)*envelope(t,.0015,.022)
    place(music,at,sound,gain*.036,pan)
def bass(at,m,length,level=.9):
    t=secs(length*beat+.85);w=tau*ph(m)*(t+.00047*(1-np.exp(-30*t)))
    x=(np.sin(w)+.37*np.sin(2.005*w)*np.exp(-2*t)+.16*np.sin(3*w-.47)*np.exp(-3*t)) *envelope(t,.058,.83)*np.exp(-np.maximum(t-length*beat,0)*8)
    place(music,at,x,level*.09,-.04)
def beatnote(t0,wh,lv):
    z=secs(.46)
    if wh=='kick':
        x=np.sin(tau*(56*z+1.57*(1-np.exp(-z*34))))*envelope(z,.015,.066)
        place(music,t0,x,lv*.109)
    if wh=='tap':
        x=noise(z,700,3490)*envelope(z,.004,.021)+.32*np.sin(tau*338*z)*envelope(z,.002,.027)+.17*np.sin(tau*741*z)*envelope(z,.003,.009)
        place(music,t0,x,lv*.068,.135)
    if wh=='brush':
        x=noise(z,4400,10900)*envelope(z,.016,.039)
        place(music,t0,x,lv*.013,-.224)
def start(t):return .104+beat*t
chords=[
 (38,[54,57,61,64],45),(37,[52,57,59,64],44),
 (35,[50,54,57,61],42),(33,[50,55,59,64],40),
 (31,[50,54,57,59],38),(37,[52,54,57,61],42),
 (35,[50,54,57,61],42),(40,[52,55,59,62],33),
 (33,[52,55,59,62],45),(38,[50,57,61,64,66],45)]
if walk:
    # Extend the lead-in to the final cadence through the garden threshold.
    chords[8:8]=[(31,[50,54,57,59],38),(35,[50,54,57,61],42)]
for b,(root,notes,fifth) in enumerate(chords):
    last=b==len(chords)-1
    bass(start(b*4),root,3.5 if last else 1.81,.86)
    if not last:bass(start(b*4+2.54),fifth,1.13,.57)
    for j,note in enumerate(notes):
        key(start(b*4)+j*.027+rng.uniform(-.008,.008),note,3.1 if last else 1.79,.48+rng.uniform(0,.14))
        if not last and b not in [2,6] and j>=1:
            key(start(b*4+2.51)+j*.012,note,1.12,.30+rng.uniform(0,.1))
    if 1<=b<len(chords)-1:
        for j,nb in enumerate([0,2,-1,1]):
            pluck(start(b*4+[.53,1.53,2.02,3.53][j])+rng.uniform(-.011,.01),notes[nb]+12,.50 if j!=1 else .8,.29)
    if 1<=b<len(chords)-1:
        for pos in [0,2.52]:beatnote(start(b*4+pos),'kick',.55 if pos==0 else .35)
        for pos in [1.02,3.025]:beatnote(start(b*4+pos),'tap',.53)
        for j in range(8):
            beatnote(start(b*4+j*.5+(j%2)*.037)+rng.uniform(-.008,.008),'brush',(.35 if not j%2 else .67)*rng.uniform(.73,1.12))
melody=[(.5,69,1.1),(1.83,73,.65),(2.6,76,1.26),(4.5,71,.71),(5.55,69,1.26),(7.53,64,.44),
 (8,66,1.24),(9.55,69,.48),(10.08,73,.82),(11.13,71,.55),(12.05,69,1.6),(14.57,64,1.15),
 (16.52,71,.93),(17.58,69,.34),(18.08,66,1.32),(20.55,64,.56),(21.6,69,1.22),(23.08,73,.7),
 (24.5,76,.76),(25.6,78,1.25),(27,76,.49),(27.54,73,.45),(28.06,71,1.25),(30.5,67,.61),
 (31.51,66,.48),(32.04,64,1.35),(33.54,62,.49),(34.61,61,.92),(36.05,62,1.32),(36.54,69,1.22),(37.04,76,1.93)]
if walk:
    melody=[e for e in melody if e[0]<32]+[
        (32.07,66,1.28),(33.56,69,.57),(34.59,71,1.21),
        (36.33,73,1.24),(37.56,76,.34),(38.10,73,.68),(39.06,71,.54)
    ]+[(at+8,m,le) for at,m,le in melody if at>=32]
for i,(pos,m,le) in enumerate(melody):key(start(pos)+rng.uniform(-.012,.012),m,le,.69+rng.uniform(-.10,.12),True)
def reverb(bus):
    z=secs(1.65)
    for ch in range(2):
        impulse=noise(z,155,7000)*np.exp(-5.35*z)*(1-np.exp(-42*z))
        impulse=impulse*.24/np.sqrt(np.dot(impulse,impulse))
        for dd,u in zip([.017,.023,.039,.063,.106,.147],[.073,-.046,.04,-.027,.022,.015]):
            impulse[int(sr*(dd+ch*.0023))]+=u
        bus[:,ch]+=fftconvolve(bus[:,ch],impulse)[:n]
reverb(music)
# A quiet domestic sound floor. Foliage and small birds rise as the camera moves outside.
def sigmoid(x):return 1/(1+np.exp(-x))
outside=sigmoid((t_all-15.83)*2.63)*sigmoid((25.55-t_all)*8)
if walk:outside=sigmoid((t_all-27.53)*1.87)
for ch in (0,1):
    t=t_all
    room[:,ch]+=noise(t,61,385)*.0042
    room[:,ch]+=(.085+outside)*(.58+.13*np.sin(2.45*t)+.11*np.cos(1.35*t+ch*.28))*(.0035*noise(t,490,2600)+.00123*noise(t,2810,8483))
def twitter(sec,start,end,k,pan):
    t=secs(k)
    freq=start+(end-start)*t/k+85*np.sin(28*t)+24*np.sin(tau*20*t)
    c=tau*np.cumsum(freq)/sr
    x=(np.sin(c)+.23*np.sin(2*c))*np.sin(pi*t/k)**2
    place(room,sec,x,.0029,pan)
birds=[(27.83,-.3),(29.79,.46),(32.67,-.38),(34.12,.31)] if walk else [(16.385,-.48),(18.785,.36),(22.20,-.40),(24.576,.36)]
for at,p in birds:
    r=rng.uniform(.84,1.09)
    twitter(at,2210*r,2930*r,.132,p);twitter(at+.191,2800*r,2053*r,.145,p)
    twitter(at+.471,1900*r,2281*r,.08,p)
def foley(start,amp,pan):
    z=secs(.16)
    x=(.43*np.sin(tau*121*z)+.16*np.sin(tau*343*z)+noise(z,400,2600))*envelope(z,.003,.021)
    place(room,start,x,amp,pan)
foley(.119,.023,.39);foley(.19,.014,.28)
if walk:
    data=np.asarray(json.loads((OUT/'path.json').read_text()))
    phase=data[:,7];pts=data[:,1:3];speed=np.linalg.norm(np.gradient(pts,axis=0),axis=1)*30
    footfalls=[]
    for i,a in enumerate(np.arange(2.69,phase[-1],np.pi)):
        v=np.interp(a,phase,speed)
        if v<.22:continue
        at=np.interp(a,phase,(data[:,0]-1)/30)
        z=secs(.35)
        wood=at>=28
        thud=noise(z,70,207)*.8+noise(z,594,1492)*.105
        if wood:thud+=.33*np.sin(tau*z*rng.uniform(118,151))*np.exp(-z*8)
        pan=(-1)**i*.142
        level=(.012+.036*v)*rng.uniform(.84,1.01)
        place(room,at-.043,thud*envelope(z,.025,.058),level,pan)
        place(room,at+.041,noise(z,910,3495)*envelope(z,.042,.046),level*.076,pan)
        footfalls.append(round(float(at),3))
    # Quiet hinge and a muted wooden stop at the end of the swing.
    z=secs(1.75)
    place(room,.038,noise(z,264,977)*np.sin(pi*z/1.75)**1.5,.0021,.45)
    foley(1.803,.014,.37)
    (OUT/'footfalls.json').write_text(json.dumps(footfalls))
else:
    for i,t0 in enumerate([.71,1.36,2.026,14.58,15.16,15.827,16.46,17.15,18.11,18.82]):
        z=secs(.34)
        place(room,t0,(noise(z,71,209)*.9+noise(z,638,1660)*.12)*envelope(z,.056,.061),.045,(-1)**i*.177)
reverb(room)
def write(name,data):
    wavfile.write(str(OUT/name),sr,(np.clip(data,-1.,1.)*32766.).astype('<i2'))
fade=np.sin(np.clip(t_all/.080,0,1)*pi/2)*np.sin(np.clip((duration-t_all)/1.04,0,1)*pi/2)
music=music*fade[:,None]
room=room*fade[:,None]
write('instrumental.wav',music)
write('ambience.wav',room*3.)
master=np.tanh((music+room)*3.12)*.91
write('mix.wav',master)
print('duration',duration,'pk dB',20*np.log10(abs(master).max()),'rms',20*np.log10(np.sqrt(np.mean(master**2))))

