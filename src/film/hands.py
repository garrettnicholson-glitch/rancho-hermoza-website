# Bare working hands: skinned mesh with bending fingers and a skin material. Needs hand/hand.npz + skin.png from hand.py.
import bpy,math,numpy as np
from mathutils import Vector as V,Matrix
def skin(path):
    m=bpy.data.materials.new('skin');m.use_nodes=True;t=m.node_tree;N=t.nodes.new;L=t.links.new;b=t.nodes['Principled BSDF']
    x=N('ShaderNodeTexImage');x.image=bpy.data.images.load(path);h=N('ShaderNodeHueSaturation');h.inputs[0].default_value=.497;h.inputs[1].default_value=1.02;h.inputs[2].default_value=.80;L(x.outputs[0],h.inputs['Color'])
    tc=N('ShaderNodeTexCoord');at=N('ShaderNodeAttribute');at.attribute_name='rest'
    # sawdust and bark dirt in blotches
    n=N('ShaderNodeTexNoise');n.inputs['Scale'].default_value=38;n.inputs['Detail'].default_value=7;n.inputs['Roughness'].default_value=.68;L(at.outputs['Vector'],n.inputs['Vector'])
    r=N('ShaderNodeMapRange');r.inputs[1].default_value=.50;r.inputs[2].default_value=.72;r.inputs[4].default_value=.55;L(n.outputs[0],r.inputs[0])
    mx=N('ShaderNodeMix');mx.data_type='RGBA';mx.inputs['B'].default_value=(.10,.062,.038,1);L(r.outputs[0],mx.inputs['Factor']);L(h.outputs[0],mx.inputs['A']);L(mx.outputs['Result'],b.inputs['Base Color'])
    b.inputs['Roughness'].default_value=.52;b.inputs['Subsurface Weight'].default_value=.12;b.inputs['Subsurface Radius'].default_value=(1,.35,.2);b.inputs['Subsurface Scale'].default_value=.004;b.inputs['Specular IOR Level'].default_value=.4
    # pores and fine creases
    vo=N('ShaderNodeTexVoronoi');vo.inputs['Scale'].default_value=700;L(at.outputs['Vector'],vo.inputs['Vector']);n2=N('ShaderNodeTexNoise');n2.inputs['Scale'].default_value=170;n2.inputs['Detail'].default_value=5;L(at.outputs['Vector'],n2.inputs['Vector'])
    bw=N('ShaderNodeRGBToBW');L(x.outputs[0],bw.inputs[0])
    b1=N('ShaderNodeBump');b1.inputs['Distance'].default_value=.0022;b1.inputs['Strength'].default_value=.8;L(bw.outputs[0],b1.inputs['Height'])
    b2=N('ShaderNodeBump');b2.inputs['Distance'].default_value=.0005;b2.inputs['Strength'].default_value=.5;L(n2.outputs[0],b2.inputs['Height']);L(b1.outputs[0],b2.inputs['Normal'])
    b3=N('ShaderNodeBump');b3.inputs['Distance'].default_value=.0002;b3.inputs['Strength'].default_value=.35;L(vo.outputs[0],b3.inputs['Height']);L(b2.outputs[0],b3.inputs['Normal']);L(b3.outputs[0],b.inputs['Normal']);return m
class Hand:
    def __init__(s,side,parent,d,mat,scale=1.08): # side 1 right, -1 left
        z=np.load(d+'/hand.npz');s.s=side;s.v=z['v']*scale;s.w=z['w'];s.head=z['head']*scale;s.tail=z['tail']*scale;s.n=list(z['names']);f=z['f'];uv=z['uv']
        if side<0:f=f[:,::-1];uv=uv[:,::-1]
        m=bpy.data.meshes.new('hand');m.from_pydata((s.v*[side,1,1]).tolist(),[],f.tolist());m.uv_layers.new().data.foreach_set('uv',uv.reshape(-1,2).astype(np.float32).ravel());m.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
        a=m.attributes.new('rest','FLOAT_VECTOR','POINT');a.data.foreach_set('vector',(s.v+[0,side*.3,0]).astype(np.float32).ravel());m.materials.append(mat)
        o=bpy.data.objects.new('hand',m);bpy.context.scene.collection.objects.link(o);o.parent=parent;o.rotation_mode='QUATERNION';q=o.modifiers.new('s','SUBSURF');q.levels=q.render_levels=2;s.o=o
    def bend(s,k,th=.5,spread=0,each=(1,1,1,1)): # k: finger curl, th: thumb across the palm
        P=np.repeat(np.eye(4)[None],len(s.n),0)
        def rot(p,ax,a):
            M=np.array(Matrix.Translation(V(p))@Matrix.Rotation(a,4,V(ax))@Matrix.Translation(-V(p)));return M
        for f in range(2,6):
            c=np.eye(4);j=[s.n.index(f'finger{f}-{i}.R') for i in(1,2,3)]
            for i,m in zip(j,(.72,1.05,.62)):
                y=s.tail[i]-s.head[i];y/=np.linalg.norm(y);x=np.cross(y,[0,0,1]);x/=np.linalg.norm(x)
                if i==j[0]:c=c@rot(s.head[i],(0,0,1),-spread*(f-3.4)*.09)
                c=c@rot(s.head[i],x,-k*m*each[f-2]);P[i]=c
        j=[s.n.index(f'finger1-{i}.R') for i in(1,2,3)];c=rot(s.head[j[0]],(0,1,0),-th*.75)@rot(s.head[j[0]],(0,0,1),-th*.25);P[j[0]]=c
        for i,m in zip(j[1:],(.45,.6)):
            y=s.tail[i]-s.head[i];y/=np.linalg.norm(y);x=np.cross(y,[-.75,0,.65]);x/=np.linalg.norm(x);c=c@rot(s.head[i],x,-th*m);P[i]=c
        h=np.concatenate([s.v,np.ones((len(s.v),1))],1);q=np.einsum('nb,bij,nj->ni',s.w,P,h)[:,:3]*[s.s,1,1];s.o.data.vertices.foreach_set('co',q.astype(np.float32).ravel());s.o.data.update()
