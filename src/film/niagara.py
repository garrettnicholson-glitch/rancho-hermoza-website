# The finale: the real Niagara from Sentinel-2 imagery and public terrain heights.
# usage: python niagara.py <wide|tall> <outdir> <frames> [samples] [scale%]
import bpy,sys,math,os,json,time
import numpy as np
from mathutils import Vector as V,Matrix
A=os.environ.get('ASSETS','.')+'/'
fmt,out,fr=sys.argv[1:4];spp=int(sys.argv[4]) if len(sys.argv)>4 else 16;pct=int(sys.argv[5]) if len(sys.argv)>5 else 100;wide=fmt=='wide';NF=44
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene;C=S.collection;D=bpy.data
clamp=lambda x,a=0,b=1:min(b,max(a,x));lin=lambda a,b,x:clamp((x-a)/(b-a))
def sm(a,b,x):x=lin(a,b,x);return x*x*(3-2*x)
L,B,R_,T=602000,4706000,706000,4799990;OX,OY=656668,4771218 # origin: Horseshoe Falls. 1 unit = 100 m
km=lambda e,n,z=0:((e-OX)/100,(n-OY)/100,z/100)
def mesh(n,v,f,uv):
    m=D.meshes.new(n);v=np.asarray(v,np.float32);f=np.asarray(f,np.int32);m.vertices.add(len(v));m.vertices.foreach_set('co',v.ravel());m.loops.add(f.size);m.loops.foreach_set('vertex_index',f.ravel());m.polygons.add(len(f));m.polygons.foreach_set('loop_start',np.arange(0,f.size,4,dtype=np.int32));m.uv_layers.new(name='UVMap').data.foreach_set('uv',np.asarray(uv,np.float32)[f.ravel()].ravel());m.polygons.foreach_set('use_smooth',np.ones(len(f),bool));m.update();o=D.objects.new(n,m);C.objects.link(o);return o
