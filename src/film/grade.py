# EXR -> finished frame: haze, glow, film look. usage: python grade.py <dir> <outdir> [wide|tall]
import numpy as np,sys,glob,os,json,OpenEXR
from PIL import Image
from concurrent.futures import ProcessPoolExecutor as PX
import scipy.ndimage as nd
def load(fn):
    with OpenEXR.File(fn,separate_channels=True) as f:
        ch=f.channels();rgb=np.stack([np.asarray(ch[c].pixels,np.float32) for c in 'RGB'],-1)
        m=next((k for k in ch if 'Mist' in k),None);return rgb,(np.asarray(ch[m].pixels,np.float32) if m else None)
def tone(x): # filmic curve with soft shoulder
    a,b,c,d,e=2.51,.03,2.43,.59,.14;return np.clip(x*(a*x+b)/(x*(c*x+d)+e),0,1)
def one(a):
    fn,out,exp,fog=a;rgb,m=load(fn);h,w=rgb.shape[:2];j=json.load(open(fn[:-4]+'.json'));sx,sy,sz=j['sun'];yy,xx=np.mgrid[0:h,0:w]
    f=j['lens']/24*h;cx=w/2-j['sx']*max(w,h);cy=h/2+j['sy']*max(w,h);vx,vy=(xx-cx)/f,-(yy-cy)/f;cosv=np.clip((vx*sx+vy*sy-sz)/np.sqrt(vx*vx+vy*vy+1)/np.sqrt(sx*sx+sy*sy+sz*sz),0,1);rgb=rgb+np.array([1.0,.62,.30])*(.05*cosv**8+.10*cosv**50)[...,None]
    rgb=rgb*exp;q=np.minimum(rgb,12);b=np.maximum(q-1.1,0);s=h/720
    bl=sum(nd.gaussian_filter(b,(r*s,r*s,0))*g for r,g in((3,.10),(12,.08),(45,.07)));rgb=rgb+bl
    rgb=rgb*(1+.8*np.exp(-rgb.mean(-1,keepdims=True)/.10));x=tone(rgb*.82);x=np.where(x<=.0031308,x*12.92,1.055*np.maximum(x,1e-6)**(1/2.4)-.055)
    l=x.mean(-1,keepdims=True);x=l+(x-l)*1.10;x=x+np.array([.012,.004,-.012])*(l-.35)*1.2;x=np.clip(x,0,1);x=x*x*(3-2*x)*.22+x*.78
    r=np.hypot((xx-w/2)/w,(yy-h/2)/h)[...,None];x=x*(1-.34*np.clip(r-.28,0,1)**1.4*1.6)
    x=x+nd.gaussian_filter(x-nd.gaussian_filter(x,(1.1,1.1,0)),0)*.45
    x=x+np.random.RandomState(int(os.path.basename(fn)[:4])).normal(0,.008,(h,w,1));Image.fromarray((np.clip(x,0,1)*255+.5).astype(np.uint8)).save(f'{out}/{os.path.basename(fn)[:4]}.png')
if __name__=='__main__':
    d,o=sys.argv[1:3];exp=float(sys.argv[3]) if len(sys.argv)>3 else 1;fog=float(sys.argv[4]) if len(sys.argv)>4 else 2.2;os.makedirs(o,exist_ok=True)
    fs=[f for f in sorted(glob.glob(d+'/[0-9]*.exr')) if os.path.exists(f[:-4]+'.json')]
    with PX(4) as p:list(p.map(one,[(f,o,exp,fog) for f in fs]))
