import {Scene,PerspectiveCamera,WebGLRenderer,Fog,HemisphereLight,DirectionalLight,Group,Mesh,InstancedMesh,MeshStandardMaterial,MeshPhysicalMaterial,MeshBasicMaterial,CylinderGeometry,BoxGeometry,PlaneGeometry,CapsuleGeometry,TorusGeometry,SphereGeometry,CircleGeometry,TubeGeometry,CatmullRomCurve3,BufferGeometry,Float32BufferAttribute,CanvasTexture,TextureLoader,RepeatWrapping,SRGBColorSpace,Vector3,Vector2,Matrix4,Quaternion,Object3D,Color,Raycaster,DoubleSide,BackSide,PCFSoftShadowMap,ACESFilmicToneMapping,EquirectangularReflectionMapping,PMREMGenerator,LoadingManager} from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import HL from './left.glb';
import HR from './right.glb';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';

const $=s=>document.querySelector(s), ride=$('#ride'), cv=$('#cv');
const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)), smooth=(a,b,x)=>{x=clamp((x-a)/(b-a));return x*x*(3-2*x)}, lin=(a,b,x)=>clamp((x-a)/(b-a));
let seed=11;const rnd=()=>{seed=(seed*16807)%2147483647;return seed/2147483647}, rr=(a,b)=>a+(b-a)*rnd();
const V=(x,y,z)=>new Vector3(x,y,z), UP=V(0,1,0), DIR='assets/3d/';
const flat=()=>document.documentElement.classList.add('flat');

async function start(){
const small=Math.min(innerWidth,innerHeight)<600;
const R=new WebGLRenderer({canvas:cv,antialias:true,powerPreference:'high-performance'});
R.setPixelRatio(Math.min(devicePixelRatio,small?1.5:1.75));R.shadowMap.enabled=true;R.shadowMap.type=PCFSoftShadowMap;R.toneMapping=ACESFilmicToneMapping;R.toneMappingExposure=1.12;
const S=new Scene(), cam=new PerspectiveCamera(55,1,.05,900);S.add(cam);S.fog=new Fog('#b8b08e',55,420);
/* files */
const bar=$('#load'),lm=new LoadingManager();lm.onProgress=(u,n,t)=>{bar.textContent=`Loading the climb: ${n} of ${t}`};
const tl=new TextureLoader(lm),gl=new GLTFLoader(lm);
const get=(f,col=true,rx=0,ry=rx)=>tl.loadAsync(DIR+f).then(t=>{if(col)t.colorSpace=SRGBColorSpace;t.anisotropy=8;if(rx){t.wrapS=t.wrapT=RepeatWrapping;t.repeat.set(rx,ry)}return t});
const [skyT,barkC,barkN,barkA,grassC,woodC,oak,ash,aspen,gL,gR]=await Promise.all([get(small||R.capabilities.maxTextureSize<4096?'sky-2k.jpg':'sky-4k.jpg'),get('bark.jpg',true,1),get('bark-n.jpg',false,1),get('bark-ao.jpg',false,1),get('grass.jpg',true,130),get('wood.jpg',true,1),get('oak.webp'),get('ash.webp'),get('aspen.webp'),gl.parseAsync(HL.buffer,''),gl.parseAsync(HR.buffer,'')]);
/* photo sky, lights the scene too */
skyT.mapping=EquirectangularReflectionMapping;const pm=new PMREMGenerator(R);S.environment=pm.fromEquirectangular(skyT).texture;S.environmentIntensity=1.25;
S.background=skyT;
const SUN=V(.86,.4,.32).normalize(), turn=.27;S.backgroundRotation.y=S.environmentRotation.y=turn;
S.add(new HemisphereLight('#cfe0f5','#6a6a3c',.75));
const sun=new DirectionalLight('#ffd6a0',5);sun.position.copy(SUN).multiplyScalar(40);sun.castShadow=true;
sun.shadow.mapSize.setScalar(small?1024:3072);Object.assign(sun.shadow.camera,{left:-20,right:20,top:18,bottom:-16,near:1,far:90});sun.shadow.bias=-.0005;sun.shadow.normalBias=.03;sun.shadow.radius=3;S.add(sun);

const M=(color,o={})=>new MeshStandardMaterial({color,roughness:.8,...o});
const add=(g,m,x=0,y=0,z=0,p=S,sh=true)=>{const o=new Mesh(g,m);o.position.set(x,y,z);o.castShadow=sh;o.receiveShadow=true;p.add(o);return o};
const box=(w,h,d,m,x,y,z,p)=>add(new BoxGeometry(w,h,d),m,x,y,z,p);
const rbox=(w,h,d,m,x,y,z,p,r=.05)=>add(new RoundedBoxGeometry(w,h,d,4,Math.min(r,w/2.1,h/2.1,d/2.1)),m,x,y,z,p);
const tex=(w,h,f,rx=1,ry=1,col=true)=>{const c=document.createElement('canvas');c.width=w;c.height=h;f(c.getContext('2d'),w,h);const t=new CanvasTexture(c);t.wrapS=t.wrapT=RepeatWrapping;t.repeat.set(rx,ry);if(col)t.colorSpace=SRGBColorSpace;t.anisotropy=8;return t};
const barkM=M('#fff',{map:barkC,normalMap:barkN,aoMap:barkA,roughness:.95,normalScale:new Vector2(1.7,1.7),envMapIntensity:.8});
const ring=tex(1024,1024,c=>{const g=c.createRadialGradient(512,512,0,512,512,512);g.addColorStop(0,'#a8743f');g.addColorStop(.35,'#cf9f63');g.addColorStop(.86,'#e2bd86');g.addColorStop(.93,'#c79a63');g.addColorStop(1,'#4b3423');c.fillStyle=g;c.fillRect(0,0,1024,1024);for(let r=6;r<480;r+=rr(6,15)){c.strokeStyle=`rgba(112,66,30,${rr(.18,.5)})`;c.lineWidth=rr(1,3.4);c.beginPath();const a=rnd()*6;for(let t=0;t<=6.3;t+=.1){const q=r*(1+.025*Math.sin(t*3+a*.1)+.012*Math.sin(t*7+r*.02));c.lineTo(512+q*Math.cos(t),512+q*Math.sin(t))}c.stroke()}for(let i=0;i<9;i++){const a=rnd()*6.28,l=rr(120,430);c.strokeStyle='rgba(58,32,16,.65)';c.lineWidth=rr(1,4);c.beginPath();c.moveTo(512,512);c.lineTo(512+l*Math.cos(a)+rr(-9,9),512+l*Math.sin(a));c.stroke()}for(let i=0;i<5000;i++){c.fillStyle=`rgba(${rnd()<.5?'255,226,170':'96,58,28'},.13)`;c.fillRect(rnd()*1024,rnd()*1024,rr(1,14),1.5)}});
const ringM=M('#fff',{map:ring,bumpMap:ring,bumpScale:1.5,roughness:.9}), logM=[barkM,ringM,ringM];
/* lawn: real grass texture that melts into the photo's own field */
const lawnA=tex(512,512,c=>{const g=c.createRadialGradient(256,256,120,256,256,254);g.addColorStop(0,'#fff');g.addColorStop(1,'#000');c.fillStyle=g;c.fillRect(0,0,512,512)},1,1,false);
const blot=tex(512,512,c=>{c.fillStyle='#8d8a52';c.fillRect(0,0,512,512);for(let i=0;i<700;i++){const x=rnd()*512,y=rnd()*512,r=rr(8,46),g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,`rgba(${['150,140,78','96,112,58','168,146,88','84,104,52'][i&3]},.4)`);g.addColorStop(1,'rgba(0,0,0,0)');for(const X of[-512,0,512])for(const Y of[-512,0,512]){c.save();c.translate(X,Y);c.fillStyle=g;c.fillRect(x-r,y-r,r*2,r*2);c.restore()}}},1,1);
{const m=M('#fff',{map:grassC,alphaMap:lawnA,transparent:true,roughness:1,envMapIntensity:.6});m.onBeforeCompile=s=>{s.uniforms.blot={value:blot};s.fragmentShader='uniform sampler2D blot;\n'+s.fragmentShader.replace('#include <map_fragment>','#include <map_fragment>\n diffuseColor.rgb*=texture2D(blot,vAlphaMapUv*7.).rgb*3.6;')};const g=add(new CircleGeometry(150,64),m,0,0,0,S,false);g.rotation.x=-Math.PI/2;g.renderOrder=-1}
const asph=tex(512,512,c=>{c.fillStyle='#77746f';c.fillRect(0,0,512,512);for(let i=0;i<26000;i++){const v=rnd()*110+60|0;c.fillStyle=`rgba(${v},${v},${v-4},.5)`;c.fillRect(rnd()*512,rnd()*512,rr(1,3),rr(1,3))}},3,16);
const drive=box(6.5,.05,40,M('#a7a29a',{map:asph,bumpMap:asph,bumpScale:1.2,roughness:.95}),-10,.012,13);drive.castShadow=false;