dem=np.load(A+'sat/big/dem.npy');h,w=dem.shape;VX=1.45;z=(dem-75)*VX;xs=np.linspace(L,R_,w);ys=np.linspace(T,B,h);X,Y=np.meshgrid(xs,ys)
curv=((X-OX)**2+(Y-OY)**2)/(2*6371000)
i=np.arange((h-1)*w).reshape(h-1,w)[:,:-1].ravel()
land=mesh('land',np.stack([(X-OX)/100,(Y-OY)/100,(z-curv)/100],-1).reshape(-1,3),np.stack([i+w,i+w+1,i+1,i],1),np.stack([(X-L)/(R_-L),(Y-B)/(T-B)],-1).reshape(-1,2))
K=[(0,(30,-17,19),(-6,3,-1)),(.4,(120,-110,45),(-30,16,-6)),(1,(330,-352,190),(-60,10,-30))] if wide else [(0,(30,-17,19),(-6,3,-1)),(.4,(130,-120,55),(-20,20,-6)),(1,(330,-430,230),(64,-165,0))]
SAZ=math.radians(-60 if wide else -54);SUN=V((math.sin(SAZ),math.cos(SAZ),math.tan(math.radians(16)))).normalized()
FAR=1500 if wide else 1650
sk=D.images.load(A+'ph/tx/sky.hdr');sw,sh=sk.size;px=np.empty(sw*sh*4,np.float32);sk.pixels.foreach_get(px);ix=px.reshape(sh,sw,4)[...,:3].sum(2).max(0).argmax();su=(ix+.5)/sw
SROT=(.5-su)*2*math.pi-math.atan2(math.cos(SAZ),math.sin(SAZ))
q=px.reshape(sh,sw,4)[int(sh*.508):int(sh*.53),:,:3].clip(0,2.0).mean(0);k=np.exp(-.5*((np.arange(sw)-sw/2)/(sw*.045))**2);k/=k.sum()
q=q*np.array([1.10,.97,.82])
hz=np.stack([np.real(np.fft.ifft(np.fft.fft(q[:,i])*np.fft.fft(np.fft.ifftshift(k)))) for i in range(3)],1)[::8];HI=D.images.new('hz',len(hz),16,float_buffer=True);HI.colorspace_settings.name='Linear Rec.709';HI.pixels.foreach_set(np.tile(np.concatenate([hz,np.ones((len(hz),1))],1).astype(np.float32),(16,1,1)).ravel());HI.pack()
def haze(t,surf):
    N=t.nodes.new;Lk=t.links.new
    def ma(op,a,b=None):
        n=N('ShaderNodeMath');n.operation=op
        for k,q in enumerate((a,b)):
            if q is None:continue
            if isinstance(q,(int,float)):n.inputs[k].default_value=q
            else:Lk(q,n.inputs[k])
        return n.outputs[0]
    ge=N('ShaderNodeNewGeometry');cd=N('ShaderNodeCameraData');f=ma('SUBTRACT',1,ma('EXPONENT',ma('MULTIPLY',ma('POWER',ma('DIVIDE',cd.outputs['View Distance'],FAR*.95),1.9),-1)))
    # the satellite photo stops somewhere: let its west and north edges go into the haze
    ps=N('ShaderNodeSeparateXYZ');Lk(ge.outputs['Position'],ps.inputs[0]);keep=ma('SUBTRACT',1,f)
    for ax,a_,b_,mx_ in((0,-415,-540,1),(1,215,284,.22)):
        g=N('ShaderNodeMapRange');g.interpolation_type='SMOOTHSTEP';g.inputs[1].default_value=a_;g.inputs[2].default_value=b_;g.inputs[4].default_value=mx_;Lk(ps.outputs[ax],g.inputs[0]);keep=ma('MULTIPLY',keep,ma('SUBTRACT',1,g.outputs[0]))
    f=ma('SUBTRACT',1,keep)
    dt=N('ShaderNodeVectorMath');dt.operation='DOT_PRODUCT';Lk(ge.outputs['Incoming'],dt.inputs[0]);dt.inputs[1].default_value=-SUN;co=ma('MAXIMUM',dt.outputs['Value'],0);wv=ma('ADD',ma('MULTIPLY',ma('POWER',co,4),.42),ma('MULTIPLY',ma('POWER',co,24),.9))
    # haze takes its colour from the sky just above the horizon, so land and sky meet cleanly
    nv=N('ShaderNodeVectorMath');nv.operation='MULTIPLY';Lk(ge.outputs['Incoming'],nv.inputs[0]);nv.inputs[1].default_value=(-1,-1,0);nn=N('ShaderNodeVectorMath');nn.operation='NORMALIZE';Lk(nv.outputs[0],nn.inputs[0]);av=N('ShaderNodeVectorMath');Lk(nn.outputs[0],av.inputs[0]);av.inputs[1].default_value=(0,0,.045)
    mp=N('ShaderNodeMapping');mp.inputs['Rotation'].default_value=(0,0,SROT);Lk(av.outputs[0],mp.inputs[0]);en=N('ShaderNodeTexEnvironment');en.image=HI;Lk(mp.outputs[0],en.inputs[0]);mu=N('ShaderNodeVectorMath');mu.operation='SCALE';Lk(en.outputs[0],mu.inputs[0]);Lk(ma('ADD',.36,ma('MULTIPLY',f,.60)),mu.inputs['Scale']);mx=N('ShaderNodeVectorMath');mx.operation='MINIMUM';Lk(mu.outputs[0],mx.inputs[0]);mx.inputs[1].default_value=(2.2,1.7,1.2)
    e=N('ShaderNodeEmission');Lk(mx.outputs[0],e.inputs[0]);m=N('ShaderNodeMixShader');Lk(f,m.inputs[0]);Lk(surf,m.inputs[1]);Lk(e.outputs[0],m.inputs[2]);return m.outputs[0]
def im(f,c=True):
    q=D.images.load(A+'sat/big/'+f)
    if not c:q.colorspace_settings.name='Non-Color'
    return q
