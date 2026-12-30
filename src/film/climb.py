# Renders the climb. usage: python climb.py <wide|tall> <outdir> <frame,frame,... | a:b[:step]> [samples] [scale%]
import bpy,sys,math,os,random,time
import numpy as np
from mathutils import Vector as V,Matrix,Quaternion
from mathutils.noise import noise
A=os.environ.get('ASSETS','ph')+'/'
fmt,out,fr=sys.argv[1:4];spp=int(sys.argv[4]) if len(sys.argv)>4 else 24;pct=int(sys.argv[5]) if len(sys.argv)>5 else 100
FAST=os.environ.get('FAST');NF=96 # frames in this part
wide=fmt=='wide'
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene;C=S.collection;D=bpy.data
rnd=random.Random(7);rr=rnd.uniform
clamp=lambda x,a=0,b=1:min(b,max(a,x))
lin=lambda a,b,x:clamp((x-a)/(b-a))
def sm(a,b,x):x=lin(a,b,x);return x*x*(3-2*x)
UP=V((0,0,1))
def obj(name,mesh,parent=None,mats=()):
    o=D.objects.new(name,mesh);C.objects.link(o)
    if parent:o.parent=parent
    for m in mats:mesh.materials.append(m)
    return o
def mesh(name,v,f,uv=None,smooth=True):
    m=D.meshes.new(name);v=np.asarray(v,np.float32);f=np.asarray(f,np.int32)
    m.vertices.add(len(v));m.vertices.foreach_set('co',v.ravel());n=f.shape[1]
    m.loops.add(f.size);m.loops.foreach_set('vertex_index',f.ravel());m.polygons.add(len(f))
    m.polygons.foreach_set('loop_start',np.arange(0,f.size,n,dtype=np.int32))
    if uv is not None:m.uv_layers.new(name='UVMap').data.foreach_set('uv',np.asarray(uv,np.float32)[f.ravel()].ravel())
    m.polygons.foreach_set('use_smooth',np.full(len(f),smooth));m.update();m.validate();return m
def img(n,col=True):
    i=D.images.load(A+n,check_existing=True)
    if not col:i.colorspace_settings.name='Non-Color'
    return i
def mat(name,col=(.8,.8,.8),rough=.7,metal=0,d=None,n=None,r=None,scale=(1,1),ns=1,sat=1,val=1,hue=.5,coat=0,trans=0,fab=0,bump=None,bs=.01):
    m=D.materials.new(name);m.use_nodes=True;t=m.node_tree;b=t.nodes['Principled BSDF'];L=t.links.new
    b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    b.inputs['Coat Weight'].default_value=coat;b.inputs['Transmission Weight'].default_value=trans;b.inputs['Sheen Weight'].default_value=fab
    if d or n or r or bump:
        tc=t.nodes.new('ShaderNodeTexCoord');mp=t.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(*scale,1);L(tc.outputs['UV'],mp.inputs[0])
        def tx(f,c):
            x=t.nodes.new('ShaderNodeTexImage');x.image=f if not isinstance(f,str) else img(f,c);L(mp.outputs[0],x.inputs[0]);return x.outputs[0]
        if d:
            h=t.nodes.new('ShaderNodeHueSaturation');h.inputs['Saturation'].default_value=sat;h.inputs['Value'].default_value=val;h.inputs['Hue'].default_value=hue;L(tx(d,True),h.inputs['Color']);L(h.outputs[0],b.inputs['Base Color'])
        if n:
            q=t.nodes.new('ShaderNodeNormalMap');q.inputs['Strength'].default_value=ns;L(tx(n,False),q.inputs['Color']);L(q.outputs[0],b.inputs['Normal'])
        if r:L(tx(r,False),b.inputs['Roughness'])
        if bump:
            q=t.nodes.new('ShaderNodeBump');q.inputs['Distance'].default_value=bs;L(tx(bump,False),q.inputs['Height']);L(q.outputs[0],b.inputs['Normal'])
    return m
def canvas(name,a,col=True): # numpy h,w,3 in display values
    h,w=a.shape[:2];i=D.images.new(name,w,h,alpha=False);p=np.ones((h,w,4),np.float32);p[...,:3]=a if a.ndim==3 else a[...,None];i.pixels.foreach_set(p.ravel());
    if not col:i.colorspace_settings.name='Non-Color'
    i.pack();return i
bark=mat('bark',d='tx/bark_brown_02_d.jpg',n='tx/bark_brown_02_n.jpg',r='tx/bark_brown_02_r.jpg',ns=1.1,sat=.95,val=1.25)

# ---------- tubes ----------
class Tubes:
    def __init__(s):s.v=[];s.f=[];s.u=[];s.n=0
    def add(s,pts,rad,sides,tile=1.3):
        pts=np.array(pts,float);k=len(pts);t=np.gradient(pts,axis=0);t/=np.linalg.norm(t,axis=1)[:,None]+1e-9
        a=np.cross(t[0],[.3,.95,.1]);a/=np.linalg.norm(a);run=rr(0,1);h=np.linspace(0,2*np.pi,sides+1);reps=max(1,round(2*math.pi*rad[0]/tile))if rad[0]>.1 else .5
        V_=[];U=[]
        for i in range(k):
            a=a-t[i]*a.dot(t[i]);a/=np.linalg.norm(a);b=np.cross(t[i],a)
            if i:run+=np.linalg.norm(pts[i]-pts[i-1])/tile
            V_.append(pts[i]+rad[i]*(np.cos(h)[:,None]*a+np.sin(h)[:,None]*b));U.append(np.stack([h/(2*np.pi)*reps,np.full(sides+1,run)],1))
        g=np.arange((k-1)*(sides+1)).reshape(k-1,sides+1)[:,:-1].ravel()+s.n;w=sides+1
        s.v.append(np.concatenate(V_));s.u.append(np.concatenate(U));s.f.append(np.stack([g,g+1,g+w+1,g+w],1));s.n+=k*w
    def mesh(s,name):return mesh(name,np.concatenate(s.v),np.concatenate(s.f),np.concatenate(s.u))
H=img('tx/bark_brown_02_h.jpg',False);hw,hh=H.size;hp=np.empty(hw*hh*4,np.float32);H.pixels.foreach_get(hp);hp=hp.reshape(hh,hw,4)[...,0];hp=(hp-hp.mean())/hp.std()
def bh(u,v):
    x=(u%1)*hw;y=(v%1)*hh;x0=x.astype(int)%hw;y0=y.astype(int)%hh;return hp[y0,x0]
# ---------- leaves: scanned twigs, instanced on tiny faces ----------
def lib(n,names):
    with D.libraries.load(A+f'{n}/{n}.blend') as (a,b):b.objects=[x for x in names]
    r=list(b.objects)
    for o in r:
        o.location=(0,0,0)
        for m in o.data.materials:
            if m and m.node_tree:m.use_backface_culling=False
    return r