const D=new Object3D();let lawn;
const between=(o,a,b)=>{const d=b.clone().sub(a),l=d.length();o.position.copy(a).addScaledVector(d,.5);o.quaternion.setFromUnitVectors(UP,d.normalize());o.scale.y=l};
/* ---- tree builder: tapered curved branches + leaf sprigs ---- */
const maker=()=>({p:[],n:[],u:[],i:[],lp:[],ln:[],lu:[],li:[]});
function tube(o,pts,rad,sides){const base=o.p.length/3,t=V(0,0,0),a=V(0,0,0),b=V(0,0,0),q=V(0,0,0);let run=rnd();const f=V(.3,.1,.95).normalize();
 pts.forEach((c,k)=>{t.subVectors(pts[Math.min(k+1,pts.length-1)],pts[Math.max(k-1,0)]).normalize();a.crossVectors(t,f);if(a.lengthSq()<.01)a.set(1,0,0);a.normalize();b.crossVectors(t,a);if(k)run+=c.distanceTo(pts[k-1])/1.05;
  for(let s=0;s<=sides;s++){const h=s/sides*6.2832;q.set(0,0,0).addScaledVector(a,Math.cos(h)).addScaledVector(b,Math.sin(h));o.p.push(c.x+q.x*rad[k],c.y+q.y*rad[k],c.z+q.z*rad[k]);o.n.push(q.x,q.y,q.z);o.u.push(s/sides*Math.max(1,Math.round(rad[k===0?0:0]*6)),run)}});
 const w=sides+1;for(let k=0;k<pts.length-1;k++)for(let s=0;s<sides;s++){const v=base+k*w+s;o.i.push(v,v+1,v+w,v+1,v+w+1,v+w)}}
const lq=new Quaternion(),lx=V(0,0,0),ly=V(0,0,0),lz=V(0,0,0);
function leaf(o,at,d,size,mid){ly.copy(d).add(V(rr(-.7,.7),rr(-.55,.6),rr(-.7,.7))).normalize();lx.set(rr(-1,1),rr(-1,1),rr(-1,1)).cross(ly).normalize();lz.crossVectors(lx,ly);const s=size*rr(.75,1.3),b=o.lp.length/3,n=at.clone().sub(mid).normalize().add(V(0,.35,0));
 for(const[u,v]of[[0,0],[1,0],[1,1],[0,1]]){const c=v*v*.18;o.lp.push(at.x+(lx.x*(u-.5)+ly.x*v+lz.x*c)*s,at.y+(lx.y*(u-.5)+ly.y*v+lz.y*c)*s,at.z+(lx.z*(u-.5)+ly.z*v+lz.z*c)*s);const m=n.clone().addScaledVector(lz,.35).addScaledVector(lx,(u-.5)*.5).normalize();o.ln.push(m.x,m.y,m.z);o.lu.push(u,v)}o.li.push(b,b+1,b+2,b,b+2,b+3)}
function grow(o,p,d,len,r,dep,c){const n=dep>1?6:4,pts=[p.clone()],rad=[r],dd=d.clone().normalize();for(let k=1;k<=n;k++){dd.add(V(rr(-1,1),rr(-.7,1),rr(-1,1)).multiplyScalar(c.bend)).add(V(0,c.lift,0)).normalize();pts.push(pts[k-1].clone().addScaledVector(dd,len/n));rad.push(r*(1-.62*k/n))}
 tube(o,pts,rad,dep>2?14:dep>1?9:5);
 if(dep<=1)for(let k=0;k<c.leaves;k++){const t=rr(.15,1)*n,j=Math.min(n-1,t|0);leaf(o,pts[j].clone().lerp(pts[j+1],t-j),dd,c.size,c.mid)}
 if(dep>0){const m=c.kids[dep]||3;for(let k=0;k<m;k++){const t=k==m-1?n:Math.max(1,Math.round(rr(c.from||.35,1)*n)),at=pts[t],s=V(rr(-1,1),rr(-.45,.8),rr(-1,1)).normalize();grow(o,at,dd.clone().multiplyScalar(k==m-1?1.2:.6).add(s.multiplyScalar(.85)),len*rr(.5,.72),rad[t]*rr(.6,.85),dep-1,c)}}}