m=D.materials.new('land');m.use_nodes=True;t=m.node_tree;b=t.nodes['Principled BSDF'];N=t.nodes.new;Lk=t.links.new
c1=N('ShaderNodeTexImage');c1.image=im('niagara.png');wa=N('ShaderNodeTexImage');wa.image=im('water_s.png',False)
hs=N('ShaderNodeHueSaturation');hs.inputs['Saturation'].default_value=1.18;hs.inputs['Value'].default_value=1.05;Lk(c1.outputs[0],hs.inputs['Color']);mix=N('ShaderNodeMix');mix.data_type='RGBA';Lk(wa.outputs[0],mix.inputs[0]);Lk(hs.outputs[0],mix.inputs[6])
wc=N('ShaderNodeHueSaturation');wc.inputs['Value'].default_value=.75;wc.inputs['Saturation'].default_value=1.3;Lk(c1.outputs[0],wc.inputs['Color']);Lk(wc.outputs[0],mix.inputs[7]);Lk(mix.outputs[2],b.inputs['Base Color'])
mr=N('ShaderNodeMapRange');mr.inputs[3].default_value=.95;mr.inputs[4].default_value=.24;Lk(wa.outputs[0],mr.inputs[0]);Lk(mr.outputs[0],b.inputs['Roughness']);b.inputs['Specular IOR Level'].default_value=.45
no=N('ShaderNodeTexNoise');no.inputs['Scale'].default_value=3.2;no.inputs['Detail'].default_value=9;ge=N('ShaderNodeNewGeometry');Lk(ge.outputs['Position'],no.inputs['Vector']);bw=N('ShaderNodeRGBToBW');Lk(c1.outputs[0],bw.inputs[0]);ad=N('ShaderNodeMath');ad.operation='MULTIPLY_ADD';Lk(no.outputs[0],ad.inputs[0]);ad.inputs[1].default_value=.12;ad.inputs[2].default_value=0
bu=N('ShaderNodeBump');bu.inputs['Distance'].default_value=.35;bu.inputs['Strength'].default_value=.5;Lk(ad.outputs[0],bu.inputs['Height']);Lk(bu.outputs[0],b.inputs['Normal'])
Lk(haze(t,b.outputs[0]),t.nodes['Material Output'].inputs['Surface']);land.data.materials.append(m);m.cycles.emission_sampling='NONE'
# lake and land beyond the photo, lost in haze
o=mesh('far',[(-6000,-6000,-3.2),(6000,-6000,-3.2),(6000,6000,-3.2),(-6000,6000,-3.2)],[(0,1,2,3)],[(0,0)]*4);m=D.materials.new('far');m.use_nodes=True;t=m.node_tree;b=t.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(.03,.055,.07,1);b.inputs['Roughness'].default_value=.3;t.links.new(haze(t,b.outputs[0]),t.nodes['Material Output'].inputs['Surface']);o.data.materials.append(m);m.cycles.emission_sampling='NONE'
# soft clouds and the Falls' mist: stacks of noise cards
def cloudmat(n,scale,thr,dens,bright,seed,soft=.22):
    m=D.materials.new(n);m.use_nodes=True;t=m.node_tree;t.nodes.remove(t.nodes['Principled BSDF']);N=t.nodes.new;Lk=t.links.new
    tc=N('ShaderNodeTexCoord');oi=N('ShaderNodeObjectInfo');ge=N('ShaderNodeNewGeometry');ns=N('ShaderNodeTexNoise');ns.noise_dimensions='4D';ns.inputs['Scale'].default_value=scale;ns.inputs['Detail'].default_value=10;ns.inputs['Roughness'].default_value=.58;ns.inputs['W'].default_value=seed;Lk(ge.outputs['Position'],ns.inputs['Vector'])
    gr=N('ShaderNodeTexGradient');gr.gradient_type='SPHERICAL';mp=N('ShaderNodeMapping');mp.inputs['Location'].default_value=(-1,-1,0);mp.inputs['Scale'].default_value=(2,2,1);Lk(tc.outputs['UV'],mp.inputs[0]);Lk(mp.outputs[0],gr.inputs[0])
    r=N('ShaderNodeMapRange');r.interpolation_type='SMOOTHSTEP';r.inputs[1].default_value=thr;r.inputs[2].default_value=thr+soft;Lk(ns.outputs[0],r.inputs[0]);mu=N('ShaderNodeMath');mu.operation='MULTIPLY';Lk(r.outputs[0],mu.inputs[0]);g2=N('ShaderNodeMapRange');g2.interpolation_type='SMOOTHSTEP';g2.inputs[2].default_value=.7;Lk(gr.outputs['Fac'],g2.inputs[0]);Lk(g2.outputs[0],mu.inputs[1]);m2=N('ShaderNodeMath');m2.operation='MULTIPLY';Lk(mu.outputs[0],m2.inputs[0]);m2.inputs[1].default_value=dens
    e=N('ShaderNodeEmission');e.inputs[0].default_value=(*bright,1);tp=N('ShaderNodeBsdfTransparent');mx=N('ShaderNodeMixShader');Lk(m2.outputs[0],mx.inputs[0]);Lk(tp.outputs[0],mx.inputs[1]);Lk(e.outputs[0],mx.inputs[2]);Lk(mx.outputs[0],t.nodes['Material Output'].inputs['Surface']);m.cycles.emission_sampling='NONE';return m