def recolor(o,hue,sat,val,tr=0):
    for m in o.data.materials:
        t=m.node_tree;b=next((x for x in t.nodes if x.type=='BSDF_PRINCIPLED'),None);gp=next((x for x in t.nodes if x.type=='GROUP' and x.inputs.get('Alpha')),None)
        if gp and not m.get('rc'):
            m['rc']=1
            for q in gp.inputs:
                if q.type=='RGBA' and q.links and q.links[0].from_node.type=='TEX_IMAGE' and q.name not in('Alpha','Normal','Roughness'):
                    h=t.nodes.new('ShaderNodeHueSaturation');h.inputs[0].default_value=hue;h.inputs[1].default_value=sat;h.inputs[2].default_value=val;t.links.new(q.links[0].from_socket,h.inputs['Color']);t.links.new(h.outputs[0],q);print('recolor',m.name,q.name)
        if not b or m.get('rc'):continue
        m['rc']=1
        if b.inputs['Base Color'].links:
            s=b.inputs['Base Color'].links[0].from_socket;h=t.nodes.new('ShaderNodeHueSaturation');h.inputs[0].default_value=hue;h.inputs[1].default_value=sat;h.inputs[2].default_value=val
            t.links.new(s,h.inputs['Color']);oi=t.nodes.new('ShaderNodeObjectInfo');mr=t.nodes.new('ShaderNodeMapRange');mr.inputs[3].default_value=val*.72;mr.inputs[4].default_value=val*1.25;t.links.new(oi.outputs['Random'],mr.inputs[0]);t.links.new(mr.outputs[0],h.inputs[2]);t.links.new(h.outputs[0],b.inputs['Base Color'])
            if tr:
                tl=t.nodes.new('ShaderNodeBsdfTranslucent');h2=t.nodes.new('ShaderNodeHueSaturation');h2.inputs[0].default_value=hue-.015;h2.inputs[1].default_value=sat*1.25;h2.inputs[2].default_value=val*2.2;t.links.new(s,h2.inputs['Color']);t.links.new(h2.outputs[0],tl.inputs[0])
                mx=t.nodes.new('ShaderNodeMixShader');mx.inputs[0].default_value=tr;ou=next(x for x in t.nodes if x.type=='OUTPUT_MATERIAL' and x.is_active_output);t.links.new(b.outputs[0],mx.inputs[1]);t.links.new(tl.outputs[0],mx.inputs[2])
                t.links.new(mx.outputs[0],ou.inputs['Surface'])
def scatter(name,src,M,parent=None): # M: list of (pos, x axis, normal, size); each gets one source object
    if not len(M):return
    g=[[] for _ in src]
    for i,m in enumerate(M):g[i%len(src)].append(m)
    for s,(o,ms) in enumerate(zip(src,g)):
        if not ms:continue
        p=np.array([m[0] for m in ms],float);x=np.array([m[1] for m in ms],float);n=np.array([m[2] for m in ms],float);z=np.array([m[3] for m in ms],float)[:,None]
        n/=np.linalg.norm(n,axis=1)[:,None];x=x-n*(x*n).sum(1)[:,None];x/=np.linalg.norm(x,axis=1)[:,None];y=np.cross(n,x);h=z/2
        v=np.stack([p-x*h-y*h,p+x*h-y*h,p+x*h+y*h,p-x*h+y*h],1).reshape(-1,3);f=np.arange(len(v)).reshape(-1,4)
        e=obj(f'{name}{s}',mesh(f'{name}{s}',v,f),parent);e.instance_type='FACES';e.use_instance_faces_scale=True;e.show_instancer_for_render=False
        c=D.objects.new(o.name+name,o.data);C.objects.link(c);c.parent=e;c.matrix_parent_inverse=Matrix();c.location=(0,0,0)