const geo=(p,n,u,i)=>{const g=new BufferGeometry();g.setAttribute('position',new Float32BufferAttribute(p,3));g.setAttribute('normal',new Float32BufferAttribute(n,3));g.setAttribute('uv',new Float32BufferAttribute(u,2));g.setIndex(i);return g};
const wood=o=>geo(o.p,o.n,o.u,o.i),foil=o=>geo(o.lp,o.ln,o.lu,o.li);
const leafMat=(t,c,g)=>{const m=M(c,{map:t,side:DoubleSide,alphaTest:.42,alphaToCoverage:true,roughness:.62,emissive:new Color(g),emissiveMap:t,emissiveIntensity:.5,envMapIntensity:.45});m.onBeforeCompile=s=>{s.uniforms.uT=wind;s.vertexShader='uniform float uT;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n float wv=sin(uT*1.6+position.x*1.3+position.y*.9)*.5+sin(uT*2.7+position.z*2.1)*.5;transformed+=vec3(wv*.035,wv*.018,wv*.03)*uv.y;');s.fragmentShader=s.fragmentShader.replace('#include <normal_fragment_begin>','vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;float faceDirection=1.;')};return m};
const wind={value:0},oakM=leafMat(oak,'#aab04e','#4a5a10'),ashM=leafMat(ash,'#a3ad52','#3f5210'),aspM=leafMat(aspen,'#c99a48','#5a3408');
/* background trees */
[[oakM,26,7],[ashM,24,29],[aspM,9,53]].forEach(([m,count,sd])=>{seed=sd*977;const o=maker(),c={bend:.16,lift:.05,leaves:small?9:15,size:1.25,mid:V(0,6,0),kids:[0,4,5,7],from:.3};tube(o,[V(0,-.2,0),V(.05,1.6,0),V(0,3.2,.05)],[.3,.22,.18],9);grow(o,V(0,3,0),V(0,1,0),5.2,.18,3,c);
 const t=new InstancedMesh(wood(o),barkM,count),l=new InstancedMesh(foil(o),m,count),col=new Color;for(let i=0;i<count;i++){let x,z,d,a;do{a=rnd()*6.283;d=rr(21,105);x=Math.cos(a)*d;z=Math.sin(a)*d}while((x<-4&&x>-16&&z>-10)||(z>0&&d<34)||(x>12&&Math.abs(z-x*.33)<x*.32)||(Math.abs(x-7)<8&&z>-15));D.position.set(x,0,z);D.rotation.set(0,rnd()*6,0);D.scale.setScalar(rr(.75,1.45));D.updateMatrix();t.setMatrixAt(i,D.matrix);l.setMatrixAt(i,D.matrix);l.setColorAt(i,col.setHSL(rr(.13,.2),.35,rr(.6,.9)))}
 t.castShadow=l.castShadow=false;l.receiveShadow=false;S.add(t,l)});
/* houses */
const siding=tex(512,512,c=>{c.fillStyle='#fff';c.fillRect(0,0,512,512);for(let y=0;y<512;y+=64){const g=c.createLinearGradient(0,y,0,y+64);g.addColorStop(0,'#8d8a84');g.addColorStop(.1,'#e9e6df');g.addColorStop(.92,'#fff');g.addColorStop(1,'#6e6a64');c.fillStyle=g;c.fillRect(0,y,512,64)}for(let i=0;i<2600;i++){c.fillStyle=`rgba(90,84,70,${rr(.02,.09)})`;c.fillRect(rnd()*512,rnd()*512,rr(8,70),1)}});
const shingle=tex(1024,1024,c=>{c.fillStyle='#4a3f3a';c.fillRect(0,0,1024,1024);for(let y=0;y<16;y++)for(let x=-1;x<13;x++){const v=rr(.72,1.12),X=x*85+(y&1)*42+rr(-3,3);c.fillStyle=`rgb(${106*v|0},${86*v|0},${76*v|0})`;c.fillRect(X,y*64+4,82,60);c.fillStyle='rgba(18,12,10,.6)';c.fillRect(X,y*64+58,85,6)}for(let i=0;i<60000;i++){const v=rnd()*160|0;c.fillStyle=`rgba(${v},${v},${v},.22)`;c.fillRect(rnd()*1024,rnd()*1024,2,2)}});
function house(x,z,ry,wall,tint,s=1,near){const g=new Group();g.position.set(x,0,z);g.rotation.y=ry;g.scale.setScalar(s);S.add(g);
 const sm=(rx,ry2)=>{const t=siding.clone();t.repeat.set(rx,ry2);return M(wall,{map:t,bumpMap:t,bumpScale:1.4,roughness:.72})},st=shingle.clone();st.repeat.set(.55,.55);const r=M(tint,{map:st,bumpMap:st,bumpScale:3,roughness:.95,side:DoubleSide}),tr=M('#eeeae0',{roughness:.55}),glass=new MeshPhysicalMaterial({color:'#1c262b',roughness:.06,metalness:.1,envMapIntensity:2.2});
 const w=sm(3,3.4),w2=sm(2,3.4);const b=add(new BoxGeometry(8,3.2,6),[w2,w2,w,w,w,w],0,1.6,0,g);
 const slope=(sg)=>{const q=add(new BoxGeometry(9.1,.14,4.55),r,0,4.32,sg*1.78,g);q.rotation.x=sg*.62;const u=q.geometry.attributes.uv,p=q.geometry.attributes.position;for(let i=0;i<u.count;i++)u.setXY(i,p.getX(i)*.55,p.getZ(i)*.55*-sg);return q};slope(1);slope(-1);
 for(const e of[-4,4]){const t=new BufferGeometry();t.setAttribute('position',new Float32BufferAttribute([e,3.2,3,e,3.2,-3,e,5.5,0],3));t.setAttribute('uv',new Float32BufferAttribute([0,0,2,0,1,2.4],2));t.computeVertexNormals();const m=w2.clone();m.side=DoubleSide;add(t,m,0,0,0,g)}
 box(9.1,.2,.1,tr,0,2.98,3.62,g);const gut=add(new CylinderGeometry(.075,.075,9.2,10),tr,0,3.08,3.72,g);gut.rotation.z=Math.PI/2;for(const e of[-3.96,3.96]){box(.14,3.2,.14,tr,e,1.6,2.98,g)}
 const win=(X,Y,W,H)=>{box(W+.26,H+.26,.12,tr,X,Y,3.03,g);box(W,H,.05,glass,X,Y,3.09,g);if(near){box(W*.2,H,.02,M('#d9d2c0'),X-W*.38,Y,3.118,g);box(W*.2,H,.02,M('#d9d2c0'),X+W*.38,Y,3.118,g)}box(.05,H,.08,tr,X,Y,3.1,g);box(W,.05,.08,tr,X,Y,3.1,g);box(W+.4,.08,.24,tr,X,Y-H/2-.14,3.1,g)};
 win(-2.5,1.75,1.5,1.2);win(2.5,1.75,1.5,1.2);
 if(near){box(1.24,2.36,.1,tr,0,1.4,3.03,g);const dm=M('#27463a',{roughness:.42});box(1,2.14,.1,dm,0,1.36,3.07,g);for(const a of[-.22,.22])for(const y of[.85,1.75])box(.32,.62,.05,M('#1f3a30',{roughness:.45}),a,y,3.13,g);add(new SphereGeometry(.045,14,10),M('#caa45a',{metalness:1,roughness:.25}),.38,1.3,3.18,g);
  const con=M('#b0a99c',{map:asph,roughness:.95});box(2.6,.28,1.5,con,0,.14,3.75,g);box(2.2,.14,.5,con,0,.07,4.7,g);const br=tex(256,256,c=>{c.fillStyle='#b8aa9c';c.fillRect(0,0,256,256);for(let y=0;y<8;y++)for(let x=-1;x<5;x++){const v=rr(.75,1.1);c.fillStyle=`rgb(${138*v|0},${72*v|0},${56*v|0})`;c.fillRect(x*64+(y&1)*32+2,y*32+2,60,28)}},1,2);box(.9,2.2,.9,M('#fff',{map:br,bumpMap:br,bumpScale:2}),2.3,5,-.9,g);box(1.05,.14,1.05,con,2.3,6.15,-.9,g);
  for(const a of[-3.4,-1.9,1.8,3.3]){seed=a*1e4+9e4|0;const o=maker(),c={bend:.3,lift:.1,leaves:16,size:.34,mid:V(0,.4,0),kids:[0,5,6]};grow(o,V(0,0,0),V(0,1,0),.62,.03,2,c);add(wood(o),barkM,a,0,3.75,g);add(foil(o),ashM,a,0,3.75,g)}}}