def card(cx,cy,cz,sx,sy,m):
    o=mesh('cl',[(cx-sx,cy-sy,cz),(cx+sx,cy-sy,cz),(cx+sx,cy+sy,cz),(cx-sx,cy+sy,cz)],[(0,1,2,3)],[(0,0),(1,0),(1,1),(0,1)]);o.data.materials.append(m);o.visible_shadow=False;return o
for k in range(9):
    f=k/13;br=np.array([1.15,.80,.56])*(1-f)*.7+np.array([1.55,1.28,1.02])*f;[card(cx,cy,14+k*.5,sx,sy,cloudmat(f'c{k}{cx}',.034,.555+.05*abs(f-.35),.30,br,2)) for cx,cy,sx,sy in((-190,150,230,110),(-170,-150,210,100),(75,110,70,60))]
mist=[]
mm=[cloudmat(f'm{k}',.55,.25,.30,(1.15,1.05,.96),5+k*.05,.5) for k in range(1)]
def bb(x,y,z,s,m):
    o=mesh('mist',[(-s,-s,0),(s,-s,0),(s,s,0),(-s,s,0)],[(0,1,2,3)],[(0,0),(1,0),(1,1),(0,1)]);o.location=(x,y,z);o.data.materials.append(m);o.visible_shadow=False;o.rotation_mode='QUATERNION';mist.append(o)
