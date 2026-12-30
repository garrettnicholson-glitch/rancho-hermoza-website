# Cuts a bare right hand out of the CC0 MakeHuman base body. usage: python hand.py <makehuman data dir> <skin png> <out dir>
# Output: hand.npz in metres, wrist at 0, fingers +y, back of hand +z, thumb on -x. Skin: 1.1.1 "middleage_lightskinned_male".
import sys,json,shutil,numpy as np
d,skin,out=sys.argv[1:4];v=[];vt=[];F=[];FT=[];grp='';J={}
for l in open(d+'/3dobjs/base.obj'):
    p=l.split()
    if not p:continue
    if p[0]=='v':v.append([float(x) for x in p[1:4]])
    elif p[0]=='vt':vt.append([float(x) for x in p[1:3]])
    elif p[0]=='g':grp=p[1]
    elif p[0]=='f':
        q=[x.split('/') for x in p[1:]];i=[int(x[0])-1 for x in q]
        if grp.startswith('joint-'):J.setdefault(grp,set()).update(i)
        elif grp=='body':F.append(i);FT.append([int(x[1])-1 for x in q])
v=np.array(v);vt=np.array(vt)
T=d+'/targets/'
for f,k in(('macrodetails/universal-male-young-maxmuscle-averageweight',.35),('macrodetails/universal-male-old-maxmuscle-averageweight',.65),('macrodetails/caucasian-male-young',.35),('macrodetails/caucasian-male-old',.65),('armslegs/r-hand-fingers-diameter-incr',.55),('armslegs/r-lowerarm-muscle-incr',.4)):
    for l in open(T+f+'.target'):
        p=l.split()
        if len(p)==4 and p[0]!='#':v[int(p[0])]+=k*np.array([float(x) for x in p[1:]])
W=json.load(open(d+'/rigs/default_weights.mhw'))['weights'];sk=json.load(open(d+'/rigs/default.mhskel'));B=sk['bones'];jp=lambda n:v[sk['joints'][n]].mean(0)
names=['lowerarm02.R','wrist.R']+[f'metacarpal{i}.R' for i in(1,2,3,4)]+[f'finger{f}-{k}.R' for f in range(1,6) for k in(1,2,3)]
w=np.zeros((len(v),len(names)))
for i,n in enumerate(names):
    for a,b in W.get(n,[]):w[int(a),i]=b
use=w.sum(1)>.5;f=np.array(F);ft=np.array(FT);m=use[f].all(1);f=f[m];ft=ft[m];ids=np.unique(f);re=np.full(len(v),-1);re[ids]=np.arange(len(ids))
head=np.array([jp(B[n]['head']) for n in names]);tail=np.array([jp(B[n]['tail']) for n in names]);k=names.index
o=head[1];y=head[k('finger3-1.R')]-o;y/=np.linalg.norm(y);a=head[k('finger2-1.R')]-head[k('finger5-1.R')];a-=y*a.dot(y);x=-a/np.linalg.norm(a);z=np.cross(x,y);R=np.stack([x,y,z])
to=lambda p:(p-o)@R.T*.1
q=w[ids];q/=q.sum(1,keepdims=True)
np.savez(out+'/hand.npz',v=to(v[ids]),f=re[f],uv=vt[ft],w=q,head=to(head),tail=to(tail),names=names);shutil.copy(skin,out+'/skin.png')
print(len(ids),len(f),to(v[ids]).min(0),to(v[ids]).max(0));print({n:np.round(to(h),3).tolist() for n,h in zip(names,head)})