house(7.2,-4.4,-.2,'#e9e2d0','#fff',1,true);
[[-26,-21,.3,'#c9d0cf','#c7ccd2'],[31,-24,-.4,'#d9cba9','#fff'],[-40,-50,.2,'#ddd6c8','#fff']].forEach(a=>house(...a));
/* real blades of grass */
{const P=[],N=[],C=[];for(let b=0;b<8;b++){const a=rnd()*6.28,q=rnd()*.13,x=Math.cos(a)*q,z=Math.sin(a)*q,h=rr(.05,.13),f=rnd()*6.28,w=rr(.0035,.006),lean=rr(.02,.11),cx=Math.cos(f),cz=Math.sin(f),L=[[0,0,1],[.55,.3,.8],[1,1,0]];const pt=(k,s)=>{const[y,l,ww]=L[k];P.push(x+cx*lean*l-cz*w*ww*s,y*h,z+cz*lean*l+cx*w*ww*s);N.push(cx*.25,1,cz*.25);const v=.34+y*.85;C.push(v*rr(.95,1.05),v,v*.62)};for(const[k,s]of[[0,-1],[0,1],[1,1],[0,-1],[1,1],[1,-1],[1,-1],[1,1],[2,0]])pt(k,s)}
const g=new BufferGeometry();g.setAttribute('position',new Float32BufferAttribute(P,3));g.setAttribute('normal',new Float32BufferAttribute(N,3));g.setAttribute('color',new Float32BufferAttribute(C,3));const n=small?9000:32000,m=new InstancedMesh(g,M('#fff',{vertexColors:true,side:DoubleSide,roughness:.75,envMapIntensity:.6}),n),col=new Color;for(let i=0;i<n;i++){let x,z;do{x=rr(-19,16);z=i%3?rr(-1,16):rr(-12,17)}while((x<-6.6&&x>-13.4&&z>-7)||(x>2.6&&x<11.6&&z>-8.2&&z<-.2));D.position.set(x,0,z);D.rotation.set(0,rnd()*6.28,0);D.scale.setScalar(rr(.6,1.45));D.updateMatrix();m.setMatrixAt(i,D.matrix);m.setColorAt(i,col.setHSL(rr(.16,.24),rr(.42,.62),rr(.2,.33)))}m.receiveShadow=true;S.add(m);lawn=m}
/* THE TREE */
const tree=new Group();S.add(tree);seed=424242;
{const g=new CylinderGeometry(.27,.55,12.4,96,150,true),p=g.attributes.position,u=g.attributes.uv;for(let i=0;i<p.count;i++){const x=p.getX(i),y=p.getY(i),z=p.getZ(i),a=Math.atan2(z,x),h=y+6.2,f=1+.035*Math.sin(a*3+h*.5)+.022*Math.sin(a*8+h*1.3)+.014*Math.sin(a*17-h*2.1)+(h<1.3?(1.3-h)**2*.5*(1+.55*Math.sin(a*5+1)):0);p.setXYZ(i,x*f+Math.sin(h*.35)*.05,y,z*f);u.setXY(i,u.getX(i)*3,u.getY(i)*11.5)}g.computeVertexNormals();add(g,barkM,0,6.2,0,tree)}
const crown=maker();{const c={bend:.15,lift:.05,leaves:small?9:17,size:.72,mid:V(0,14,-1),kids:[0,4,5,6],from:.35};[[0,12.15,0,.08,1,-.02,4.2,.275,3],[0,11.7,0,-1,.9,-.35,4,.18,3],[0,11.9,0,1,1,-.3,4,.18,3],[0,11.2,0,-.55,.55,-1,3.8,.15,2],[0,10.9,0,.6,.45,-1,3.6,.15,2],[0,12,0,-.2,1,.7,3.4,.15,2]].forEach(a=>grow(crown,V(...a.slice(0,3)),V(...a.slice(3,6)),a[6],a[7],a[8],c));add(wood(crown),barkM,0,0,0,tree);add(foil(crown),oakM,0,0,0,tree)}
/* limbs you cut */
function limb(y,ang,rise,len,sd){seed=sd;const o=new Group(),g=new Group();o.position.set(0,y,0);o.rotation.y=ang;o.add(g);const a=V(.95,rise*.13,0),mid=V(len*.55,rise*.7,0);
 const s=maker();tube(s,[V(-.05,-.22,0),V(.28,-.05,0),V(.6,.04,0),a],[.34,.235,.2,.19],20);add(wood(s),barkM,0,0,0,o);const face=add(new CircleGeometry(.187,40),ringM,a.x,a.y,0,o);face.rotation.set(0,Math.PI/2,0);
 const k=maker(),c={bend:.17,lift:.03,leaves:small?11:20,size:.6,mid:V(len*.75,rise*.6,0),kids:[0,4,5],from:.3},m2=V(len*.33,rise*.33,.07),e=V(len*.72,rise*.95,.1);tube(k,[a,m2,mid,e],[.19,.165,.14,.09],16);
 for(const[p,d,l,r]of[[e,V(1,.5,0),1.7,.08],[e,V(.6,.4,.9),1.5,.065],[mid,V(.5,.5,1),1.7,.075],[mid,V(.6,.3,-1),1.7,.075],[V(len*.62,rise*.82,.08),V(.3,1,-.2),1.4,.06]])grow(k,p,d,l,r,2,c);
 add(wood(k),barkM,0,0,0,g);add(foil(k),oakM,0,0,0,g);tree.add(o);const cap=add(new CircleGeometry(.187,40),ringM,a.x,a.y,0,g);cap.rotation.y=-Math.PI/2;g.userData={y,manual:0,on:false};return{o,g,mid,y,cuts:[face,cap]}}
