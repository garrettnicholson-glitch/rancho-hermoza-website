// Plays the climb: finished film frames drawn on a canvas, driven by scroll.
// Between two frames every pixel slides along its own path (film/<kind>.flow), so the picture glides instead of
// cross-fading. No blur is ever added: every picture shown is sharp.
const VS='attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}';
const FS=`precision highp float;uniform sampler2D A,B,F;uniform vec4 box;uniform vec2 dim;uniform float H,t,k;
vec3 one(vec2 u,vec2 m,float s,float w){vec2 a=u-s*m,b=u+(1.-s)*m;vec2 ia=step(vec2(0.),a)*step(a,vec2(1.)),ib=step(vec2(0.),b)*step(b,vec2(1.));float oa=ia.x*ia.y,ob=ib.x*ib.y;
 w=clamp(w+(ob-oa)*step(oa+ob,1.5)*step(.5,oa+ob),0.,1.);return mix(texture2D(A,a).rgb,texture2D(B,b).rgb,w);}
void main(){vec2 u=(vec2(gl_FragCoord.x,H-gl_FragCoord.y)-box.xy)/box.zw;vec2 m=k>0.?(texture2D(F,u).ra*255.-128.)*k/dim:vec2(0.);float w=smoothstep(.12,.88,t);
 gl_FragColor=vec4(one(u,m,t,w),1.);}`;
function painter(cv){const gl=cv.getContext('webgl',{alpha:false,antialias:false,depth:false,powerPreference:'high-performance'});if(!gl)return null;
 const P=gl.createProgram();for(const[t,c]of[[gl.VERTEX_SHADER,VS],[gl.FRAGMENT_SHADER,FS]]){const o=gl.createShader(t);gl.shaderSource(o,c);gl.compileShader(o);gl.attachShader(P,o)}
 gl.linkProgram(P);if(!gl.getProgramParameter(P,gl.LINK_STATUS))return null;gl.useProgram(P);gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);const a=gl.getAttribLocation(P,'a');gl.enableVertexAttribArray(a);gl.vertexAttribPointer(a,2,gl.FLOAT,false,0,0);
 const U={};for(const n of['A','B','F','box','dim','H','t','k'])U[n]=gl.getUniformLocation(P,n);gl.uniform1i(U.A,0);gl.uniform1i(U.B,1);gl.uniform1i(U.F,2);
 const tex=()=>{const x=gl.createTexture();gl.activeTexture(gl.TEXTURE3);gl.bindTexture(gl.TEXTURE_2D,x);for(const[k,v]of[[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]])gl.texParameteri(gl.TEXTURE_2D,k,v);return x};
 const fx=tex();let fi=null;gl.pixelStorei(gl.UNPACK_ALIGNMENT,1);
 return{image(b){const x=tex(),o={x,width:b.width,height:b.height,close(){gl.deleteTexture(x)}};gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,b);b.close();return o},
  draw(A,B,t,flow,bx,W,H){gl.viewport(0,0,W,H);if(flow&&fi!==flow.d){fi=flow.d;gl.activeTexture(gl.TEXTURE2);gl.bindTexture(gl.TEXTURE_2D,fx);gl.texImage2D(gl.TEXTURE_2D,0,gl.LUMINANCE_ALPHA,flow.w,flow.h,0,gl.LUMINANCE_ALPHA,gl.UNSIGNED_BYTE,flow.d)}
   gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,A.x);gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,B.x);gl.activeTexture(gl.TEXTURE2);gl.bindTexture(gl.TEXTURE_2D,fx);
   gl.uniform4f(U.box,...bx);gl.uniform2f(U.dim,A.width,A.height);gl.uniform1f(U.H,H);gl.uniform1f(U.t,t);gl.uniform1f(U.k,flow?flow.k:0);gl.drawArrays(gl.TRIANGLES,0,3)}}}