twigs=lib('shrub_04',['shrub_04_a_LOD0','shrub_04_b_LOD0','shrub_04_c_LOD0','shrub_04_d_LOD0'])
for t in twigs:recolor(t,.505,1.08,1.2)
def rv(a=1):return V((rr(-1,1),rr(-1,1),rr(-1,1)))*a
def grow(T,L,p,d,ln,r,dep,c):
    n=7 if dep>1 else 4;p=V(p);dd=V(d).normalized();pts=[p.copy()];rad=[r]
    for k in range(1,n+1):
        dd=(dd+rv(c['bend'])+V((0,0,c['lift']))).normalized();pts.append(pts[-1]+dd*(ln/n));rad.append(r*(1-.6*k/n))
    T.add(pts,rad,14 if dep>2 else 8 if dep>1 else 5)
    if dep<=1:
        for k in range(c['leaves'] if dep==0 else c['leaves']//2):
            t=rr(.2,1)*n;j=min(n-1,int(t));a=pts[j].lerp(pts[j+1],t-j);o=(dd*.8+rv(.9)+V((0,0,.25))).normalized();L.append((a,rv(),o,rr(.8,1.35)*c['size']))
        L.append((pts[-1],rv(),(dd+rv(.3)+V((0,0,.2))),c['size']))
    if dep>0:
        m=c['kids'][dep]
        for k in range(m):
            last=k==m-1;t=n if last else max(1,round(rr(c['from'],1)*n));s=V((rr(-1,1),rr(-1,1),rr(-.4,.75))).normalized()
            grow(T,L,pts[t],dd*(1.2 if last else .6)+s*.85,ln*rr(.5,.72),rad[t]*rr(.62,.88),dep-1,c)
# ---------- ring faces ----------
N=1024;yy,xx=np.mgrid[0:N,0:N]/N*2-1;ang=np.arctan2(yy,xx);R0=np.hypot(xx,yy)
R1=R0*(1+.035*np.sin(ang*3+1)+.02*np.sin(ang*5)+.012*np.sin(ang*11+R0*6));rs=np.random.RandomState(3);wob=np.interp(R1.ravel()*60,np.arange(90),np.cumsum(rs.uniform(.5,1.5,90))).reshape(N,N)
g=.5+.5*np.sin(wob*2*np.pi);g=g**2;fine=rs.normal(0,.035,(N,N));fine=(fine+np.roll(fine,1,1)+np.roll(fine,2,1)+np.roll(fine,3,1))/2
col=np.array([.80,.62,.40])*(1-.0*g[...,None])-g[...,None]*np.array([.13,.16,.15])+fine[...,None]
heart=np.clip((.55-R1)*4,0,1)[...,None];col=col*(1-heart*.22*np.array([.6,1,1.4]));edge=np.clip((R1-.90)*18,0,1)[...,None];col=col*(1-edge)+edge*np.array([.23,.16,.11])
for a in(.4,2.1,3.9):
    w=np.abs(np.sin(ang-a))*R0;col*=(1-.5*np.clip(1-w*90,0,1)*(np.cos(ang-a)>0)*(R0<.7))[...,None]
ringI=canvas('ring',np.clip(col,0,1).astype(np.float32));ring=mat('ring',d=ringI,rough=.75,bump=ringI,bs=.004)
def disc(r,name,parent,loc,nrm):
    k=64;a=np.linspace(0,2*np.pi,k,endpoint=False);w=1+.04*np.sin(a*3)+.02*np.sin(a*7);v=np.vstack([[0,0,0],np.stack([np.cos(a)*w*r,np.sin(a)*w*r,0*a],1)]);u=v[:,:2]/(2.1*r)+.5
    f=np.array([[0,i+1,(i+1)%k+1] for i in range(k)]);o=obj(name,mesh(name,v,f,u,False),parent,[ring]);o.location=loc;o.rotation_mode='QUATERNION';o.rotation_quaternion=V((0,0,1)).rotation_difference(V(nrm));return o

# ---------- hero oak ----------
def trunk():
    TH=12.6;su,sv=900,2600;a=np.linspace(0,2*np.pi,su+1);z=np.linspace(-.1,TH,sv);AA,Z=np.meshgrid(a,z);r=.27+(.54-.27)*(1-Z/TH)**.9
    f=1+.04*np.sin(AA*3+Z*.45)+.025*np.sin(AA*7+Z*1.1)+np.where(Z<1.5,np.maximum(1.5-Z,0)**2.2*.32*(1+.6*np.sin(AA*5+1)),0)
    U=AA/(2*np.pi)*2;W=Z/1.55;d=bh(U,W);r=r*f+d*.0085
    x=r*np.cos(AA)+np.sin(Z*.35)*.05;y=r*np.sin(AA);i=np.arange((sv-1)*(su+1)).reshape(sv-1,su+1)[:,:-1].ravel();w=su+1
    obj('trunk',mesh('trunk',np.stack([x,y,Z],-1).reshape(-1,3),np.stack([i,i+1,i+w+1,i+w],1),np.stack([U,W],-1).reshape(-1,2)),None,[bark])
trunk()
T=Tubes();L=[];cc=dict(bend=.16,lift=.05,leaves=10,size=2.6,kids=[0,4,5,5,4]);cc['from']=.35
for z,d,ln,r,dep in[(12.4,(.1,.05,1),4.3,.24,3),(12.0,(-1,.4,.8),5,.18,3),(12.1,(1,.35,.9),5,.18,3),(11.6,(-.5,1,.5),4,.15,3),(11.3,(.6,1,.4),3.8,.14,3),(12.3,(.3,-.8,1.2),3.4,.13,2),(10.6,(.25,1,.35),3.2,.11,2),(10.9,(-.8,.8,.3),3,.1,2)]:grow(T,L,(0,0,z),d,ln,r,dep,cc)
obj('crown',T.mesh('crown'),None,[bark]);scatter('cl',twigs,L);print('crown twigs',len(L))
def limb(z,ang,rise,ln,seed):
    global rnd,rr;rnd=random.Random(seed);rr=rnd.uniform
    o=D.objects.new('limb',None);C.objects.link(o);o.location=(0,0,z);o.rotation_euler=(0,0,ang);g=D.objects.new('g',None);C.objects.link(g);g.parent=o;g.rotation_mode='XYZ'
    def bt(pts,rad,sides,par,nm):
        # dense resample + bark relief
        P=np.array(pts);n=int(np.linalg.norm(np.diff(P,axis=0),axis=1).sum()/.006);t=np.linspace(0,1,len(P));tt=np.linspace(0,1,n)
        k=np.array([1,2,3,2,1]);Q=np.stack([np.interp(tt,t,P[:,i]) for i in range(3)],1);Rr=np.interp(tt,t,rad)
        m=max(3,n//5)|1
        pad=lambda q:np.convolve(np.pad(q,(m//2,m//2),'edge'),np.ones(m)/m,'valid')
        if len(P)>2:
            e=Q[[0,-1]].copy();Q=np.stack([pad(Q[:,i]) for i in range(3)],1);w=np.minimum(1,np.minimum(np.arange(n),np.arange(n)[::-1])/m*2)[:,None];q0=np.stack([np.interp(tt,t,P[:,i]) for i in range(3)],1);Q=Q*w+q0*(1-w)
        T=Tubes();T.add(Q,Rr,sides);v=T.v[0];u=T.u[0];c=np.repeat(Q,sides+1,0);d=v-c;l=np.linalg.norm(d,axis=1)[:,None];v=c+d*(1+bh(u[:,0],u[:,1])[:,None]*.0075/l);T.v[0]=v
        obj(nm,T.mesh(nm),par,[bark])
    a=(.95,0,rise*.13)
    bt([(-.15,0,-.3),(.28,0,-.05),(.6,0,.05),a],[.33,.235,.2,.19],260,o,'stub');fc=disc(.181,'face',o,(a[0]+.001,0,a[2]),(1,0,.1))
    mid=(ln*.55,0,rise*.7);e=(ln*.78,.1,rise*.95);bt([a,(ln*.33,.07,rise*.33),mid,e],[.19,.165,.135,.085],240,g,'limbm');cap=disc(.181,'cap',g,(a[0]-.001,0,a[2]),(-1,0,-.1))
    T=Tubes();L=[];c=dict(bend=.17,lift=.03,leaves=10,size=2.3,kids=[0,4,4]);c['from']=.3
    for p,d,l,r in[(e,(1,0,.5),1.8,.08),(e,(.6,.9,.4),1.6,.065),(mid,(.5,1,.5),1.8,.075),(mid,(.6,-1,.3),1.8,.075),((ln*.62,.08,rise*.82),(.3,-.2,1),1.5,.06),((ln*.4,.05,rise*.45),(.4,.8,.6),1.2,.045)]:grow(T,L,p,d,l,r,2,c)
    obj('lt',T.mesh('lt'),g,[bark]);scatter('ll',twigs,L,g);return dict(o=o,g=g,mid=V(mid),z=z,cuts=(fc,cap))
L1=limb(9,.12,1,5.4,515);L2=limb(9.55,math.pi-.12,1.2,4.9,808)
rnd=random.Random(21);rr=rnd.uniform

# ---------- ground, lawn, forest ----------
def grid(n,s,f,uvs):
    a=np.linspace(-1,1,n);a=np.sign(a)*np.abs(a)**2.4*s;X,Y=np.meshgrid(a,a);Z=f(X,Y);i=np.arange((n-1)*n).reshape(n-1,n)[:,:-1].ravel();return mesh('ground',np.stack([X,Y,Z],-1).reshape(-1,3),np.stack([i,i+1,i+n+1,i+n],1),np.stack([X,Y],-1).reshape(-1,2)*uvs)
def gz(X,Y):
    r=np.hypot(X,Y);w=np.clip((r-30)/60,0,1);return w*(.8*np.sin(X*.021+1)+.9*np.sin(Y*.017))+np.clip((r-120)/900,0,1)**1.3*(26*np.sin(X*.0031+.5)*np.cos(Y*.0027)+14*np.sin(X*.0071+Y*.004))
gm=mat('lawn',d='tx/leafy_grass_d.jpg',n='tx/leafy_grass_n.jpg',rough=.95,sat=1.15,val=.34,hue=.56);obj('ground',grid(420,3000,gz,.42),None,[gm])
gr=lib('grass_medium_01',[f'grass_medium_01_{k}_LOD2' for k in('mid_a','mid_b','mid_c','small_a','small_b','large_a','large_b','tall_c')])
recolor(gr[0],.525,1.1,1.6)
def clear(x,y):return 4.6<x<13.4 and -.2<y<8.2
def turf(k): # one square metre of thick lawn from the scanned clumps
    rs=np.random.RandomState(k);VV=[];FF=[];UU=[];n=0
    src=[]
    for o in gr:
        m=o.data;v=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',v);m.calc_loop_triangles();t=np.empty(len(m.loop_triangles)*3,np.int32);m.loop_triangles.foreach_get('loops',t);l=np.empty(len(m.loops),np.int32);m.loops.foreach_get('vertex_index',l);u=np.empty(len(m.loops)*2,np.float32);m.uv_layers[0].data.foreach_get('uv',u);src.append((v.reshape(-1,3)[l[t]],u.reshape(-1,2)[t]))
    for i in range(300):
        j=rs.choice(8,p=[.17,.17,.18,.16,.16,.07,.07,.02]);v,u=src[j];a=rs.uniform(0,6.283);z=rs.uniform(.55,.95);c_,s_=math.cos(a),math.sin(a);p=v@np.array([[c_,s_,0],[-s_,c_,0],[0,0,.8]],np.float32)*z+np.array([rs.uniform(-.53,.53),rs.uniform(-.53,.53),-.012],np.float32);VV.append(p);UU.append(u)
    V_=np.concatenate(VV);m=mesh(f'turf{k}',V_,np.arange(len(V_)).reshape(-1,3),np.concatenate(UU));m.materials.append(gr[0].data.materials[0]);return D.objects.new(f'turf{k}',m)
tf=[turf(k) for k in range(1 if FAST else 4)];M=[]
for i in range(-92,93):
    for j in range(-92,93):
        x,y=i*.95+rr(-.1,.1),j*.95+rr(-.1,.1);q=math.hypot(x,y)
        if clear(x,y) or q<.45 or rnd.random()<lin(58,86,q) or (y<-24):continue
        a=rnd.randrange(4)*math.pi/2+rr(-.2,.2);M.append(((x,y,float(gz(np.float64(x),np.float64(y)))),(math.cos(a),math.sin(a),0),(0,0,1),rr(.95,1.12)))
rnd.shuffle(M);scatter('gr',tf,[] if FAST else M)
tA=lib('tree_small_02',['tree_small_02_LOD1'])[0];tB=lib('island_tree_01',['island_tree_01_LOD1'])[0];tC=lib('island_tree_02',['island_tree_02_LOD1'])[0]
recolor(tA,.495,1,1.35);recolor(tB,.485,1.05,1.35);recolor(tC,.485,1.05,1.35)
MA=[];MB=[]
for i in range(5200):
    q=20+(900-20)*rnd.random()**1.55;a=rr(0,6.283);x,y=q*math.cos(a),q*math.sin(a)
    if q<48 and (y<14 and -36<x<30) :continue
    if q<34 and rnd.random()<.45:continue
    if clear(x,y):continue
    if q<85 and abs((math.atan2(x,y)-math.radians(48)+math.pi)%(2*math.pi)-math.pi)<.42 and (q<62 or rnd.random()<.9):continue
    z=float(gz(np.float64(x),np.float64(y)));e=((x,y,z-.2),(math.cos(i*2.4),math.sin(i*2.4),0),(rr(-.04,.04),rr(-.04,.04),1))
    if rnd.random()<.62:MA.append((*e,rr(2.6,4.1)))
    else:MB.append((*e,rr(2.0,3.0)))
# a few framing trees placed by hand
MA+=[((-19,14,0),(1,0,0),(0,0,1),3.6),((-25,3,0),(0,1,0),(0,0,1),3.3),((3,24,0),(.4,.8,0),(0,0,1),3.7),((-8,27,0),(.8,.1,0),(0,0,1),4),((-3,33,0),(.1,.9,0),(0,0,1),3.6)]
if not FAST:scatter('ta',[tA],MA);scatter('tb',[tB,tC],MB)
# far forest cover so gaps don't show lawn
# ---------- house ----------
def box(n,sx,sy,sz,loc,m,par=None,bev=.006,rot=(0,0,0)):
    x,y,z=sx/2,sy/2,sz/2;v=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    f=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)];o=obj(n,mesh(n,v,f,None,False),par,[m]);o.location=loc;o.rotation_euler=rot
    if bev:b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=3
    return o
def house():
    h=D.objects.new('house',None);C.objects.link(h);h.location=(9,4,0);h.rotation_euler=(0,0,-.1);W,Dp,Ht=8,6,3.1
    rng=np.random.RandomState(1);n=rng.normal(0,1,(512,512));n=(n+np.roll(n,1,1)+np.roll(n,2,1)+np.roll(n,5,1))/4
    pt=canvas('paint',np.clip(np.array([.86,.85,.80])+n[...,None]*.012,0,1).astype(np.float32));wall=mat('siding',d=pt,rough=.55,scale=(.5,.5));trim=mat('trim',(.83,.82,.78),.45);dark=mat('in',(.015,.015,.017),.9)
    glass=mat('glass',(.02,.025,.03),.03,coat=1);roof=mat('roof',d='tx/grey_roof_01_d.jpg',n='tx/grey_roof_01_n.jpg',r='tx/grey_roof_01_r.jpg',scale=(.36,.36),ns=1.4,sat=.75,val=.95,hue=.49)
    box('core',W-.1,Dp-.1,Ht,(0,0,Ht/2),wall,h,0)
    e=.127
    for i in range(int(Ht/e)):
        z=.12+i*e
        for s in(-1,1):box('bd',W,.022,e+.03,(0,s*(Dp/2),z+e/2),wall,h,.003,(s*.13,0,0));box('bd',.022,Dp,e+.03,(s*W/2,0,z+e/2),wall,h,.003,(0,-s*.13,0))
    for s in(-1,1):
        for q in(-1,1):box('cn',.14,.14,Ht,(s*W/2,q*Dp/2,Ht/2),trim,h)
    rise=2.1;ov=.45;sl=math.hypot(Dp/2+ov,rise*(Dp/2+ov)/(Dp/2));an=math.atan2(rise,Dp/2)
    for i in range(int(rise/e)):
        z=Ht+i*e;w=Dp*(1-(i*e+e/2)/rise)
        for s in(-1,1):box('gb',.022,w,e+.03,(s*(W/2-.02),0,z+e/2),wall,h,.003,(0,-s*.13,0))
    for s in(-1,1):
        nx,ny=2,2;hw2=W/2+.4;v=[(-hw2,0,0),(hw2,0,0),(hw2,sl,0),(-hw2,sl,0)];
        o=obj('roof',mesh('roof',v,[(0,1,2,3)],[(-hw2,0),(hw2,0),(hw2,sl),(-hw2,sl)],False),h,[roof]);o.location=(0,s*(Dp/2+ov),Ht-rise*ov/(Dp/2)+.06);o.rotation_euler=(an,0,0) if s<0 else (an,0,math.pi)
        q=o.modifiers.new('s','SOLIDIFY');q.thickness=.05
        box('fas',2*hw2,.03,.2,(0,s*(Dp/2+ov+.0),Ht-rise*ov/(Dp/2)-.05),trim,h)
        # gutter
        k=np.linspace(math.pi,2*math.pi,14);pr=[(math.cos(a)*.065,math.sin(a)*.065) for a in k];v=[(x,a,b) for x in(-hw2,hw2) for a,b in pr];f=[(i,i+1,i+15,i+14) for i in range(13)];u=obj('gut',mesh('gut',v,f),h,[trim]);u.location=(0,s*(Dp/2+ov+.08),Ht-rise*ov/(Dp/2)+.03);u.modifiers.new('s','SOLIDIFY').thickness=.006
    box('rdg',W+.8,.2,.05,(0,0,Ht+rise+.07),roof,h)
    for s in(-1,1):
        for q in(-1,1):box('rake',.03,sl,.2,(s*(W/2+.4),q*(Dp/2+ov)/2,Ht+rise/2-rise*ov/(Dp/2)/2-.03),trim,h,.004,(-q*an,0,0))
    def win(x,z,w,ht,y=-Dp/2):
        box('fr',w+.24,.07,ht+.24,(x,y-.03,z),trim,h);box('gl',w,.03,ht,(x,y-.06,z),glass,h,0)
        for d in(-w/2,0,w/2):box('mu',.045,.05,ht,(x+d,y-.075,z),trim,h)
        for d in(-ht/2,0,ht/2):box('mu',w+.04,.05,.045,(x,y-.075,z+d),trim,h)
        box('sl',w+.36,.17,.05,(x,y-.1,z-ht/2-.13),trim,h)
    win(-2.6,1.75,1.4,1.25);win(2.5,1.75,1.4,1.25)
    door=mat('door',(.03,.09,.065),.35,coat=.4);box('dfr',1.24,.08,2.32,(0,-Dp/2-.03,1.36),trim,h);box('dr',1,.05,2.1,(0,-Dp/2-.07,1.3),door,h)
    for a in(-.23,.23):
        for z in(.78,1.72):box('pn',.32,.02,.66,(a,-Dp/2-.1,z),door,h,.012)
    con=mat('con',d='tx/asphalt_04_d.jpg',n='tx/asphalt_04_n.jpg',rough=.9,val=1.7,sat=.3);box('st',2.4,1.4,.28,(0,-Dp/2-.75,.12),con,h,.015);box('st',2,.45,.13,(0,-Dp/2-1.65,.05),con,h,.015)
    # side windows facing the tree
    for y in(-1.4,1.5):
        fr=box('fr',.07,1.3,1.4,(-W/2-.03,y,1.8),trim,h);box('gl',.03,1.06,1.16,(-W/2-.06,y,1.8),glass,h,0)
        for d in(-.53,0,.53):box('mu',.05,.045,1.16,(-W/2-.075,y+d,1.8),trim,h)
        for d in(-.58,0,.58):box('mu',.05,1.1,.045,(-W/2-.075,y,1.8+d),trim,h)
    # foundation shrubs from scanned twigs
    M=[]
    for x in(-3.6,-2.6,-1.7,1.7,2.6,3.5):
        for i in range(95):
            d=rv().normalized();d.z=abs(d.z);q=rr(.1,.48);M.append(((9+x*math.cos(-.1)+d.x*q+.35*math.sin(.1)-.38,4-x*math.sin(.1)-3.55+d.y*q*.8,.05+d.z*q*1.3),rv(),d+V((0,0,.6)),rr(1,1.7)))
    scatter('sh',twigs,M)
house()

# ---------- rope ----------
rc=np.zeros((256,256,3),np.float32);yy,xx=np.mgrid[0:256,0:256];rc[:]=(.85,.33,.06);s=((xx+yy)%128);rc[s<26]=(.93,.86,.70);rc*=(1-.35*np.abs(((xx-yy)%16)/8-1))[...,None];rI=canvas('rope',rc);ropeM=mat('rope',d=rI,rough=.8,bump=rI,bs=.003,fab=.3)
def rope(name):
    o=D.objects.new(name,D.meshes.new(name));C.objects.link(o);o.data.materials.append(ropeM);return o
def setrope(o,pts,r=.0085,n=60,closed=False):
    P=np.array(pts,float);t=np.linspace(0,1,len(P));tt=np.linspace(0,1,n);Q=np.stack([np.interp(tt,t,P[:,i]) for i in range(3)],1)
    T=Tubes();T.add(Q,np.full(n,r),14,tile=.07);m=T.mesh(o.name);m.materials.append(ropeM);old=o.data;o.data=m;D.meshes.remove(old)
climbR,lowR,lan=rope('climbR'),rope('lowR'),rope('lan')
def sag(a,b,k,n=24):a,b=V(a),V(b);return [a.lerp(b,i/n)+V((0,0,-k*4*(i/n)*(1-i/n))) for i in range(n+1)]

# ---------- camera + you ----------
cam=D.objects.new('cam',D.cameras.new('cam'));C.objects.link(cam);S.camera=cam;cd=cam.data;cd.clip_start=.03;cd.clip_end=6000;cam.rotation_mode='QUATERNION'
cd.sensor_fit='VERTICAL';cd.sensor_height=24;cd.lens=24/(2*math.tan(math.radians(52 if wide else 72)/2))
if wide:cd.shift_x=-.17
else:cd.shift_y=-.13
S.render.resolution_x,S.render.resolution_y=(1280,720) if wide else (720,1280)
me=D.objects.new('me',None);C.objects.link(me);me.parent=cam # camera space: x right, y up, -z ahead
with D.libraries.load(A+'garden_gloves_01/garden_gloves_01.blend') as (a,b):b.objects=['garden_gloves_01']
g0=b.objects[0].data;gmt=g0.materials[0]
nv=len(g0.vertices);co=np.empty(nv*3,np.float32);g0.vertices.foreach_get('co',co);co=co.reshape(-1,3)
# connected pieces: keep the palm-up glove (no label) and its cuff lining
par=list(range(nv))
def fd(i):
    while par[i]!=i:par[i]=par[par[i]];i=par[i]
    return i
for e in g0.edges:
    a,b=fd(e.vertices[0]),fd(e.vertices[1]);par[a]=b
root=np.array([fd(i) for i in range(nv)]);keep=np.zeros(nv,bool)
for q in np.unique(root):
    c=co[root==q].mean(0)
    if c[2]<.03:keep|=root==q
def glove(side):
    m=g0.copy();o=obj('glove',m,me);import bmesh;bm=bmesh.new();bm.from_mesh(m);bm.verts.ensure_lookup_table();bmesh.ops.delete(bm,geom=[v for v in bm.verts if not keep[v.index]],context='VERTS');bm.to_mesh(m);bm.free()
    n=len(m.vertices);c=np.empty(n*3,np.float32);m.vertices.foreach_get('co',c);c=c.reshape(-1,3)-np.array([.024,.06,.018])
    an=math.radians(-8);x=c[:,0]*math.cos(an)-c[:,1]*math.sin(an);y=c[:,0]*math.sin(an)+c[:,1]*math.cos(an)
    q=np.stack([x,-y,-c[:,2]],1) # fingers +y, back +z, thumb on -x: a right hand
    if side<0:q[:,0]*=-1;m.flip_normals()
    s=o.modifiers.new('s','SUBSURF');s.levels=s.render_levels=1;o.rotation_mode='QUATERNION';return dict(o=o,q=q*1.06,s=side)
def curl(G,k,th=.5): # bend the fingers around their knuckles
    q=G['q'].copy();sx=G['s'];x=q[:,0]*sx;y=q[:,1];z=q[:,2]
    # thumb first
    w=np.clip((-.036-x)/.02,0,1)*np.clip((y-.02)/.02,0,1)*np.clip((.125-y)/.02,0,1);a=w*th;px,pz=-.036,.0;dx,dz=x-px,z-pz;x2=px+dx*np.cos(a)-dz*np.sin(a)*1;z2=pz+dz*np.cos(a)-np.abs(dx)*np.sin(a);x,z=x2,z2
    ks=[(.112,1.0),(.146,1.15),(.170,.7)];tot=np.zeros_like(y);P=np.stack([y,z],1);fin=np.clip((y-.095)/.015,0,1)*(1-w)
    for yj,m in reversed(ks):
        t=np.clip((y-yj)/.014+.5,0,1);t=t*t*(3-2*t);a=-k*m*t*fin;dy,dz=P[:,0]-yj,P[:,1]+.004;P=np.stack([yj+dy*np.cos(a)-dz*np.sin(a),-.004+dy*np.sin(a)+dz*np.cos(a)],1)
    r=np.stack([x*sx,P[:,0],P[:,1]],1).astype(np.float32);G['o'].data.vertices.foreach_set('co',r.ravel());G['o'].data.update()
# flannel sleeve
F=512;yy,xx=np.mgrid[0:F,0:F];fl=np.zeros((F,F,3),np.float32);fl[:]=(.50,.055,.05)
def band(a,w,c,o):
    for ax in(xx,yy):
        k=((ax%256)>=a)&((ax%256)<a+w);fl[k]=fl[k]*(1-o)+np.array(c)*o
band(20,92,(.03,.025,.03),.62);band(150,8,(.85,.76,.58),.6);band(176,8,(.03,.025,.03),.6);band(216,6,(.85,.76,.58),.35)
fl*=(.86+.14*((xx+yy)%4<2))[...,None]*(1+np.random.RandomState(2).normal(0,.06,(F,F)))[...,None];flI=canvas('flannel',np.clip(fl,0,1));flan=mat('flannel',d=flI,rough=1,fab=.6,bump=flI,bs=.0008,scale=(1,1))
def sleeve(side):
    su,sv=120,170;a=np.linspace(0,2*np.pi,su+1);t=np.linspace(0,1,sv);AA,TT=np.meshgrid(a,t);r=.044+.036*TT**.8
    w=.0055*np.sin(TT*46+2.2*np.sin(AA*2+side)+TT*9)*np.clip(1.25-TT*1.3,0.15,1)+.004*np.sin(TT*23+AA*3+side*2)+.003*np.sin(AA*5+TT*30);cuffp=np.exp(-((TT-.015)/.012)**2)*.004;r=r+w*np.clip(TT*14,0,1)+cuffp
    v=np.stack([r*np.cos(AA),r*np.sin(AA),TT],-1).reshape(-1,3);i=np.arange((sv-1)*(su+1)).reshape(sv-1,su+1)[:,:-1].ravel();q=su+1
    o=obj('sleeve',mesh('sleeve',v,np.stack([i,i+1,i+q+1,i+q],1),np.stack([AA/(2*np.pi)*2,TT*2.6],-1).reshape(-1,2)),me,[flan]);o.modifiers.new('s','SOLIDIFY').thickness=.003;o.rotation_mode='QUATERNION';return o
GL,GR=glove(-1),glove(1);SL,SR=sleeve(-1),sleeve(1)
def pose(G,Sv,elbow,wrist,fing,palm,k,th=.5):
    y=V(fing).normalized();z=-V(palm);z=(z-y*z.dot(y)).normalized();x=y.cross(z);G['o'].rotation_quaternion=Matrix((x,y,z)).transposed().to_quaternion();G['o'].location=wrist;curl(G,k,th)
    e=V(elbow);w=V(wrist)-y*.012;d=e-w;Sv.location=w;Sv.scale=(1,1,d.length);Sv.rotation_quaternion=V((0,0,1)).rotation_difference(d.normalized())
# saw: bar points -z (ahead), y up
saw=D.objects.new('saw',None);C.objects.link(saw);saw.parent=me;saw.rotation_mode='XYZ'
def saw_():
    og=mat('sawO',(.80,.13,.012),.34,coat=.25);gy=mat('sawG',(.52,.50,.45),.5);bk=mat('sawB',(.018,.018,.018),.55);st=mat('steel',(.52,.52,.53),.3,1);ch=mat('chain',(.20,.19,.18),.42,1);dk=mat('dk',(.05,.05,.05),.7)
    grime=np.random.RandomState(5).rand(64,64)
    def rb(sx,sy,sz,loc,m,b=.02,rot=(0,0,0)):
        o=box('s',sx,sy,sz,loc,m,saw,b,rot);o.modifiers['b'].segments=6
        for p in o.data.polygons:p.use_smooth=True
        o.modifiers.new('w','WEIGHTED_NORMAL');return o
    rb(.118,.075,.27,(0,-.035,0),gy,.022);rb(.108,.075,.20,(0,.035,.02),og,.028,(.05,0,0));rb(.06,.03,.10,(0,.072,.03),bk,.012);rb(.085,.06,.06,(-.0,.02,-.115),dk,.012)
    rb(.022,.085,.17,(.066,-.03,-.06),gy,.008);
    for i in range(6):rb(.012,.006,.07,(-.056,.045-.013*i,.03),dk,.002)
    for i in range(7):rb(.075,.004,.006,(0,.066,-.055-.008*i),dk,.001)
    for z in(-.09,-.045):
        bpy.ops.mesh.primitive_cylinder_add(vertices=6,radius=.0095,depth=.01);o=bpy.context.object;o.parent=saw;o.location=(.081,-.03,z);o.rotation_euler=(0,math.pi/2,0);o.data.materials.append(st)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=.024,depth=.016);o=bpy.context.object;o.parent=saw;o.location=(-.064,-.03,.075);o.rotation_euler=(0,math.pi/2,0);o.data.materials.append(bk)
    # bar
    n=24;Lb=.60;hgt=.040;pr=[(-.10,hgt),( -.10-Lb+.05,hgt*.92)]+[(-.10-Lb+.05-math.sin(a)*.05,math.cos(a)*hgt*.92) for a in np.linspace(.1,math.pi-.1,n)]+[(-.10-Lb+.05,-hgt*.92),(-.10,-hgt)]
    k=len(pr);v=[(sx,y,z) for sx in(.0475,.0525) for z,y in pr];m=D.meshes.new('bar');m.from_pydata([V(q) for q in v],[],[tuple(range(k)),tuple(range(2*k-1,k-1,-1))]+[(i,(i+1)%k,(i+1)%k+k,i+k) for i in range(k)]);o=obj('bar',m,saw,[st]);o.location=(0,-.03,0)
    # chain: links along the bar edge
    path=[V((.05,y-.03,z)) for z,y in pr];cum=[0]
    for a,b in zip(path,path[1:]):cum.append(cum[-1]+(b-a).length)
    q=.0;i=0
    while q<cum[-1]-.005:
        j=next(j for j in range(1,len(cum)) if cum[j]>=q);t=(q-cum[j-1])/(cum[j]-cum[j-1]+1e-9);p=path[j-1].lerp(path[j],t);d=(path[j]-path[j-1]).normalized();nr=V((0,-d.z,d.y));nr=nr if nr.dot(p-V((.05,-.03,p.z)) if abs(p.y+.03)>.01 else V((0,0,-1)))>0 else -nr
        big=i%4==0;o=box('ln',.0065 if not big else .0095,.0085 if not big else .013,.0125,p+nr*(.003 if not big else .0055)+V((.0022*(1 if i%2 else -1),0,0)),ch,saw,.0015);o.rotation_mode='QUATERNION';o.rotation_quaternion=V((0,0,-1)).rotation_difference(d);q+=.0135;i+=1
    def tb(pts,r,m,nm):
        cu=D.curves.new(nm,'CURVE');cu.dimensions='3D';cu.bevel_depth=r;cu.bevel_resolution=8;cu.resolution_u=16;sp=cu.splines.new('BEZIER');sp.bezier_points.add(len(pts)-1)
        for bp,p in zip(sp.bezier_points,pts):bp.co=p;bp.handle_left_type=bp.handle_right_type='AUTO'
        o=D.objects.new(nm,cu);C.objects.link(o);o.parent=saw;cu.materials.append(m)
    tb([(-.066,-.065,-.085),(-.088,.0,-.09),(-.08,.095,-.085),(-.03,.128,-.08),(.045,.125,-.08),(.075,.07,-.08),(.07,-.02,-.08)],.0115,bk,'fh')
    tb([(0,.045,.11),(0,.055,.17),(0,.035,.235),(0,-.02,.255),(0,-.06,.21),(0,-.06,.12)],.0145,bk,'rh')
    rb(.125,.055,.011,(0,.135,-.15),bk,.005,(-.55,0,0));rb(.012,.02,.035,(0,.012,.175),bk,.004)
saw_()
# sawdust, deterministic so frames can be rendered in any order
chipM=mat('chip',(.82,.60,.34),.9);ND=700;dustO=D.objects.new('dust',D.meshes.new('dust'));C.objects.link(dustO)
dr_=np.random.RandomState(9);dv=np.stack([dr_.normal(0,.5,ND),dr_.normal(-1.0,.55,ND),dr_.uniform(-.6,1.5,ND)],1);dph=dr_.rand(ND);dsz=dr_.uniform(.0012,.0048,ND);dq=dr_.normal(0,1,(ND,2,3));dq/=np.linalg.norm(dq,axis=2)[...,None]
def dust(at,T,on):
    old=dustO.data
    if not on:m=D.meshes.new('dust')
    else:
        life=.9;t=((T/life+dph)%1)*life;p=np.array(at)+dv*t[:,None]*(1-.25*t[:,None])+np.array([0,0,-4.2])*t[:,None]**2;a=dq[:,0]*dsz[:,None]*1.7;b=dq[:,1]*dsz[:,None]
        m=mesh('dust',np.stack([p-a-b,p+a-b,p+a+b,p-a+b],1).reshape(-1,3),np.arange(ND*4).reshape(-1,4),None,False)
    m.materials.append(chipM);dustO.data=m;D.meshes.remove(old)

# ---------- light ----------
sk=D.images.load(A+'tx/sky.hdr');sw,sh=sk.size;px=np.empty(sw*sh*4,np.float32);sk.pixels.foreach_get(px);lum=px.reshape(sh,sw,4)[...,:3].sum(2);iy,ix=np.unravel_index(lum.argmax(),lum.shape);SAZ=math.radians(48) # sun: this far right of straight ahead
su=(ix+.5)/sw;print('sun in sky at',round(su,3),round((iy/sh-.5)*180,1))
W=D.worlds.new('w');S.world=W;W.use_nodes=True;t=W.node_tree;bg=t.nodes['Background'];e=t.nodes.new('ShaderNodeTexEnvironment');e.image=sk;mp=t.nodes.new('ShaderNodeMapping');tc=t.nodes.new('ShaderNodeTexCoord');t.links.new(tc.outputs['Generated'],mp.inputs[0]);t.links.new(mp.outputs[0],e.inputs[0]);t.links.new(e.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=1.0
# equirect: direction (sin az, cos az) with u = .5 - atan2(x,... ) ; Blender: u = atan2(y,-x)/2pi+.5
want=math.atan2(math.cos(SAZ),math.sin(SAZ));have=(.5-su)*2*math.pi;mp.inputs['Rotation'].default_value=(0,0,have-want)
SUN=V((math.sin(SAZ),math.cos(SAZ),math.tan(math.radians(27)))).normalized()
sl=D.lights.new('sun','SUN');sl.energy=9;sl.angle=.012;sl.color=(1,.74,.46);so=D.objects.new('sun',sl);C.objects.link(so);so.rotation_mode='QUATERNION';so.rotation_quaternion=V((0,0,1)).rotation_difference(SUN)

# ---------- morning haze, thicker near the ground, warm toward the sun ----------
def hazegroup():
    g=D.node_groups.new('haze','ShaderNodeTree');g.interface.new_socket('S',in_out='INPUT',socket_type='NodeSocketShader');g.interface.new_socket('A',in_out='INPUT',socket_type='NodeSocketFloat').default_value=1;g.interface.new_socket('S',in_out='OUTPUT',socket_type='NodeSocketShader')
    N_=g.nodes.new;L=g.links.new;I=N_('NodeGroupInput');O=N_('NodeGroupOutput')
    def ma(op,a,b=None):
        n=N_('ShaderNodeMath');n.operation=op
        for i,q in enumerate((a,b)):
            if q is None:continue
            if isinstance(q,(int,float)):n.inputs[i].default_value=q
            else:L(q,n.inputs[i])
        return n.outputs[0]
    ge=N_('ShaderNodeNewGeometry');cd_=N_('ShaderNodeCameraData');sx=N_('ShaderNodeSeparateXYZ');L(ge.outputs['Position'],sx.inputs[0]);lp=N_('ShaderNodeLightPath')
    hgt=ma('ADD',ma('EXPONENT',ma('MULTIPLY',ma('MAXIMUM',sx.outputs[2],0),-1/9)),.22)
    f=ma('SUBTRACT',1,ma('EXPONENT',ma('MULTIPLY',ma('MULTIPLY',ma('MAXIMUM',ma('SUBTRACT',cd_.outputs['View Distance'],14),0),-HZ),hgt)));f=ma('MULTIPLY',f,lp.outputs['Is Camera Ray'])
    dt=N_('ShaderNodeVectorMath');dt.operation='DOT_PRODUCT';L(ge.outputs['Incoming'],dt.inputs[0]);dt.inputs[1].default_value=-SUN;co=ma('MAXIMUM',dt.outputs['Value'],0);w=ma('ADD',ma('MULTIPLY',ma('POWER',co,3),.35),ma('MULTIPLY',ma('POWER',co,12),1.2))
    far=ma('ADD',.20,ma('MULTIPLY',ma('MINIMUM',ma('DIVIDE',cd_.outputs['View Distance'],260),1),.80))
    mx=N_('ShaderNodeCombineXYZ')
    for i,(b,c) in enumerate(((.42,1.45),(.47,1.0),(.54,.58))):L(ma('MULTIPLY',ma('ADD',b,ma('MULTIPLY',w,c)),far),mx.inputs[i])
    e=N_('ShaderNodeEmission');L(mx.outputs[0],e.inputs[0]);m1=N_('ShaderNodeMixShader');L(f,m1.inputs[0]);L(I.outputs['S'],m1.inputs[1]);L(e.outputs[0],m1.inputs[2])
    tp=N_('ShaderNodeBsdfTransparent');m2=N_('ShaderNodeMixShader');L(I.outputs['A'],m2.inputs[0]);L(tp.outputs[0],m2.inputs[1]);L(m1.outputs[0],m2.inputs[2]);L(m2.outputs[0],O.inputs[0]);return g
HZ=.0055;HG=hazegroup()
used={m for o in S.objects if getattr(o.data,'materials',None) for m in o.data.materials if m}
for m in used:
    t=m.node_tree;ou=next((x for x in t.nodes if x.type=='OUTPUT_MATERIAL' and x.is_active_output),None)
    if not ou or not ou.inputs['Surface'].links:continue
    sf=ou.inputs['Surface'].links[0].from_socket;b=next((x for x in t.nodes if x.type=='BSDF_PRINCIPLED'),None);n=t.nodes.new('ShaderNodeGroup');n.node_tree=HG;n.inputs['A'].default_value=1;gp=next((x for x in t.nodes if x.type=='GROUP' and x.inputs.get('Alpha') and x.inputs['Alpha'].links),None);b=b or gp
    if b and b.inputs['Alpha'].links:
        k=b.inputs['Alpha'].links[0];t.links.new(k.from_socket,n.inputs['A']);t.links.remove(k);q=b.inputs['Alpha'];q.default_value=1 if q.type=='VALUE' else (1,1,1,1)
    t.links.new(sf,n.inputs['S']);t.links.new(n.outputs[0],ou.inputs['Surface']);
    m.cycles.emission_sampling='NONE'
# ---------- the move ----------  p, camera xyz, look-at xyz
K=[(0,(-1.7,-15.5,1.65),(1.0,0,5.6)),(.10,(-.5,-5.6,1.7),(.2,0,5.4)),(.155,(0,-1.42,1.7),(0,.0,3.5)),(.40,(0,-1.22,8.75),(0,.1,10.0)),(.45,(.42,-1.12,9.98),(1.05,.12,9.10)),(.60,(.40,-1.14,9.98),(1.45,.10,8.75)),(.645,(-.42,-1.12,10.52),(-1.05,.12,9.65)),(.755,(-.40,-1.14,10.52),(-1.4,.10,9.25)),(.80,(.3,-1.5,11.7),(3.0,3.4,13.2)),(.88,(1.0,-2.1,17.2),(14,14,20)),(1,(3.0,-1.0,34),(60,54,24))]
def path(p):
    i=0
    while i<len(K)-2 and p>K[i+1][0]:i+=1
    a,b=K[i],K[i+1];t=lin(a[0],b[0],p);e=t if i in(2,9) else t*t*(3-2*t)
    if i==9:e=t*t*.5+t*.5
    return V(a[1]).lerp(V(b[1]),e),V(a[2]).lerp(V(b[2]),e)
def state(p):
    T=p*22;pos,look=path(p);cl=sm(.14,.175,p)*(1-sm(.385,.42,p));wk=sm(.43,.455,p)*(1-sm(.745,.775,p));st=pos.z*2.6
    pos.x+=math.sin(st)*.06*cl;pos.z+=abs(math.sin(st))*.05*cl;pos+=V((noise(V((T*.6,0,0))),noise(V((0,T*.6,3))),noise(V((5,0,T*.6)))))*.018
    d=(look-pos).normalized();r=d.cross(UP).normalized();u=r.cross(d);roll=math.sin(st)*.03*cl+noise(V((T*.5,7,0)))*.008;u=(u*math.cos(roll)+r*math.sin(roll));r=d.cross(u)
    cam.location=pos;cam.rotation_quaternion=Matrix((r,u,-d)).transposed().to_quaternion();bpy.context.view_layer.update()
    c1,c2=lin(.465,.605,p),lin(.66,.76,p)
    for i,(Lm,c) in enumerate(((L1,c1),(L2,c2))):
        s=clamp((c-.45)/.55);f=s*s*(3-2*s);hg=sm(.40,.62,c);g=Lm['g'];sg=-1 if i==0 else 1
        g.location=(-f*1.4,sg*-f*3.6,-f*(Lm['z']-1.0));g.rotation_euler=(0,hg*.42-f*.36,sg*-f*.5)
        # hinge about the cut, not the trunk
        pv=V((.95,0,.13));m=Matrix.Rotation(hg*.42-f*.36,3,'Y');g.location=V(g.location)+(pv-m@pv)*(1-f)
        for q in Lm['cuts']:q.hide_render=c<=.41
        g.hide_render=False
    act=0 if p<.63 else 1;sc=(c1,c2)[act];Lm=(L1,L2)[act];cut=.02<sc<.44 and wk>.5
    bpy.context.view_layer.update()
    show=.42<sc<.995;lowR.hide_render=not show
    if show:
        a=Lm['g'].matrix_world@(Lm['mid']+V((0,0,.12)));setrope(lowR,[(0,.05,12.1),a],n=40)
    on=.15<p<.80;climbR.hide_render=lan.hide_render=not on
    w1=sm(.42,.445,p)*(1-sm(.62,.645,p))
    if on:
        setrope(climbR,sag((.16-.5*w1,-.3,12.0),(pos.x+.36-1.0*w1+.3*sm(.62,.645,p),pos.y+.25,pos.z-1.3),.12),n=60)
        z=pos.z-.55;R_=.27+(.54-.27)*(1-z/12.6)**.9+.02;pt=[(math.cos(a)*R_,math.sin(a)*R_,z+.12*math.sin(a)+.05) for a in np.linspace(-.35,math.pi+.35,40)];pt=[(pos.x+.24,pos.y+.02,z-.35)]+pt+[(pos.x-.24,pos.y+.02,z-.35)];setrope(lan,pt,.0095,n=200)
    vis=max(cl,wk);dn=-1.0*(1-vis)
    for o in(GL['o'],GR['o'],SL,SR):o.hide_render=vis<.01
    for o in saw.children:o.hide_render=wk<.01
    sp=1 if wide else .74
    if wk>.01:
        c=clamp(sc/.42);j=1 if cut else .12;ap=sm(.0,.045,sc)*(1-sm(.44,.52,sc));sd=1 if act==0 else -1
        cutp=Lm['o'].matrix_world@V((.95,0,.13));ti=-.10+.10*c
        mw=Matrix.Translation(cutp+V((math.sin(T*91)*.0016*j+sd*.004,-.40-.16*(1-ap),.245-.43*c*ap+.10*(1-ap)+math.cos(T*77)*.0016*j)))@Matrix.Rotation(-.12*sd,4,'Z')@Matrix.Rotation(math.pi/2+ti,4,'X')
        m=cam.matrix_world.inverted()@mw@Matrix.Translation((-.05,.03,0));m.translation+=V((0,dn,0));saw.rotation_mode='QUATERNION';saw.location=m.to_translation();saw.rotation_quaternion=m.to_quaternion();R_=m.to_3x3()
        h=m@V((-.02,.128,-.08));pose(GL,SL,(-.40*sp,-.62+dn,-.10),h+R_@V((-.030,.030,.100)),R_@V((.22,-.10,-1)),R_@V((.05,-1,.05)),1.2,.9)
        h=m@V((0,.045,.20));pose(GR,SR,(.36*sp,-.66+dn,.0),h+R_@V((.030,.034,.085)),R_@V((-.22,-.12,-1)),R_@V((-.30,-1,.05)),1.25,.8)
    elif vis>.01:
        a=math.sin(st)*.13;pose(GL,SL,(-.42*sp,-.70+dn,-.22),(-.27*sp-.02,-.17+a+dn,-.86),V((.30,1,-.25)),V((.62,-.05,-.75)),.42,.25);pose(GR,SR,(.42*sp,-.70+dn,-.22),(.30*sp+.02,-.17-a+dn,-.86),V((-.30,1,-.25)),V((-.62,-.05,-.75)),.42,.25)
    q=.95*(1 if act==0 else -1);dust((q,-.12,Lm['z']+.10),T,cut)
    cd.dof.use_dof=True;cd.dof.focus_distance=(look-pos).length if p<.13 else 1.45 if vis>.3 else 9;cd.dof.aperture_fstop=5.6 if vis>.3 else 8
    if p>.8:cd.dof.use_dof=False
# ---------- render ----------
R=S.render;R.engine='CYCLES';c=S.cycles;c.samples=spp;c.use_adaptive_sampling=True;c.adaptive_threshold=.03;c.use_denoising=True;c.use_light_tree=False;c.max_bounces=4;c.transparent_max_bounces=10;c.transmission_bounces=2;c.diffuse_bounces=2;c.glossy_bounces=2;c.caustics_reflective=c.caustics_refractive=False;c.sample_clamp_indirect=4
R.use_persistent_data=True;R.resolution_percentage=pct;
R.image_settings.media_type='IMAGE';R.image_settings.file_format='OPEN_EXR';R.image_settings.color_mode='RGB'
R.image_settings.color_depth='16';R.image_settings.exr_codec='DWAA' if spp else 'ZIP'
os.makedirs(out,exist_ok=True)
if ':' in fr:
    q=[int(x) for x in fr.split(':')];F_=range(q[0],q[1],q[2] if len(q)>2 else 1)
else:F_=[int(x) for x in fr.split(',')]
import json
for f in F_:
    fn=f'{out}/{f:04d}.exr'
    if os.path.exists(fn):continue
    state(f/(NF-1));bpy.context.view_layer.update();t=time.time();R.filepath=out+'/_tmp.exr' if 0 else f'{out}/part_{f:04d}.exr'
    bpy.ops.render.render(write_still=True);os.rename(f'{out}/part_{f:04d}.exr',fn)
    s=cam.matrix_world.inverted()@(cam.location+SUN*1000);json.dump(dict(sun=[s.x,s.y,s.z],lens=cd.lens,sx=cd.shift_x,sy=cd.shift_y,z=round(cam.location.z,2)),open(fn[:-4]+'.json','w'));print('frame',f,round(time.time()-t,1),'s',flush=True)