const L1=limb(9,.1,1,5.4,5150), L2=limb(9.5,Math.PI-.1,1.2,4.9,8086);
const rt=tex(64,64,c=>{c.fillStyle='#d9601c';c.fillRect(0,0,64,64);c.lineWidth=9;for(let i=-64;i<128;i+=32){c.strokeStyle='#8c3a0c';c.beginPath();c.moveTo(i,0);c.lineTo(i+64,64);c.stroke();c.strokeStyle='rgba(255,196,120,.6)';c.beginPath();c.moveTo(i+16,0);c.lineTo(i+80,64);c.stroke()}},2,60);
const ropeM=M('#fff',{map:rt,bumpMap:rt,bumpScale:2,roughness:.85});const ropes=[0,1].map(()=>add(new CylinderGeometry(.011,.011,1,10),ropeM));const rt2=rt.clone();rt2.repeat.set(70,2);const lan=add(new TorusGeometry(.6,.013,10,90),M('#fff',{map:rt2,bumpMap:rt2,bumpScale:2,roughness:.85}));lan.rotation.x=Math.PI/2;
const line=add(new CylinderGeometry(.009,.009,1,8),ropeM);
/* stump + grindings */
const stump=new Group();S.add(stump);{const g=new CylinderGeometry(.55,.62,.6,90,16),p=g.attributes.position;for(let i=0;i<p.count;i++){const x=p.getX(i),y=p.getY(i),z=p.getZ(i),a=Math.atan2(z,x),h=y+.3,q=Math.hypot(x,z)>.5?1+.05*Math.sin(a*3)+.03*Math.sin(a*8)+Math.max(0,.6-h)**2*1.25*(1+.6*Math.sin(a*5+1)):1+.04*Math.sin(a*3);p.setXYZ(i,x*q,y,z*q)}const u=g.attributes.uv;g.computeVertexNormals();const bm=barkM.clone();for(const k of['map','normalMap','aoMap']){bm[k]=barkM[k].clone();bm[k].repeat.set(3,.55)}add(g,[bm,ringM,ringM],0,.3,0,stump)}
const mt=tex(512,512,c=>{c.fillStyle='#7d5836';c.fillRect(0,0,512,512);for(let i=0;i<9000;i++){c.save();c.translate(rnd()*512,rnd()*512);c.rotate(rnd()*6);c.fillStyle=['#c99b62','#a87745','#e0bb84','#6a4527'][i&3];c.fillRect(0,0,rr(3,15),rr(1.5,5));c.restore()}},3,2);
const mulch=add(new SphereGeometry(1.35,48,20),M('#fff',{map:mt,bumpMap:mt,bumpScale:5,roughness:1}),0,-.03,0);mulch.scale.y=.17;{const p=mulch.geometry.attributes.position;for(let i=0;i<p.count;i++){const a=Math.atan2(p.getZ(i),p.getX(i)),f=1+.1*Math.sin(a*3)+.06*Math.sin(a*7+1);p.setX(i,p.getX(i)*f);p.setZ(i,p.getZ(i)*f)}mulch.geometry.computeVertexNormals()}
const chips=new InstancedMesh(new BoxGeometry(.07,.012,.03),M('#d8ae76',{roughness:.95}),700);{for(let i=0;i<700;i++){const a=rnd()*6.28,d=Math.sqrt(rnd())*1.9;D.position.set(Math.cos(a)*d,.02+Math.max(0,1-d/1.35)*.17+rnd()*.03,Math.sin(a)*d);D.rotation.set(rr(-.6,.6),rnd()*6,rr(-.6,.6));D.scale.setScalar(rr(.4,1.3));D.updateMatrix();chips.setMatrixAt(i,D.matrix)}chips.receiveShadow=chips.castShadow=true;S.add(chips)}
const paint=(c,o={})=>new MeshPhysicalMaterial({color:c,roughness:.38,clearcoat:1,clearcoatRoughness:.12,metalness:.05,...o}),rubber=M('#191a1a',{roughness:.92}),steel=M('#aeb4b6',{metalness:.95,roughness:.32}),blackP=M('#1b1d1e',{roughness:.5});
const tyre=(r,w,x,y,z,p)=>{const g=new Group();g.position.set(x,y,z);p.add(g);const t=add(new TorusGeometry(r-w*.36,w*.36,18,44),rubber,0,0,0,g);t.scale.z=1.35;const h=add(new CylinderGeometry(r*.6,r*.6,w*.7,30),steel,0,0,0,g);h.rotation.x=Math.PI/2;for(const s of[-1,1]){const c=add(new CylinderGeometry(r*.24,r*.3,.06,20),blackP,0,0,s*w*.37,g);c.rotation.x=s*Math.PI/2;for(let i=0;i<8;i++)add(new SphereGeometry(r*.045,8,6),blackP,Math.cos(i*.785)*r*.42,Math.sin(i*.785)*r*.42,s*w*.36,g)}return g};
const grinder=new Group();S.add(grinder);{const o=paint('#d8571a');rbox(.7,.55,1.1,o,0,.82,-1.35,grinder,.1);rbox(.52,.32,.62,blackP,0,1.24,-1.3,grinder,.08);const ex=add(new CylinderGeometry(.035,.035,.35,14),steel,.2,1.5,-1.45,grinder);ex.rotation.z=.2;rbox(.13,.16,1.25,o,.0,.78,-.42,grinder,.04);for(const s of[-.28,.28]){const h=add(new CylinderGeometry(.018,.018,.95,12),blackP,s,1.25,-2.05,grinder);h.rotation.x=-.9}for(const x of[-.44,.44]){const w=tyre(.36,.2,x,.37,-1.42,grinder);w.rotation.y=Math.PI/2}const gd=add(new CylinderGeometry(.5,.5,.16,30,1,true,1.1,2.2),M('#d8571a',{side:DoubleSide,roughness:.4}),0,.66,.02,grinder);gd.rotation.set(0,0,Math.PI/2)}
const wheel=new Group();wheel.position.set(0,.62,.05);grinder.add(wheel);{const w=add(new CylinderGeometry(.4,.4,.07,48),steel,0,0,0,wheel);w.rotation.z=Math.PI/2;for(let i=0;i<14;i++){const a=i*.4488,t=box(.13,.075,.075,M('#8d8168',{metalness:.9,roughness:.4}),i&1?.03:-.03,Math.cos(a)*.42,Math.sin(a)*.42,wheel);t.rotation.x=-a}}
/* TRUCK */
const truck=new Group();truck.position.set(-10,0,4.6);truck.rotation.y=-.38;S.add(truck);
{const w=paint('#e9e8e3'),k=blackP,g=new MeshPhysicalMaterial({color:'#12191c',roughness:.05,envMapIntensity:2.2}),st=paint('#24332c',{roughness:.5});
const pl=()=>{const t=woodC.clone();t.repeat.set(1,.125);t.offset.set(rnd(),(rnd()*8|0)/8);return M('#a98d6c',{map:t,bumpMap:t,bumpScale:1.5,roughness:.85})};
box(6.7,.2,.16,k,-.4,.78,-.42,truck);box(6.7,.2,.16,k,-.4,.78,.42,truck);
rbox(1.75,1.15,2.1,w,-2.65,1.42,0,truck,.12);rbox(1.55,.85,1.92,w,-2.62,2.24,0,truck,.2);rbox(1.35,.72,2.08,w,-4.05,1.32,0,truck,.16);
const ws=rbox(.06,.66,1.66,g,-3.42,2.2,0,truck,.03);ws.rotation.z=-.16;for(const z of[-1,1]){rbox(.95,.5,.04,g,-2.65,2.26,z*.955,truck,.05);rbox(.16,.035,.03,k,-2.15,1.66,z*1.06,truck,.01);rbox(.09,.3,.18,k,-3.35,2.1,z*1.25,truck,.03);const f=add(new TorusGeometry(.62,.075,12,30,Math.PI),k,-3.75,.55,z*1.04,truck);rbox(.09,.2,.3,M('#fff',{emissive:'#fff1cc',emissiveIntensity:.35,roughness:.1}),-4.72,1.35,z*.78,truck,.04)}
rbox(.08,.36,1.1,k,-4.73,1.32,0,truck,.03);rbox(.2,.24,2.16,steel,-4.78,.84,0,truck,.06);rbox(.05,.62,1.5,g,-1.86,2.25,0,truck,.03);
box(4.3,.1,2.3,st,.55,1,0,truck);const bed=pl();bed.map.repeat.set(1.4,1);bed.color.set('#7a6650');box(4.2,.03,2.2,bed,.55,1.06,0,truck);box(.08,1.5,2.3,st,-1.6,1.8,0,truck);
for(const z of[-1.12,1.12]){for(let i=0;i<4;i++)rbox(4.3,.27,.055,pl(),.55,1.25+i*.31,z,truck,.012);for(const x of[-1.45,-.1,1.25,2.6]){box(.09,1.4,.07,st,x,1.72,z*1.045,truck);for(let i=0;i<4;i++)add(new SphereGeometry(.018,8,6),steel,x,1.25+i*.31,z*1.082,truck)}}
box(.08,.16,2.3,st,2.72,.98,0,truck);box(.05,.14,2.2,k,2.7,.68,0,truck);for(const z of[-.92,.92])rbox(.05,.1,.24,M('#b01c12',{emissive:'#700a04',emissiveIntensity:.6,roughness:.2}),2.74,.68,z,truck,.02);rbox(.02,.15,.3,M('#e8e8e2'),2.735,.68,0,truck,.01);for(const z of[-.95,.95]){box(.02,.5,.55,rubber,2.05,.4,z,truck)}
for(const z of[-1,1]){tyre(.52,.34,-3.75,.52,z*.98,truck);tyre(.52,.34,1.3,.52,z*.98,truck);tyre(.52,.34,1.3,.52,z*.62,truck)}
const cone=M('#e2521a',{roughness:.55});for(const[x,z]of[[3.9,1.7],[4.6,-1.9]]){add(new CylinderGeometry(.03,.17,.62,28),cone,x,.35,z,truck);rbox(.42,.045,.42,cone,x,.04,z,truck,.02);add(new CylinderGeometry(.083,.121,.17,28),M('#f1f1ee',{roughness:.3}),x,.4,z,truck)}}
truck.updateMatrixWorld(true);
/* logs: pile -> your hands -> truck bed */
const logs=[],HOLD=V(-3.85,1.32,9.72),qH=new Quaternion().setFromUnitVectors(UP,V(.72,0,-.69).normalize());for(let i=0;i<11;i++){const r=rr(.13,.19),l=rr(1.15,1.7),bm=barkM.clone();for(const k of['map','normalMap','aoMap']){bm[k]=barkM[k].clone();bm[k].repeat.set(1,l/1.05);bm[k].offset.set(rnd(),rnd())}const o=add(new CylinderGeometry(r,r*1.07,l,34),[bm,ringM,ringM]);const lay=i<5?0:i<9?1:2,c=i<5?i-2:i<9?i-6.5:i-9.5;const q0=new Quaternion().setFromUnitVectors(UP,V(rr(-.2,.2)+.85,0,.5+rr(-.25,.25)).normalize()),q1=new Quaternion().setFromUnitVectors(UP,V(1,rr(-.03,.03),rr(-.09,.09)).normalize()).premultiply(truck.quaternion);
logs.push({o,a:V(-4.9+(i%4)*.42-.3,.17+(i>>2)*.3,7.5-(i%4)*.34),b:truck.localToWorld(V(1+rr(-.55,.6),1.25+lay*.31,c*.38)),q0,q1})}
logs.reverse().forEach((l,i)=>l.i=i);{const bs=logs.map(l=>l.b).sort((a,b)=>a.y-b.y);logs.forEach((l,i)=>l.b=bs[i])}
/* YOU: gloved hands, flannel sleeves, saw */
const me=new Group();cam.add(me);
const plaid=tex(512,512,c=>{c.fillStyle='#8f1f1b';c.fillRect(0,0,512,512);for(const h of[0,1])for(let i=0;i<4;i++){const f=(a,w,s)=>{c.fillStyle=s;h?c.fillRect(0,i*128+a,512,w):c.fillRect(i*128+a,0,w,512)};f(8,46,'rgba(18,14,16,.58)');f(84,5,'rgba(236,214,170,.55)');f(100,5,'rgba(18,14,16,.5)')}for(let i=0;i<512;i+=3){c.fillStyle='rgba(0,0,0,.09)';c.fillRect(0,i,512,1);c.fillRect(i,0,1,512)}},2,2.4);
const slv=M('#fff',{map:plaid,roughness:1}),leaT=tex(512,512,c=>{c.fillStyle='#b58a55';c.fillRect(0,0,512,512);for(let i=0;i<14000;i++){c.fillStyle=`rgba(${rnd()<.5?'90,58,28':'226,188,130'},${rr(.05,.2)})`;c.beginPath();c.arc(rnd()*512,rnd()*512,rr(.6,3),0,7);c.fill()}for(let i=0;i<60;i++){const x=rnd()*512,y=rnd()*512,r=rr(16,70),g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,'rgba(58,38,20,.34)');g.addColorStop(1,'rgba(58,38,20,0)');c.fillStyle=g;c.fillRect(x-r,y-r,2*r,2*r)}},2,2),glv=M('#fff',{map:leaT,bumpMap:leaT,bumpScale:1.2,roughness:.82});
const sleeveG=(()=>{const g=new CylinderGeometry(.044,.082,1,44,46,true),p=g.attributes.position;for(let i=0;i<p.count;i++){const x=p.getX(i),y=p.getY(i),z=p.getZ(i),a=Math.atan2(z,x),f=1+.055*Math.sin(y*34+Math.sin(a*2)*2.2)*(.4+(.5-y)*.4)+.03*Math.sin(y*71+a*3);p.setXYZ(i,x*f,y,z*f)}g.computeVertexNormals();return g})();
const FN=['index-finger','middle-finger','ring-finger','pinky-finger'],JN=['-metacarpal','-phalanx-proximal','-phalanx-intermediate','-phalanx-distal','-tip'],zq=new Quaternion(),pq=new Quaternion();
function arm(gltf){const g=new Group(),f=add(sleeveG,slv,0,0,0,g),h=new Group(),r=gltf.scene;g.add(h);me.add(g);r.updateMatrixWorld(true);const B=n=>r.getObjectByName(n),wr=B('wrist'),wp=wr.getWorldPosition(V(0,0,0)),side=Math.sign(B('thumb-tip').getWorldPosition(V(0,0,0)).x-B('middle-finger-metacarpal').getWorldPosition(V(0,0,0)).x);
 r.traverse(o=>{if(o.isSkinnedMesh){o.material=glv;o.castShadow=o.receiveShadow=true;o.frustumCulled=false}});
 const chains=FN.map(n=>JN.map(j=>B(n+j)));const th=['thumb-metacarpal','thumb-phalanx-proximal','thumb-phalanx-distal','thumb-tip'].map(B);for(const c of[...chains,th]){wr.attach(c[0]);for(let i=1;i<c.length;i++)c[i-1].attach(c[i])}
 const rest=new Map;r.traverse(o=>rest.set(o,o.quaternion.clone()));
 const inner=new Group();inner.add(r);r.position.set(-wp.x,-wp.y,-wp.z);const m=new Matrix4().makeBasis(V(0,0,-side),V(0,-1,0),V(-side,0,0));inner.quaternion.setFromRotationMatrix(m);inner.scale.setScalar(1.12);h.add(inner);
 const cuff=add(new CylinderGeometry(.05,.054,.075,36,1,true),M('#8c6238',{map:leaT,side:DoubleSide,roughness:.85}),0,0,0,g);
 let was=-1;const bend=(j,a)=>{j.quaternion.copy(rest.get(j));j.updateWorldMatrix(true,false);j.parent.getWorldQuaternion(pq);const rq=r.getWorldQuaternion(new Quaternion()),ax=V(0,0,side).applyQuaternion(rq);zq.setFromAxisAngle(ax,a);j.quaternion.premultiply(pq.clone().invert().multiply(zq).multiply(pq))};
 return{f,h,cuff,curl(k){if(Math.abs(k-was)<.004)return;was=k;chains.forEach((c,i)=>{bend(c[1],k*(1+i*.05));bend(c[2],k*1.15);bend(c[3],k*.75)});bend(th[1],k*.35);bend(th[2],k*.5)}}}
