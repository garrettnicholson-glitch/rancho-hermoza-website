# Works out how every part of the picture moves between neighbouring frames, for the player. usage: python flow.py <site>/film
# Needs opencv. Writes <kind>.flow (gzip, small maps) and adds the scales to film.json.
import cv2,sys,os,json,gzip,numpy as np
from concurrent.futures import ProcessPoolExecutor as PX
def warp(im,x,y):return cv2.remap(im,x.astype(np.float32),y.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
def flow(a,b,xx,yy): # whole-picture move first, then the details
    cv2.setNumThreads(1);h,w=a.shape;H=np.eye(3);cands=[]
    o=cv2.ORB_create(3000,fastThreshold=8);ka,da=o.detectAndCompute(a,None);kb,db=o.detectAndCompute(b,None)
    if da is not None and db is not None:
        m=[p[0] for p in cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(da,db,k=2) if len(p)==2 and p[0].distance<.78*p[1].distance]
        if len(m)>40:
            G,i=cv2.findHomography(np.float32([ka[q.queryIdx].pt for q in m]),np.float32([kb[q.trainIdx].pt for q in m]),cv2.RANSAC,6)
            if G is not None and i.sum()>30:cands.append(G)
    best=None
    for G in[H]+cands:
        d=G[2,0]*xx+G[2,1]*yy+G[2,2];gx=(G[0,0]*xx+G[0,1]*yy+G[0,2])/d;gy=(G[1,0]*xx+G[1,1]*yy+G[1,2])/d
        if np.abs(gx-xx).max()>w*.6:continue
        D=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM);D.setFinestScale(1);D.setUseSpatialPropagation(True)
        f=D.calc(a,warp(b,gx,gy),None);X=xx+f[...,0];Y=yy+f[...,1];d=G[2,0]*X+G[2,1]*Y+G[2,2];F=np.stack([(G[0,0]*X+G[0,1]*Y+G[0,2])/d-xx,(G[1,0]*X+G[1,1]*Y+G[1,2])/d-yy],-1).astype(np.float32)
        e=cv2.GaussianBlur(np.abs(warp(b,xx+F[...,0],yy+F[...,1]).astype(np.float32)-a),(0,0),9)
        if best is None:best=(F,e)
        else:
            k=cv2.GaussianBlur((e<best[1]).astype(np.float32),(0,0),6)[...,None];best=(best[0]*(1-k)+F*k,np.minimum(e,best[1]))
    return best[0]
def pair(q):
    d,i,mw,mh=q;A,B=(cv2.imread(f'{d}/{j:03d}.webp') for j in(i,i+1));h,w=A.shape[:2];s=576/max(h,w)
    a,b=(cv2.createCLAHE(2,(8,8)).apply(cv2.resize(cv2.cvtColor(z,cv2.COLOR_BGR2GRAY),None,fx=s,fy=s,interpolation=cv2.INTER_AREA)) for z in(A,B))
    yy,xx=np.mgrid[0:a.shape[0],0:a.shape[1]].astype(np.float32);F=flow(a,b,xx,yy);G=flow(b,a,xx,yy)
    M1=F.copy();M2=-G # motion as seen at the halfway point
    for _ in range(4):M1=np.dstack([warp(F[...,c],xx-M1[...,0]/2,yy-M1[...,1]/2) for c in(0,1)]);M2=np.dstack([warp(-G[...,c],xx+M2[...,0]/2,yy+M2[...,1]/2) for c in(0,1)])
    err=lambda M:cv2.GaussianBlur(np.abs(warp(a,xx-M[...,0]/2,yy-M[...,1]/2).astype(np.float32)-warp(b,xx+M[...,0]/2,yy+M[...,1]/2)),(0,0),4)
    k=cv2.GaussianBlur((err(M2)<err(M1)).astype(np.float32),(0,0),2)[...,None];M=M1*(1-k)+M2*k
    # where the two pictures still disagree (something came into view), follow the calm motion around it instead of smearing
    e=err(M);g=np.exp(-e/7)+1e-4;S=np.dstack([cv2.GaussianBlur(M[...,c]*g,(0,0),a.shape[1]/14)/cv2.GaussianBlur(g,(0,0),a.shape[1]/14) for c in(0,1)]);q=np.clip((cv2.GaussianBlur(e,(0,0),4)-16)/16,0,1);q=cv2.GaussianBlur((q*q*(3-2*q)).astype(np.float32),(0,0),5)[...,None];M=M*(1-q)+S*q
    M=np.dstack([cv2.medianBlur(M[...,c].astype(np.float32),5) for c in(0,1)]);M=cv2.resize(M,(mw,mh),interpolation=cv2.INTER_AREA)/s
    fade=np.abs(a.astype(np.float32)-b).mean();sc=max(.02,float(np.percentile(np.abs(M),99.7))/127);u=np.clip(np.round(M/sc)+128,1,255).astype(np.uint8)
    full=cv2.resize((u.astype(np.float32)-128)*sc*s,(a.shape[1],a.shape[0]))
    return u,round(sc,4),float(err(full).mean()),float(fade),float(np.median(np.hypot(M[...,0],M[...,1])))
if __name__=='__main__':
    R=sys.argv[1];J=json.load(open(R+'/film.json'));J['flow']={}
    for k,(mw,mh) in dict(wide=(144,81),tall=(81,144)).items():
        n=J['frames'];z=[(f'{R}/{k}',i,mw,mh) for i in range(n-1)]
        with PX(4) as p:r=list(p.map(pair,z,chunksize=4))
        d=np.stack([x[0] for x in r]).astype(np.int16);e=d.copy();e[:,:,1:]-=d[:,:,:-1];open(f'{R}/{k}.flow','wb').write(gzip.compress((e&255).astype(np.uint8).tobytes(),9,mtime=0));J['flow'][k]=dict(w=mw,h=mh,k=[x[1] for x in r])
        print(k,os.path.getsize(f'{R}/{k}.flow')//1024,'KB');print(' '.join(f'{i}:{x[4]:.0f}px/{x[2]:.0f}/{x[3]:.0f}' for i,x in enumerate(r)))
    import hashlib,glob;q=hashlib.md5();[q.update(open(z,'rb').read()) for z in sorted(glob.glob(R+'/*/*.webp')+glob.glob(R+'/*.flow'))];J['v']=q.hexdigest()[:8] # new film, new addresses: no mixing with an old copy
    json.dump(J,open(R+'/film.json','w'),separators=(',',':'))
