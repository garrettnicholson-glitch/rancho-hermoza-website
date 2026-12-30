// Plays the climb: finished film frames drawn on a canvas, driven by scroll.
const $=s=>document.querySelector(s),ride=$('#ride'),cv=$('#cv'),root=document.documentElement;
const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),lin=(a,b,x)=>clamp((x-a)/(b-a));
const flat=()=>root.classList.add('flat');
async function start(){
 const M=await(await fetch('film/film.json')).json(),N=M.frames,ctx=cv.getContext('2d',{alpha:false}),bar=$('#load');
 const caps=[...document.querySelectorAll('.cap')].map(e=>({e,a:+e.dataset.a,b:+e.dataset.b})),ft=$('#ft'),hint=$('#hint'),skip=$('.skip'),pins=$('#pins');
 let kind,blobs,maps,W,H,p=0,goal=0,vis=true,last=0,dirty=true,auto=null,run=0;
 const labels=Object.keys(M.towns.wide).map(n=>{const e=document.createElement('span');const t=document.createElement('b');t.textContent=n;e.append(t);pins.append(e);return{n,e}});
 // coarse to fine, so the whole climb is usable almost right away
 const order=[];for(const s of[16,8,4,2,1])for(let i=0;i<N;i+=s)if(!order.includes(i))order.push(i);if(!order.includes(N-1))order.unshift(N-1);
 async function load(k){const me=++run;kind=k;blobs=new Array(N);maps&&maps.forEach(m=>m.close&&m.close());maps=new Map;let done=0,next=0,ok=false;
  const one=async()=>{while(next<order.length&&me===run){const i=order[next++];try{const r=await fetch(`film/${k}/${String(i).padStart(3,'0')}.webp`);if(!r.ok)throw 0;const b=await r.blob();if(me!==run)return;blobs[i]=b;dirty=true}catch{}
   done++;if(!ok)bar.textContent=`Loading the climb: ${Math.round(Math.min(1,done/20)*100)}%`;if(!ok&&done>=20){ok=true;bar.hidden=true;root.classList.add('ready')}}};
  await Promise.all(Array.from({length:8},one));if(me===run&&!blobs.some(Boolean))flat()}
 const near=i=>{for(let d=0;d<N;d++){if(blobs[i-d])return i-d;if(blobs[i+d])return i+d}return -1};
 const want=i=>{if(i<0||!blobs[i]||maps.has(i))return;const k=maps;k.set(i,null);createImageBitmap(blobs[i]).then(b=>{if(k!==maps)return b.close();k.set(i,b);dirty=true;
  if(k.size>26){let far=-1,fd=-1;const c=p*(N-1);for(const[j,v]of k)if(v&&Math.abs(j-c)>fd){fd=Math.abs(j-c);far=j}if(far>=0&&far!==i){k.get(far).close();k.delete(far)}}}).catch(()=>k.delete(i))};
 let box=[0,0,1,1];
 // on narrow screens, slide the map sideways so the towns sit in the middle
 const left=(cw,w)=>{const x=Object.values(M.towns[kind]).map(q=>q[q.length-1][0]);return Math.min(0,Math.max(cw-w,cw/2-w*(Math.min(...x)+Math.max(...x))/2))};
 const nudge=(x,cw)=>x>-16&&x<13?13:x>cw-13&&x<cw+16?cw-13:x; // keep edge towns on screen
 const put=(b,a,sky)=>{const s=Math.max(W/b.width,H/b.height),w=b.width*s,h=b.height*s,x=sky?left(W,w):(W-w)/2,y=(H-h)/2;box=[x,y,w,h];ctx.globalAlpha=a;ctx.drawImage(b,x,y,w,h)};
 const size=()=>{const d=Math.min(devicePixelRatio||1,2);W=cv.width=Math.round(cv.clientWidth*d);H=cv.height=Math.round(cv.clientHeight*d);dirty=true;const k=cv.clientWidth/cv.clientHeight>.95?'wide':'tall';if(k!==kind)load(k);place()};
 // choose a side for each town name where it has room at the end of the film
 const place=()=>{const T=M.towns[kind],cw=cv.clientWidth,ch=cv.clientHeight,ar=kind==='wide'?16/9:9/16,w=Math.max(cw,ch*ar),h=w/ar,at=n=>{const q=T[n][T[n].length-1];return[nudge(left(cw,w)+q[0]*w,cw),(ch-h)/2+q[1]*h]},used=labels.map(({n})=>{const[x,y]=at(n);return[x-7,y-7,x+7,y+7]});
  const card=caps[caps.length-1].e;used.push([card.offsetLeft,card.offsetTop,card.offsetLeft+card.offsetWidth,card.offsetTop+card.offsetHeight]);
  labels.forEach(({n,e},i)=>{const t=e.firstChild,W=t.offsetWidth,H=t.offsetHeight,[x,y]=at(n);let hit=null;
   for(const[dx,dy]of[[11,-H/2],[-11-W,-H/2],[-W/2,-H-8],[-W/2,8],[2,-H-7],[-W-2,-H-7],[2,7],[-W-2,7],[-W+4,-H-20],[-W+8,-H-20]]){const b=[x+dx,y+dy,x+dx+W,y+dy+H];if(b[0]<6||b[2]>cw-6||used.some((u,j)=>j!==i&&b[0]<u[2]&&b[2]>u[0]&&b[1]<u[3]&&b[3]>u[1]))continue;hit=[dx,dy];used.push(b);break}
   t.style.visibility=hit?'inherit':'hidden';if(hit)t.style.transform=`translate(${hit[0]}px,${hit[1]}px)`})};
 const read=()=>{const r=ride.getBoundingClientRect();goal=clamp(-r.top/(r.height-innerHeight))};
 let snap=1;function draw(){const f0=p*(N-1),f=f0+(Math.round(f0)-f0)*snap,i=Math.floor(f),t=f-i;for(let d=0;d<=8;d++){want(near(Math.min(N-1,i+d)));if(d<4)want(near(Math.max(0,i-d)))}
  const best=j=>{const n=near(j);if(n>=0&&maps.get(n))return maps.get(n);let r=null,q=1e9;for(const[k,v]of maps)if(v&&Math.abs(k-j)<q){q=Math.abs(k-j);r=v}return r};
  const A=best(i),B=best(Math.min(N-1,i+1));if(!A)return;const sky=i>=M.aerial;put(A,1,sky);if(B&&B!==A&&t>.02&&(sky||i+1<M.aerial))put(B,t,sky);ctx.globalAlpha=1;
  caps.forEach(({e,a,b})=>{const o=Math.min(a<=0?1:lin(a-.012,a+.006,p),b>=1?1:1-lin(b-.006,b+.012,p));e.style.opacity=o;e.style.visibility=o<.02?'hidden':'visible';e.style.transform=`translateY(${(1-o)*18}px)`});
  const h=M.feet[Math.round(f)]||0;ft.textContent=h+' ft up';ft.style.opacity=h>1&&p>.06?1:0;skip.classList.toggle('off',p>.93);hint.classList.toggle('on',M.cuts.some(c=>p>c[0]&&p<c[1])&&!auto);
  const T=M.towns[kind],d=cv.width/cv.clientWidth,g=Math.max(0,Math.min(T[labels[0].n].length-1,f-M.aerial));pins.style.visibility=p>M.pins?'visible':'hidden';root.classList.toggle('pinned',p>M.pins);
  if(p>M.pins)labels.forEach(({n,e},k)=>{const q=T[n],a=q[Math.floor(g)],b=q[Math.min(q.length-1,Math.floor(g)+1)],s=g%1,x=nudge((box[0]+(a[0]+(b[0]-a[0])*s)*box[2])/d,cv.clientWidth),y=(box[1]+(a[1]+(b[1]-a[1])*s)*box[3])/d;e.style.transform=`translate(${x}px,${y}px)`;e.style.opacity=lin(M.pins+k*.006,M.pins+k*.006+.02,p)*(x>8&&x<cv.clientWidth-8&&y>90?1:0)})}
 function frame(t){requestAnimationFrame(frame);if(!vis||!kind)return;const dt=Math.min(.05,(t-last)/1000||.016);last=t;
  if(auto){const k=clamp((t-auto.t)/auto.ms),e=k*k*(3-2*k),r=ride.offsetTop+(auto.a+(auto.b-auto.a)*e)*(ride.offsetHeight-innerHeight);scrollTo({top:r,behavior:'instant'});if(k>=1)auto=null}
  const was=p;p+=(goal-p)*(1-Math.exp(-dt*9));if(Math.abs(goal-p)<.00004)p=goal;const s0=snap;snap=p!==was?Math.max(0,snap-dt*8):Math.min(1,snap+dt*5);if(p!==was||dirty||s0!==snap){dirty=false;draw()}}
 const cut=()=>{const c=M.cuts.find(c=>p>c[0]-.01&&p<c[1]+.01);if(c&&!auto)auto={t:performance.now(),ms:3400,a:p,b:c[2]}};
 hint.addEventListener('click',cut);cv.addEventListener('click',cut);
 for(const e of['wheel','touchmove','keydown'])addEventListener(e,()=>{auto=null},{passive:true});
 addEventListener('scroll',read,{passive:true});addEventListener('resize',()=>{size();read()});
 new IntersectionObserver(e=>{vis=e[0].isIntersecting;dirty=true}).observe(ride);
 size();read();p=goal;window.__film={at:x=>{goal=p=x;snap=1;dirty=true;draw()},ready:()=>{const n=near(Math.round(p*(N-1)));return n===Math.round(p*(N-1))&&!!maps.get(n)},p:()=>p,auto:()=>!!auto,left:()=>N-blobs.filter(Boolean).length};requestAnimationFrame(frame)}
if(matchMedia('(prefers-reduced-motion:reduce)').matches||!window.createImageBitmap)flat();else start().catch(e=>{console.warn('Climb unavailable:',e.message);flat()});