const aL=arm(gL),aR=arm(gR),E=new Matrix4();
/* fingers point along `up`, palm faces `palm` */
const pose=(A,e,w,up,palm,k)=>{const y=up.clone().normalize(),z=palm.clone().negate();z.addScaledVector(y,-z.dot(y)).normalize();const x=y.clone().cross(z);A.h.quaternion.setFromRotationMatrix(E.makeBasis(x,y,z));A.h.position.copy(w);between(A.f,e,w.clone().addScaledVector(y,-.03));A.cuff.quaternion.copy(A.f.quaternion);A.cuff.position.copy(e).lerp(w,.94);A.curl(k)};
const saw=new Group();me.add(saw);{const o=paint('#d9541a',{roughness:.45,clearcoat:.5}),k=M('#191b1c',{roughness:.62});
rbox(.13,.13,.27,o,0,0,0,saw,.035);rbox(.115,.06,.2,k,-.005,.075,.02,saw,.025);rbox(.02,.1,.19,k,.072,0,-.03,saw,.008);for(let i=0;i<5;i++)box(.004,.05,.007,M('#4a4d4e'),.083,.01,-.09+i*.022,saw);const cap=add(new CylinderGeometry(.026,.026,.014,22),k,-.068,.02,.06,saw);cap.rotation.z=Math.PI/2;const pull=add(new TorusGeometry(.02,.006,8,18),k,-.072,-.02,-.03,saw);pull.rotation.y=Math.PI/2;
const bar3=rbox(.007,.086,.68,steel,.05,-.012,-.46,saw,.003);const n=add(new CylinderGeometry(.041,.041,.007,30),steel,.05,-.012,-.8,saw);n.rotation.z=Math.PI/2;for(let i=0;i<44;i++){const t=i/44,top=i<22,z=-.14-(top?i:43-i)*.031;const l=box(.011,i%2?.014:.009,.019,M('#6b6f70',{metalness:.9,roughness:.45}),.05+(i%4<2?.002:-.002),-.012+(top?.045:-.045),z,saw)}
const tubeM=new TubeGeometry(new CatmullRomCurve3([V(-.075,-.05,-.1),V(-.095,.05,-.1),V(-.075,.135,-.095),V(0,.15,-.09),V(.07,.13,-.085),V(.078,.03,-.08)]),40,.0125,14);add(tubeM,k,0,0,0,saw);add(new TubeGeometry(new CatmullRomCurve3([V(0,.05,.1),V(0,.065,.18),V(0,.05,.27),V(0,-.02,.3),V(0,-.055,.24),V(0,-.05,.12)]),40,.015,14),k,0,0,0,saw);const gu=rbox(.105,.062,.012,k,0,.165,-.15,saw,.006);gu.rotation.x=-.75}
/* sawdust */
const N=small?160:420,dust=new InstancedMesh(new BoxGeometry(.012,.004,.008),M('#ecca94'),N),dp=[...Array(N)].map(()=>({p:V(0,-9,0),v:V(0,0,0),l:0}));dust.frustumCulled=false;S.add(dust);
const puff=(at,n,s)=>{for(const d of dp)if(n>0&&d.l<=0){n--;d.l=rr(.5,1.1);d.p.copy(at);d.v.set(rr(-1,1)*s,rr(.2,1.5)*s,rr(-.2,1.2)*s)}};

