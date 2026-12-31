# sharpens film frames with Real-ESRGAN (general x4 v3), then brings them to the delivery size
# usage: up.py <in glob dir> <out dir> <width> <height> [denoise 0..1] [shard/total] [threads]
import sys,os,glob,zipfile,pickle,numpy as np,time
from PIL import Image
import openvino as ov, openvino.opset13 as op
D=os.environ.get('SRMODEL','.')+'/' # folder with realesr-general-x4v3.pth and realesr-general-wdn-x4v3.pth (Real-ESRGAN v0.2.5.0 release)
def weights(fn): # reads only plain number arrays from the file
    z=zipfile.ZipFile(fn);root=z.namelist()[0].split('/')[0]
    class U(pickle.Unpickler):
        def find_class(s,m,n):
            if n=='_rebuild_tensor_v2':return lambda st,off,size,stride,*a:st[off:off+int(np.prod(size))].reshape(size)
            if n=='OrderedDict':
                import collections;return collections.OrderedDict
            if n in('FloatStorage','HalfStorage'):return {'FloatStorage':np.float32,'HalfStorage':np.float16}[n]
            raise pickle.UnpicklingError(m+n)
        def persistent_load(s,p):return np.frombuffer(z.read(f'{root}/data/{p[2]}'),p[1])
    d=U(z.open(root+'/data.pkl')).load();return d.get('params',d)
def model(dn,h,w,th):
    a,b=(weights(D+f) for f in('realesr-general-x4v3.pth','realesr-general-wdn-x4v3.pth'));W={k:(a[k]*dn+b[k]*(1-dn)).astype(np.float32) for k in a}
    x=op.parameter([1,3,h,w],np.float32);y=x;n=max(int(k.split('.')[1]) for k in W)
    for i in range(n+1):
        k=W[f'body.{i}.weight']
        if k.ndim==4:y=op.add(op.convolution(y,op.constant(k),[1,1],[1,1],[1,1],[1,1]),op.constant(W[f'body.{i}.bias'].reshape(1,-1,1,1)))
        else:y=op.prelu(y,op.constant(k))
    y=op.depth_to_space(y,'depth_first',4);r=op.interpolate(x,op.constant(np.array([h*4,w*4],np.int64)),'nearest','sizes',axes=op.constant(np.array([2,3],np.int64)),coordinate_transformation_mode='asymmetric',nearest_mode='floor')
    return ov.Core().compile_model(ov.Model([op.add(y,r)],[x]),'CPU',{'INFERENCE_NUM_THREADS':th,'PERFORMANCE_HINT':'LATENCY'})
if __name__=='__main__':
    i,o,w,h=sys.argv[1:5];w,h=int(w),int(h);dn=float(sys.argv[5]) if len(sys.argv)>5 else .5;q,t=map(int,(sys.argv[6] if len(sys.argv)>6 else '0/1').split('/'));th=int(sys.argv[7]) if len(sys.argv)>7 else 4
    os.makedirs(o,exist_ok=True);m=None
    for f in sorted(glob.glob(i+'/*.png'))[q::t]:
        g=f'{o}/{os.path.basename(f)}'
        if os.path.exists(g):continue
        x=np.asarray(Image.open(f).convert('RGB'),np.float32).transpose(2,0,1)[None]/255
        if m is None:m=model(dn,*x.shape[2:],th)
        s=time.time();y=m(x)[0][0].transpose(1,2,0);Image.fromarray((np.clip(y,0,1)*255+.5).astype(np.uint8)).resize((w,h),Image.LANCZOS).save(g+'.tmp','PNG',compress_level=1);os.rename(g+'.tmp',g);print(os.path.basename(f),round(time.time()-s,1),flush=True)