rs=np.random.RandomState(4)
for k in range(16):bb(-.4-k*.10+rs.normal(0,.5),.7+k*.13+rs.normal(0,.5),1.2+k*.32,1.3+k*.13,mm[0])
# light. The lowest strip of sky melts into the same haze as the land.
W=D.worlds.new('w');S.world=W;W.use_nodes=True;t=W.node_tree;bg=t.nodes['Background'];e=t.nodes.new('ShaderNodeTexEnvironment');e.image=sk;mp=t.nodes.new('ShaderNodeMapping');tc=t.nodes.new('ShaderNodeTexCoord');t.links.new(tc.outputs['Generated'],mp.inputs[0]);t.links.new(mp.outputs[0],e.inputs[0]);mp.inputs['Rotation'].default_value=(0,0,SROT)
N=t.nodes.new;Lk=t.links.new;h2=N('ShaderNodeTexEnvironment');h2.image=HI;fl=N('ShaderNodeVectorMath');fl.operation='MULTIPLY';Lk(tc.outputs['Generated'],fl.inputs[0]);fl.inputs[1].default_value=(1,1,0);Lk(fl.outputs[0],(m2:=N('ShaderNodeMapping')).inputs[0]);m2.inputs['Rotation'].default_value=(0,0,SROT);Lk(m2.outputs[0],h2.inputs[0]);sc=N('ShaderNodeVectorMath');sc.operation='SCALE';sc.inputs['Scale'].default_value=.96;Lk(h2.outputs[0],sc.inputs[0]);mi=N('ShaderNodeVectorMath');mi.operation='MINIMUM';mi.inputs[1].default_value=(2.2,1.7,1.2);Lk(sc.outputs[0],mi.inputs[0])
sp=N('ShaderNodeSeparateXYZ');Lk(tc.outputs['Generated'],sp.inputs[0]);el=N('ShaderNodeMapRange');el.interpolation_type='SMOOTHERSTEP';el.inputs[1].default_value=-.01;el.inputs[2].default_value=.16;Lk(sp.outputs[2],el.inputs[0]);bl=N('ShaderNodeMix');bl.data_type='RGBA';Lk(el.outputs[0],bl.inputs[0]);Lk(mi.outputs[0],bl.inputs[6]);Lk(e.outputs[0],bl.inputs[7]);Lk(bl.outputs[2],bg.inputs[0])
sl=D.lights.new('sun','SUN');sl.energy=6;sl.angle=.03;sl.color=(1,.76,.50);so=D.objects.new('sun',sl);C.objects.link(so);so.rotation_mode='QUATERNION';so.rotation_quaternion=V((0,0,1)).rotation_difference(SUN)
cam=D.objects.new('cam',D.cameras.new('cam'));C.objects.link(cam);S.camera=cam;cd=cam.data;cd.clip_end=20000;cd.clip_start=.1;cam.rotation_mode='QUATERNION';cd.sensor_fit='VERTICAL';cd.sensor_height=24;cd.lens=24/(2*math.tan(math.radians(46 if wide else 72)/2))
if wide:cd.shift_x=-.10
else:cd.shift_y=-.06
TW=json.load(open(A+'sat/big/towns.json'))
def state(p):
    i=0 if p<K[1][0] else 1;a,b=K[i],K[i+1];t=lin(a[0],b[0],p)
    # one smooth curve through the three keys
    q=lambda k:V([np.interp(p,[c[0] for c in K],[c[k][n] for c in K]) for n in range(3)])
    P0,P1,P2=(V(c[1]) for c in K);Q0,Q1,Q2=(V(c[2]) for c in K);u=1-(1-p)**1.7;bz=lambda A_,B_,C_:A_*(1-u)**2+B_*2*u*(1-u)+C_*u*u
    pos=bz(P0,P1,P2);look=bz(Q0,Q1,Q2)
    if not wide:look=look+V((0,0,-10*u))
    d=(look-pos).normalized();r=d.cross(V((0,0,1))).normalized();cam.location=pos;cam.rotation_quaternion=Matrix((r,r.cross(d),-d)).transposed().to_quaternion()
    for o in mist:o.rotation_quaternion=cam.rotation_quaternion
def proj(e,n):
    ix=int((e-L)/(R_-L)*(w-1));iy=int((T-n)/(T-B)*(h-1));q=cam.matrix_world.inverted()@V(((e-OX)/100,(n-OY)/100,float(z[iy,ix]-curv[iy,ix])/100));f=cd.lens/24;W_,H_=(1280,720) if wide else (720,1280);M_=max(W_,H_)
    return [round((W_/2-cd.shift_x*M_+q.x/-q.z*f*H_)/W_,4),round((H_/2+cd.shift_y*M_-q.y/-q.z*f*H_)/H_,4)] if q.z<0 else None
r=S.render;r.engine='CYCLES';c=S.cycles;c.samples=spp;c.use_denoising=True;c.max_bounces=3;c.transparent_max_bounces=32;c.use_light_tree=False;r.use_persistent_data=True;r.resolution_x,r.resolution_y=(1280,720) if wide else (720,1280);r.resolution_percentage=pct;r.image_settings.media_type='IMAGE';r.image_settings.file_format='OPEN_EXR';r.image_settings.color_mode='RGB';r.image_settings.color_depth='16'
os.makedirs(out,exist_ok=True);F_=range(*[int(x) for x in fr.split(':')]) if ':' in fr else [int(x) for x in fr.split(',')];TJ={}
for f in F_:
    state(f/(NF-1));bpy.context.view_layer.update();fn=f'{out}/{f:04d}.exr';s=cam.matrix_world.inverted()@(cam.location+SUN*1000);json.dump(dict(sun=list(s),lens=cd.lens,sx=cd.shift_x,sy=cd.shift_y,towns={k:proj(*v) for k,v in TW.items()}),open(fn[:-4]+'.json','w'))
    if os.path.exists(fn):continue
    t=time.time();r.filepath=f'{out}/part.exr';bpy.ops.render.render(write_still=True);os.rename(r.filepath,fn);print('frame',f,round(time.time()-t,1),flush=True)