/* camera path: p, position, look-at */
const K=[[0,-1.5,1.7,15,1.2,6.4,0],[.09,-.6,1.7,6,.2,5.4,0],[.15,0,1.7,1.62,0,3.3,0],[.34,0,8.7,1.5,0,9.9,-.2],[.4,-.35,9.75,1.45,1.35,9.05,-.1],[.51,-.35,9.75,1.45,1.7,8.6,.1],[.55,.35,10.2,1.45,-1.35,9.6,.05],[.625,.35,10.2,1.45,-1.6,9.1,.1],[.665,1,10.6,.9,30,9.3,8.6],[.71,1,10.6,.9,30,8.9,10.4],[.745,-.5,9.6,1.9,-5,0,6.5],[.79,-3.2,2.1,10.6,-7.6,1.35,5.6],[.875,-3.4,2,10.3,-8.2,1.6,5.4],[.905,1.3,1.75,3.6,0,.35,0],[.945,1.3,1.75,3.6,0,.2,0],[1,-3,2.5,14,3.2,2.3,-1]].map(k=>({p:k[0],a:V(...k.slice(1,4)),b:V(...k.slice(4))}));
const pos=V(0,0,0),look=V(0,0,0);
const path=p=>{let i=0;while(i<K.length-2&&p>K[i+1].p)i++;const A=K[i],B=K[i+1],t=lin(A.p,B.p,p),e=i==2?t:t*t*(3-2*t);pos.lerpVectors(A.a,B.a,e);look.lerpVectors(A.b,B.b,e)};

const caps=[...document.querySelectorAll('.cap')].map(e=>({e,a:+e.dataset.a,b:+e.dataset.b})),ft=$('#ft'),hint=$('#hint'),skip=$('.skip');
let W=0,H=0,p=0,goal=0,vis=true,last=0,tilt=0;
const size=()=>{W=cv.clientWidth;H=cv.clientHeight;R.setSize(W,H,false);const wide=W/H>1.05;cam.aspect=W/H;cam.fov=wide?55:68;if(wide)cam.setViewOffset(W,H,-W*.13,0,W,H);else cam.setViewOffset(W,H,0,H*.13,W,H);cam.updateProjectionMatrix()};
const read=()=>{const r=ride.getBoundingClientRect();goal=clamp(-r.top/(r.height-innerHeight))};
const tmp=V(0,0,0),tmp2=V(0,0,0);

function limbAt(L,i,c){const s=clamp((c-.45)/.55),f=s*s*(3-2*s),g=L.g,hinge=smooth(.4,.62,c);
 g.position.set(-f*1.6,-f*(L.y-.75),(i?-1:1)*f*4.6);g.rotation.set(0,f*.5,-hinge*.5+f*.42);
 const r=ropes[i];r.visible=c>.4&&c<.995;if(r.visible){g.updateWorldMatrix(true,false);between(r,V(0,11.3,.1),g.localToWorld(tmp.copy(L.mid)))}return c}
const saws=[0,0];
/* slow device: drop resolution first, then thin the grass */
let slowT=0,slowN=0,fr=0;R.shadowMap.autoUpdate=!small;
const pace=ms=>{if(small&&fr++%3==0)R.shadowMap.needsUpdate=true;if(ms>400)return;slowT+=ms;if(++slowN<40)return;const a=slowT/slowN;slowT=slowN=0;if(a>30){const r=R.getPixelRatio();if(r>.85){R.setPixelRatio(Math.max(.8,r*.8));size()}else if(lawn.count>3000)lawn.count=lawn.count>>1}};
function frame(t){
 requestAnimationFrame(frame);if(!vis)return;pace(t-last);const dt=Math.min(.05,(t-last)/1000||.016);last=t;
 p+=(goal-p)*(1-Math.exp(-dt*7));if(Math.abs(goal-p)<.00005)p=goal;draw(t/1000,dt)}
