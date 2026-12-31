# Graded frames -> film/<wide|tall>/NNN.webp + film.json. Fades the treetops into mist and out over Niagara.
# usage: python pack.py <wide climb png dir> <wide climb exr dir> <wide niagara png> <wide niagara exr> <tall x4> <site>/film
import sys,glob,json,os,numpy as np
from PIL import Image
import scipy.ndimage as nd
from concurrent.futures import ThreadPoolExecutor
a=sys.argv[1:];site=a[8];FI=9;SHARE=float(os.environ.get('SHARE',.74));OUT=dict(wide=(1920,1080),tall=(810,1440)) # the climb's share of the scroll
def cloud(h,w,seed):
    r=np.random.RandomState(seed);o=np.zeros((h,w))
    for k,g in((220,1),(90,.6),(36,.35),(14,.16)):n=nd.gaussian_filter(r.normal(0,1,(h,w)),(k*h/720*.6,k*h/720),mode='wrap');o+=n/n.std()*g
    o-=o.min();return o/o.max()
def dissolve(im,k,c,lift): # k 0..1 how much mist
    if k<=0:return im
    h,w=c.shape;yy=np.linspace(0,1,h)[:,None];m=np.clip((k*2.1-1+(np.roll(c,int(lift*h),0)-.5)*1.5+(yy-.5)*.35*(1-k)),0,1);m=m*m*(3-2*m);m=np.maximum(m,np.clip(k*2.2-1.2,0,1))[...,None]
    fog=np.array([250,238,220])*(.93+.07*np.roll(c,int(lift*h*1.4),0)[...,None]);return im*(1-m)+fog*m
F=dict(towns={},cuts=[]);
for q,kind in enumerate(('wide','tall')):
    cp,ce,np_,ne=a[q*4:q*4+4];A=sorted(glob.glob(cp+'/*.png'));B=sorted(glob.glob(np_+'/*.png'));os.makedirs(f'{site}/{kind}',exist_ok=True);[os.remove(z) for z in glob.glob(f'{site}/{kind}/*.webp')];n=0;h,w=np.asarray(Image.open(A[0])).shape[:2];c=cloud(h,w,3);C=[json.load(open(f'{ce}/{os.path.basename(f)[:4]}.json')) for f in A];Q=[x['p'] for x in C]
    def one(z):
        i,f=z;x=np.asarray(Image.open(f).convert('RGB'),float);j=i-len(A);k=max(0,(Q[i]-.905)/.095) if j<0 else max(0,1-j/FI);x=dissolve(x,k,c,.25*((Q[i]-1)/.095 if j<0 else j/FI))
        Image.fromarray(np.clip(x,0,255).astype(np.uint8)).resize(OUT[kind],Image.LANCZOS).save(f'{site}/{kind}/{i:03d}.webp',quality=int(os.environ.get('Q',42)),method=6)
    with ThreadPoolExecutor(4) as ex:list(ex.map(one,enumerate(A+B)))
    J=[json.load(open(f'{ne}/{os.path.basename(f)[:4]}.json'))['towns'] for f in B];F['towns'][kind]={t:[d[t] or [-1,-1] for d in J] for t in J[0] if t[0]!='_'}
    if q==0:
        F['frames']=len(A)+len(B);F['aerial']=len(A);z=[x['z'] for x in C];F['p']=Q;F['feet']=[max(0,round((v-1.7)*3.28)) for v in z]+[0]*len(B)
at=lambda q:round(float(np.interp(q,F['p'],np.arange(F['aerial'])))/F['aerial']*SHARE,4) # moment in the climb -> scroll position
F['s']=SHARE;F['cuts']=[[at(.445),at(.50),at(.62)],[at(.645),at(.69),at(.775)]];F['pins']=round(SHARE+(1-SHARE)*.52,4)
json.dump(F,open(site+'/film.json','w'),separators=(',',':'));print({k:v for k,v in F.items() if k not in('towns','feet','p')},sum(os.path.getsize(p) for p in glob.glob(site+'/wide/*'))//1024,'KB wide',sum(os.path.getsize(p) for p in glob.glob(site+'/tall/*'))//1024,'KB tall')