const $=s=>document.querySelector(s),ride=$('#ride'),cv=$('#cv'),root=document.documentElement;
const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),lin=(a,b,x)=>clamp((x-a)/(b-a));
const flat=()=>root.classList.add('flat');
async function start(){
 const M=await(await fetch('film/film.json',{cache:'no-cache'})).json(),N=M.frames;let gx=painter(cv);const ctx=gx?null:cv.getContext('2d',{alpha:false}),bar=$('#load');
 const caps=[...document.querySelectorAll('.cap')].map(e=>({e,a:+e.dataset.a,b:+e.dataset.b})),ft=$('#ft'),hint=$('#hint'),skip=$('.skip'),pins=$('#pins');
 // scroll position -> frame number and back; the climb and the flight each get their own share of the scroll
 const AE=M.aerial,toF=p=>p<M.s?p/M.s*AE:AE+(p-M.s)/(1-M.s)*(N-1-AE);
 let flows=null,vel=0,kind,blobs,maps,W,H,p=0,goal=0,vis=true,last=0,dirty=true,auto=null,run=0;
 const labels=Object.keys(M.towns.wide).map(n=>{const e=document.createElement('span');const t=document.createElement('b');t.textContent=n;e.append(t);pins.append(e);return{n,e}});
 // coarse to fine, so the whole climb is usable almost right away
 const order=[];for(const s of[16,8,4,2,1])for(let i=0;i<N;i+=s)if(!order.includes(i))order.push(i);if(!order.includes(N-1))order.unshift(N-1);if(navigator.connection&&navigator.connection.saveData)order.splice(Math.ceil(N/3)); // data saver on: a third of the frames
 // Only the first rough pass (FIRST frames) loads with the page. The rest waits until someone scrolls, touches or presses a key.
 const FIRST=20;let go;const wanted=new Promise(r=>go=r);if(scrollY>8)go();for(const e of['scroll','wheel','touchstart','pointerdown','keydown'])addEventListener(e,()=>go(),{once:true,passive:true});
 async function load(k){const me=++run;kind=k;blobs=new Array(N);maps&&maps.forEach(m=>m.close&&m.close());maps=new Map;flows=null;if(gx&&window.DecompressionStream&&M.flow)wanted.then(()=>me===run?fetch(`film/${k}.flow?${M.v||0}`):null).then(r=>r&&r.ok?new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer():null).then(b=>{if(!b||me!==run)return;const q=M.flow[k],d=new Uint8Array(b),n=q.w*q.h*2,row=q.w*2;for(let i=0;i<d.length;i+=row)for(let j=2;j<row;j++)d[i+j]=(d[i+j]+d[i+j-2])&255;flows=q.k.map((v,i)=>({d:d.subarray(i*n,i*n+n),w:q.w,h:q.h,k:v}));dirty=true}).catch(()=>{});let done=0,started=0,ok=false;const left=new Set(order);
  // after the rough pass: first what is just ahead of the scroll (every 4th, then all), then the rest
  const pick=()=>{if(started>=FIRST){const c=Math.round(toF(p)),d=vel<-.02?-1:1;for(const[st,n]of[[4,56],[1,20]])for(let i=Math.round(c/st)*st,m=0;m<n;m+=st,i+=d*st)if(left.has(i))return i}for(const i of left)return i};
  const one=async()=>{while(left.size&&me===run){if(started>=FIRST){await wanted;if(!left.size||me!==run)return}const i=pick();left.delete(i);started++;try{const r=await fetch(`film/${k}/${String(i).padStart(3,'0')}.webp?${M.v||0}`);if(!r.ok)throw 0;const b=await r.blob();if(me!==run)return;blobs[i]=b;dirty=true}catch{}
   done++;if(!ok)bar.textContent=`Loading the climb: ${Math.round(Math.min(1,done/20)*100)}%`;if(!ok&&done>=20){ok=true;bar.hidden=true;root.classList.add('ready')}}};
  await Promise.all(Array.from({length:8},one));if(me===run&&!blobs.some(Boolean))flat()}
 const near=i=>{for(let d=0;d<N;d++){if(blobs[i-d])return i-d;if(blobs[i+d])return i+d}return -1};
 // Decode only what is needed next. The faster the scroll, the further ahead it aims, and very fast scrolls take every 2nd or 4th frame.
 const KEEP=Math.min(innerWidth,innerHeight)<600?22:30,BUSY=Math.min(6,Math.max(4,navigator.hardwareConcurrency||4)),BM={premultiplyAlpha:'none',colorSpaceConversion:'none'};let busy=0,lag=60;
 const pump=()=>{const v=Math.abs(vel)/16.7,d=vel<-.02?-1:1,st=v*lag/BUSY<.8?1:v*lag/BUSY<1.6?2:4,now=toF(p),c=now+d*v*lag,q=[],top=N-1,add=x=>{x=Math.min(top,Math.max(0,x));if(blobs[x])q.push(x);else if(v<.005||!q.length){x=near(x);if(x>=0)q.push(x)}};
  if(st===1&&v*lag<1){add(Math.floor(now));add(Math.floor(now)+1)}const b=d>0?Math.floor(c/st)*st:Math.ceil(c/st)*st;for(let k=0;k*st<KEEP*.6;k++)add(b+d*k*st);if(v<.01)for(let k=1;k<=KEEP*.25;k++)add(b-d*k);
  for(const i of q){if(busy>=BUSY)return;if(maps.has(i))continue;const k=maps,t0=performance.now();k.set(i,null);busy++;createImageBitmap(blobs[i],BM).then(b=>{busy--;lag+=(Math.min(400,performance.now()-t0)-lag)*.15;if(k!==maps)return b.close();k.set(i,gx?gx.image(b):b);dirty=true;
   while(k.size>KEEP){let far=-1,fd=-1;const c=toF(p),s=vel<-.02?-1:1;for(const[j,z]of k)if(z){const e=(j-c)*s,w=e<0?-e*2:e;if(w>fd){fd=w;far=j}}if(far<0||far===i)break;k.get(far).close();k.delete(far)}pump()}).catch(()=>{busy=Math.max(0,busy-1);k.delete(i)})}};
 // motion from frame a to frame b, adding up the steps between when frames were skipped
 let sum=null;const motion=(a,b)=>{if(!flows)return null;if(b-a===1)return flows[a];if(sum&&sum.a===a&&sum.b===b)return sum;const n=flows[a].d.length,m=new Float32Array(n);let x=0;for(let i=a;i<b;i++){const{d,k}=flows[i];for(let j=0;j<n;j++)m[j]+=(d[j]-128)*k}for(let j=0;j<n;j++)x=Math.max(x,Math.abs(m[j]));const k=Math.max(.02,x/127),d=new Uint8Array(n);for(let j=0;j<n;j++)d[j]=Math.round(m[j]/k)+128;return sum={a,b,d,k,w:flows[a].w,h:flows[a].h}};
 let box=[0,0,1,1];
 // on narrow screens, slide the map sideways so the towns sit in the middle
 const left=(cw,w)=>{const x=Object.values(M.towns[kind]).map(q=>q[q.length-1][0]);return Math.min(0,Math.max(cw-w,cw/2-w*(Math.min(...x)+Math.max(...x))/2))};
 const nudge=(x,cw)=>x>-16&&x<13?13:x>cw-13&&x<cw+16?cw-13:x; // keep edge towns on screen
 const fit=(b,sky)=>{const s=Math.max(W/b.width,H/b.height),w=b.width*s,h=b.height*s,x=sky?left(W,w):(W-w)/2,y=(H-h)/2;box=[x,y,w,h]};
 const put=(b,a,sky)=>{fit(b,sky);ctx.globalAlpha=a;ctx.drawImage(b,...box)};
 const size=()=>{const d=Math.min(devicePixelRatio||1,2,2048/Math.max(cv.clientWidth,cv.clientHeight));W=cv.width=Math.round(cv.clientWidth*d);H=cv.height=Math.round(cv.clientHeight*d);dirty=true;const k=cv.clientWidth/cv.clientHeight>.95?'wide':'tall';if(k!==kind)load(k);place()};
 // choose a side for each town name where it has room at the end of the film
 const place=()=>{const T=M.towns[kind],cw=cv.clientWidth,ch=cv.clientHeight,ar=kind==='wide'?16/9:9/16,w=Math.max(cw,ch*ar),h=w/ar,at=n=>{const q=T[n][T[n].length-1];return[nudge(left(cw,w)+q[0]*w,cw),(ch-h)/2+q[1]*h]},used=labels.map(({n})=>{const[x,y]=at(n);return[x-7,y-7,x+7,y+7]});
  const card=caps[caps.length-1].e;used.push([card.offsetLeft,card.offsetTop,card.offsetLeft+card.offsetWidth,card.offsetTop+card.offsetHeight]);
  labels.forEach(({n,e},i)=>{const t=e.firstChild,W=t.offsetWidth,H=t.offsetHeight,[x,y]=at(n);let hit=null;
   for(const[dx,dy]of[[11,-H/2],[-11-W,-H/2],[-W/2,-H-8],[-W/2,8],[2,-H-7],[-W-2,-H-7],[2,7],[-W-2,7],[-W+4,-H-20],[-W+8,-H-20]]){const b=[x+dx,y+dy,x+dx+W,y+dy+H];if(b[0]<6||b[2]>cw-6||used.some((u,j)=>j!==i&&b[0]<u[2]&&b[2]>u[0]&&b[1]<u[3]&&b[3]>u[1]))continue;hit=[dx,dy];used.push(b);break}
   t.style.visibility=hit?'inherit':'hidden';if(hit)t.style.transform=`translate(${hit[0]}px,${hit[1]}px)`})};
 const read=()=>{const r=ride.getBoundingClientRect();goal=clamp(-r.top/(r.height-innerHeight))};
 let spd=0,snap=1;function draw(){const f0=toF(p),f=f0+(Math.round(f0)-f0)*snap*snap*(3-2*snap),i=Math.floor(f);pump();
  const best=j=>{const n=near(j);if(n>=0&&maps.get(n))return maps.get(n);let r=null,q=1e9;for(const[k,v]of maps)if(v&&Math.abs(k-j)<q){q=Math.abs(k-j);r=v}return r};
  let a=-1,b=-1;for(let q=0;q<6&&a<0;q++)if(maps.get(i-q))a=i-q;for(let q=1;q<7&&b<0;q++)if(maps.get(i+q))b=i+q;
  const near2=a>=0&&b>=0&&b-a<=6&&(b<AE||a>=AE),two=near2&&(b-a===1||!!(gx&&flows)),A=two?maps.get(a):best(Math.round(f)),B=two?maps.get(b):null,t=two?(f-a)/(b-a):0;if(!A)return;const sky=two?a>=AE:i>=AE;
  if(gx){fit(A,sky);gx.draw(A,two?B:A,t,two?motion(a,b):null,box,W,H)}
  else{put(A,1,sky);if(two&&t>.02)put(B,t,sky);ctx.globalAlpha=1}
  caps.forEach(({e,a,b})=>{const o=Math.min(a<=0?1:lin(a-.012,a+.006,p),b>=1?1:1-lin(b-.006,b+.012,p));e.style.opacity=o;e.style.visibility=o<.02?'hidden':'visible';e.style.transform=`translateY(${(1-o)*18}px)`});
  const h=M.feet[Math.round(f)]||0;ft.textContent=h+' ft up';ft.style.opacity=h>1&&p>.06?1:0;skip.classList.toggle('off',p>.93);hint.classList.toggle('on',M.cuts.some(c=>p>c[0]&&p<c[1])&&!auto);
  const T=M.towns[kind],d=cv.width/cv.clientWidth,g=Math.max(0,Math.min(T[labels[0].n].length-1,f-M.aerial));pins.style.visibility=p>M.pins?'visible':'hidden';root.classList.toggle('pinned',p>M.pins);
  if(p>M.pins)labels.forEach(({n,e},k)=>{const q=T[n],a=q[Math.floor(g)],b=q[Math.min(q.length-1,Math.floor(g)+1)],s=g%1,x=nudge((box[0]+(a[0]+(b[0]-a[0])*s)*box[2])/d,cv.clientWidth),y=(box[1]+(a[1]+(b[1]-a[1])*s)*box[3])/d;e.style.transform=`translate(${x}px,${y}px)`;e.style.opacity=lin(M.pins+k*.006,M.pins+k*.006+.02,p)*(x>8&&x<cv.clientWidth-8&&y>90?1:0)})}
 function frame(t){requestAnimationFrame(frame);if(!vis||!kind)return;const dt=Math.min(.05,(t-last)/1000||.016);last=t;
  if(auto){const k=clamp((t-auto.t)/auto.ms),e=k*k*(3-2*k),r=ride.offsetTop+(auto.a+(auto.b-auto.a)*e)*(ride.offsetHeight-innerHeight);scrollTo({top:r,behavior:'instant'});if(k>=1)auto=null}
  const was=p;{const w=8,n=Math.max(1,Math.ceil(dt/.008)),h=dt/n;for(let i=0;i<n;i++){spd+=(w*w*(goal-p)-2*w*spd)*h;p+=spd*h}} // eases in and out, no jolts
  if(Math.abs(goal-p)<.00004&&Math.abs(spd)<.0004){p=goal;spd=0}p=clamp(p);vel+=((toF(p)-toF(was))/Math.max(1,dt*60)-vel)*.5;if(p===was&&Math.abs(vel)>.01)dirty=true;else if(p===was)vel=0;
  const s0=snap;snap=p!==was?Math.max(0,snap-dt*6):Math.min(1,snap+dt*2.5);if(p!==was||dirty||s0!==snap){dirty=false;draw()}}
 const cut=()=>{const c=M.cuts.find(c=>p>c[0]-.01&&p<c[1]+.01);if(c&&!auto)auto={t:performance.now(),ms:3400,a:p,b:c[2]}};
 cv.addEventListener('webglcontextlost',e=>{e.preventDefault();maps=new Map});cv.addEventListener('webglcontextrestored',()=>{gx=painter(cv);maps=new Map;dirty=true});
 hint.addEventListener('click',cut);cv.addEventListener('click',cut);
 for(const e of['wheel','touchmove','keydown'])addEventListener(e,()=>{auto=null},{passive:true});
 addEventListener('scroll',read,{passive:true});addEventListener('resize',()=>{size();read()});
 new IntersectionObserver(e=>{vis=e[0].isIntersecting;dirty=true}).observe(ride);
 size();read();p=goal;window.__film={at:x=>{goal=p=x;spd=vel=0;snap=1;dirty=true;draw()},ready:()=>{const q=Math.round(toF(p)),n=near(q);return n===q&&!!maps.get(n)&&(!gx||!!flows)},toF,between:(f,b=0)=>{goal=p=f<AE?f/AE*M.s:M.s+(f-AE)/(N-1-AE)*(1-M.s);snap=0;vel=b;draw()},p:()=>p,auto:()=>!!auto,go,left:()=>N-blobs.filter(Boolean).length};requestAnimationFrame(frame)}
if(matchMedia('(prefers-reduced-motion:reduce)').matches||!window.createImageBitmap)flat();else start().catch(e=>{console.warn('Climb unavailable:',e.message);flat()});