function draw(T,dt){
 path(p);const climb=smooth(.14,.17,p)*(1-smooth(.33,.37,p)),work=smooth(.38,.41,p)*(1-smooth(.625,.65,p)),toss=smooth(.775,.795,p)*(1-smooth(.87,.885,p));
 const step=pos.y*2.6;pos.x+=Math.sin(step)*.07*climb;pos.y+=Math.abs(Math.sin(step))*.05*climb+Math.sin(T*1.1)*.012;
 cam.position.copy(pos);wind.value=T;cam.up.set(Math.sin(step)*.03*climb,1,0);cam.lookAt(look);
 /* cuts */
 [L1,L2].forEach((L,i)=>{const u=L.g.userData;if(p<.385)u.on=false,u.manual=0;if(u.on)u.manual=Math.min(1,u.manual+dt*.42);const c=Math.max(u.manual,i?lin(.555,.635,p):lin(.415,.53,p));saws[i]=c;limbAt(L,i,c);L.cuts.forEach(m=>m.visible=c>.42)});
 const act=p<.54?0:1,sc=saws[act],cutting=work>.5&&sc>.02&&sc<.46;
 skip.classList.toggle('off',p>.95);hint.classList.toggle('on',p>.385&&p<.6&&sc<.1);
 /* tree swaps to stump while you're facing the truck */
 const gone=p>.8;tree.visible=!gone;stump.visible=mulch.visible=chips.visible=grinder.visible=gone;const gd=smooth(.895,.945,p);stump.position.y=-gd*.68;mulch.position.y=chips.position.y=-.27+gd*.24;grinder.visible=gone&&p<.968;grinder.position.set(Math.sin(gd*14)*.3,.12-gd*.5,-.1);wheel.rotation.x=T*22;
 lan.visible=p>.145&&p<.75;lan.position.set(0,cam.position.y-.62,.42);lan.scale.set(.8,1.5,1);
 line.visible=p>.15&&p<.75;if(line.visible)between(line,V(.12,11.4,.35),tmp.set(pos.x+.42,pos.y-1.6,pos.z-.6));
 logs.forEach(l=>{const s=.79+l.i*.0068,k=lin(s-.004,s+.0125,p),h=smooth(0,.36,k),t=lin(.46,1,k);l.o.visible=p>.715;l.o.position.lerpVectors(l.a,HOLD,h);l.o.quaternion.slerpQuaternions(l.q0,qH,h);if(t>0){l.o.position.lerpVectors(HOLD,l.b,t);l.o.position.y+=Math.sin(t*Math.PI)*1.15;l.o.quaternion.slerpQuaternions(qH,l.q1,smooth(0,1,t))}});
 /* hands */
 me.visible=climb+work+toss>.01;const portrait=W/H<1.05,sp=portrait?.72:1,drop=-1.1*(1-Math.max(climb,work,toss));saw.visible=work>.01;
 if(work>.01){const j=cutting?1:.1,c=clamp(sc/.45);saw.position.set(.03*sp+Math.sin(T*90)*.002*j,-.27-c*.06+Math.cos(T*77)*.002*j+drop,-.58);saw.rotation.set(.66-c*.3,act?.3:.1,-.16);const s=saw.position;pose(aL,V(-.4*sp,-.72+drop,-.16),V(s.x-.13,s.y+.185,s.z+.04),V(.75,.15,-.75),V(.1,-1,-.25),1.2);pose(aR,V(.5*sp,-.62+drop,-.02),V(s.x+.17,s.y-.09,s.z+.27),V(-.4,.45,-1),V(-1,-.12,.2),1.3)}
 else if(toss>.01){const k=(Math.max(0,p-.786)/.0068)%1,u=k<.4?k/.4:1-(k-.4)/.6;const y=-.62+u*.24+drop,z=-.62-u*.16;pose(aL,V(-.42*sp,-.95+drop,-.12),V(-.25*sp,y,z),V(.12,.5,-1),V(.25,1,.3),.55);pose(aR,V(.42*sp,-.95+drop,-.12),V(.25*sp,y,z),V(-.12,.5,-1),V(-.25,1,.3),.55)}
 else{const a=Math.sin(step)*.15;pose(aL,V(-.46*sp,-.68+drop,-.28),V(-.235*sp,-.1+a+drop,-.86),V(.22,1,-.12),V(.5,0,-1),.32);pose(aR,V(.46*sp,-.68+drop,-.28),V(.235*sp,-.1-a+drop,-.86),V(-.22,1,-.12),V(-.5,0,-1),.32)}
 if(cutting&&dt){tmp.set(act?-.95:.95,(act?9.65:9.13),.1);puff(tmp,10,1.1)}if(gd>.01&&gd<.97&&dt){puff(tmp.set(grinder.position.x,.25,.35),14,1.9)}
 dp.forEach((d,i)=>{if(d.l>0){d.l-=dt;d.v.y-=6*dt;d.p.addScaledVector(d.v,dt)}D.position.copy(d.p);D.rotation.set(i,i*2,d.l*9);D.scale.setScalar(d.l>0?1:0);D.updateMatrix();dust.setMatrixAt(i,D.matrix)});dust.instanceMatrix.needsUpdate=true;
 caps.forEach(({e,a,b})=>{const o=Math.min(a<=0?1:lin(a-.012,a+.006,p),b>=1?1:1-lin(b-.006,b+.012,p));e.style.opacity=o;e.style.visibility=o<.02?'hidden':'visible';e.style.transform=`translateY(${(1-o)*18}px)`});
 const h=Math.max(0,Math.round((pos.y-1.7)*3.28));ft.textContent=h+' ft up';ft.style.opacity=h>1&&p>.12&&p<.79?1:0;
 R.render(S,cam)}
/* tap a branch to cut it */
const rc=new Raycaster(),hit=e=>{const b=cv.getBoundingClientRect();rc.setFromCamera(new Vector2((e.clientX-b.left)/b.width*2-1,1-(e.clientY-b.top)/b.height*2),cam);const h=rc.intersectObjects([L1.g,L2.g],true)[0];if(!h)return;let o=h.object;while(o&&!o.userData.y)o=o.parent;return o};
const can=()=>p>.385&&p<.64;
cv.addEventListener('click',e=>{if(can()){const o=hit(e);if(o)o.userData.on=true}});
hint.addEventListener('click',()=>{(p<.54?L1:L2).g.userData.on=true});
cv.addEventListener('pointermove',e=>{if(e.pointerType=='mouse')cv.style.cursor=can()&&hit(e)?'pointer':''});
addEventListener('scroll',read,{passive:true});addEventListener('resize',()=>{size();read()});
const seen=new IntersectionObserver(e=>vis=e[0].isIntersecting);seen.observe(ride);
cv.addEventListener('webglcontextlost',flat);
size();read();p=goal;bar.remove();R.shadowMap.needsUpdate=true;window.__ride={info:()=>R.info.render,cut:()=>[L1.g.userData.manual,L1.g.position.y],at:x=>{goal=p=x;draw(1,.016)}};document.documentElement.classList.add('ready');requestAnimationFrame(frame)}

if(matchMedia('(prefers-reduced-motion:reduce)').matches)flat();else start().catch(e=>{console.warn('3D view unavailable:',e.message);flat()});
