# python3 build.py  -> writes the pages in the folder above
import html,json,os,re,sys
from lee import *
from guides import GUIDES,GCHECK
SITE=SITE.rstrip('/')
NAME='Rancho Hermoza';TEL='905-329-3114';MAIL='leehermoza@hotmail.com';FB='https://www.facebook.com/cowboylee337/'
SV=[('tree-removal','Tree removal','Trees that need to come down, including the awkward ones.'),
('trimming-and-pruning','Trimming and pruning',"Overgrown, hanging too low or too close? We'll cut it back."),
('stump-grinding','Stump removal and grinding','Get rid of the stump so you can use the spot again.'),
('lot-clearing','Lot clearing','Trees and brush cleared so you can use the land.'),
('storm-and-emergency','Storm and emergency calls','Tree or big limb down? Call Lee.')]
TOWNS=[('Fort Erie','Ridgeway, Crystal Beach, Stevensville'),('Grimsby','Grimsby Beach'),('Lincoln','Beamsville, Vineland, Jordan'),('Niagara Falls','Chippawa'),('Niagara-on-the-Lake','Virgil, St. Davids, Queenston'),('Pelham','Fonthill, Fenwick, Ridgeville'),('Port Colborne','Sherkston'),('St. Catharines','Port Dalhousie, Merritton'),('Thorold','Port Robinson, Thorold South'),('Wainfleet','Winger, Long Beach'),('Welland','Dain City'),('West Lincoln','Smithville')]
# browser title, main heading and search description for each page. The short menu labels stay in SV and the menu.
HEAD={'index':('Tree Service in Niagara Falls, ON | Rancho Hermoza','',f'Tree removal, trimming, stump grinding and lot clearing in Niagara Falls and across Niagara. Free quotes. Call Lee at {TEL}.'),
'tree-removal':('Tree Removal in Niagara Falls & Niagara | Rancho Hermoza','Tree removal in Niagara',f'Big, leaning, dead or jammed in beside the house. Tree removal in Niagara Falls and across Niagara. Free quotes: {TEL}.'),
'trimming-and-pruning':('Tree Trimming & Pruning in Niagara | Rancho Hermoza','Tree trimming and pruning in Niagara',f'Limbs on the roof, over the driveway or blocking the light? Tree trimming and pruning in Niagara Falls and across Niagara. Free quotes: {TEL}.'),
'stump-grinding':('Stump Grinding & Removal in Niagara | Rancho Hermoza','Stump grinding and removal in Niagara',f'Old stump in the way? Stump grinding and removal in Niagara Falls and across Niagara, one stump or a bunch. Free quotes: {TEL}.'),
'lot-clearing':('Lot & Land Clearing in Niagara | Rancho Hermoza','Lot clearing in Niagara',f'Overgrown lot, new build or a back field you want back? Lot clearing in Niagara Falls and across Niagara. Free quotes: {TEL}.'),
'storm-and-emergency':('Emergency Tree Removal in Niagara | Rancho Hermoza','Emergency and storm tree removal',f'Tree or big limb down? Emergency and storm tree removal in Niagara Falls and across Niagara. Call Lee at {TEL}.'),
'service-areas':('Tree Service Areas Across Niagara | Rancho Hermoza','Tree service in every Niagara town','Tree service in every town and city in Niagara, from Grimsby to Fort Erie. See the towns, and when you need a permit to cut a tree.'),
'our-work':('Tree Removal Photos from Niagara | Rancho Hermoza','Our tree work','Real photos of tree work by Rancho Hermoza in Niagara. No stock pictures.'),
'reviews':('Customer Reviews | Rancho Hermoza Tree Service','What customers say','What customers say about Rancho Hermoza Tree Service in Niagara Falls.'),
'about':('About Lee | Rancho Hermoza Tree Service, Niagara Falls','Meet Lee','Lee runs Rancho Hermoza Tree Service and Lot Clearing in Niagara Falls. Problem trees are the specialty.'),
'contact':('Free Tree Service Quote in Niagara | Rancho Hermoza','Tell Lee about your tree',f'Get a free tree service quote in Niagara Falls or anywhere in Niagara. Call {TEL} or send the form.'),
'thanks':('Request Sent | Rancho Hermoza Tree Service','Thanks for the details','Your quote request to Rancho Hermoza Tree Service was sent.')} # thanks.html keeps noindex after launch
HEAD['tree-tips']=('Tree Tips for Niagara Homeowners | Rancho Hermoza','Tree tips for Niagara','Short answers about tree permits, oak wilt, dead ash, power lines, neighbours and firewood in Niagara, with links to the official rules.')
HEAD.update({g[0]:g[1:4] for g in GUIDES})
slug=lambda t:t.lower().replace('.','').replace(' ','-')
# what search engines read about the business. Web addresses and breadcrumbs go in once SITE is set in lee.py, hours once Lee gives them. Never ratings.
AREA=[{'@type':'City','name':f'{t}, Ontario'} for t,_ in TOWNS]
BIZ={'@type':'HomeAndConstructionBusiness','name':'Rancho Hermoza Tree Service & Lot Clearing','telephone':'+1-905-329-3114','email':MAIL,'address':{'@type':'PostalAddress','streetAddress':'8972 Thorold Stone Rd','addressLocality':'Niagara Falls','addressRegion':'ON','postalCode':'L2H 0V7','addressCountry':'CA'},'geo':{'@type':'GeoCoordinates','latitude':43.1135773,'longitude':-79.1511442},'areaServed':AREA,'sameAs':[FB]}
DAY=dict(Mo='Monday',Tu='Tuesday',We='Wednesday',Th='Thursday',Fr='Friday',Sa='Saturday',Su='Sunday')
if HOURS:BIZ['openingHoursSpecification']=[{'@type':'OpeningHoursSpecification','dayOfWeek':[DAY[d] for d in ds.split()],'opens':o,'closes':c} for _,ds,o,c in HOURS]
addr=lambda f:SITE+'/'+('' if f=='index' else f+'.html')
if SITE:BIZ.update({'@id':SITE+'/#business','url':SITE+'/','logo':SITE+'/img/favicon-192.png','image':SITE+'/img/share.jpg'})
def clock(t):
    if t=='12:00':return 'noon'
    h,m=map(int,t.split(':'));return f'{h%12 or 12}'+(f':{m:02}' if m else '')+(' am' if h<12 else ' pm')
hours=''.join(f'<br>{l}: {clock(o)} to {clock(c)}' for l,_,o,c in HOURS or [])
import datetime;ISO=datetime.datetime.strptime(GCHECK,'%B %d, %Y').strftime('%Y-%m-%d')
def data(file):
    d=[BIZ];sv=next((x for x in SV if x[0]==file),None)
    if sv:d.append({'@type':'Service','name':HEAD[file][1],'serviceType':sv[1],'description':sv[2],'areaServed':AREA,'provider':{'@id':BIZ['@id']} if SITE else {k:BIZ[k] for k in('@type','name','telephone','address')}})
    gd=next((g for g in GUIDES if g[0]==file),None)
    if gd:d.append({'@type':'Article','headline':gd[2],'description':gd[3],'inLanguage':'en-CA','dateModified':ISO,'author':{'@type':'Organization','name':BIZ['name']},'publisher':{'@type':'Organization','name':BIZ['name']}})
    if SITE and file not in('index','thanks'):d.append({'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':i+1,'name':n,'item':addr(f)} for i,(n,f) in enumerate([('Home','index')]+([('Tree tips','tree-tips')] if gd else [])+[(HEAD[file][1],file)])]})
    return '<script type="application/ld+json">'+json.dumps({'@context':'https://schema.org','@graph':d},ensure_ascii=False,separators=(',',':')).replace('</','<\\/')+'</script>'
def pic(name,sizes='100vw',alt='',attrs=''): # name: photos/x or img/x, files made by pics.py
    n=name.split('/')[1];ws=(640,1080,1600) if n=='felled-tree' else (640,1080) if name[0]=='p' else (800,1200,1600);w,h=PH[n][1:3] if n in PH else (1600,900)
    return f'<img src="{name}-{ws[1]}.webp" srcset="'+', '.join(f'{name}-{x}.webp {x}w' for x in ws)+f'" sizes="{sizes}" alt="{html.escape(alt)}" width="{w}" height="{h}"{attrs}>'
call=f'<a class="btn" href="tel:+19053293114">Call {TEL}</a>'
quote='<a class="btn alt" href="contact.html">Get a free quote</a>'
PAGES={}
def page(file,body,script='',search=''):
    t,_,desc=HEAD[file];t=html.escape(t)
    nav=''.join(f'<a href="{a}.html"{" aria-current=page" if file==a else ""}>{b}</a>' for a,b in[('our-work','Our work'),('service-areas','Service areas'),('tree-tips','Tree tips'),('reviews','Reviews'),('about','About'),('contact','Free quote')])
    sv=''.join(f'<a href="{a}.html"{" aria-current=page" if file==a else ""}>{b}</a>' for a,b,_ in SV)
    if LIVE:search=re.sub('<meta name="claude:search"[^>]*>','',search)
    robots='' if LIVE and file!='thanks' else '\n<meta name="robots" content="noindex">'
    web=f'\n<link rel="canonical" href="{addr(file)}"><meta property="og:url" content="{addr(file)}"><meta property="og:image" content="{SITE}/img/share.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">' if SITE else ''
    draft='' if LIVE else '\n<div class="draft"><p><b>Draft for Lee to approve.</b> Yellow boxes still need his info.</p></div>'
    out=f'''<!DOCTYPE html>
<html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{t}</title>{search}
<meta name="description" content="{html.escape(desc)}">{robots}{web}
<meta property="og:type" content="website"><meta property="og:site_name" content="{NAME} Tree Service &amp; Lot Clearing"><meta property="og:locale" content="en_CA"><meta property="og:title" content="{t}"><meta property="og:description" content="{html.escape(desc)}">
<link rel="icon" href="img/favicon-48.png" sizes="48x48" type="image/png"><link rel="icon" href="img/favicon-192.png" sizes="192x192" type="image/png"><link rel="apple-touch-icon" href="img/apple-touch-icon.png"><meta name="theme-color" content="#111111">
<link rel="preload" as="font" type="font/woff2" href="fonts/archivo.woff2" crossorigin>
<link rel="stylesheet" href="assets/site.css">{data(file)}</head><body>{draft}
<header><a class="logo" href="index.html"><img src="img/logo.webp" alt="" width="64" height="60"><span>{NAME}<small>Tree Service &amp; Lot Clearing</small></span></a>
<details class="menu" id="menu"><summary>Menu</summary><nav><details class="sub"><summary>Services</summary><div>{sv}</div></details>{nav}</nav></details>
<a class="btn" href="tel:+19053293114">{TEL}</a></header>
<main>{body}</main>
<footer><div class="in"><div><img src="img/logo.webp" alt="{NAME}" width="130" height="122" loading="lazy"><p>Tree Service &amp; Lot Clearing<br>8972 Thorold Stone Rd<br>Niagara Falls, ON L2H 0V7{hours}</p></div><div class="fl">{sv}</div><div class="fl">{nav}</div><div class="fl"><a href="tel:+19053293114">{TEL}</a><a href="mailto:{MAIL}">{MAIL}</a><a href="{FB}">Facebook</a></div></div></footer>
<div class="bar"><a class="btn" href="tel:+19053293114">Call Lee: {TEL}</a></div>
<script>{{const m=document.getElementById('menu'),s=m.querySelector('.sub'),q=matchMedia('(min-width:1201px)'),f=()=>{{m.open=q.matches;s.open=!q.matches}};f();q.addEventListener('change',f);m.firstElementChild.addEventListener('click',e=>{{if(q.matches)e.preventDefault()}});document.addEventListener('click',e=>{{if(q.matches&&!s.contains(e.target))s.open=false}});document.addEventListener('keydown',e=>{{if(e.key=='Escape'&&q.matches)s.open=false}})}}</script>
{script}</body></html>'''
    PAGES[file]=out
GM='https://www.google.com/maps/place/Rancho+Hermoza+Tree+Service+%26+Lot+Clearing/data=!4m2!3m1!1s0x89d34587135d5615:0xc4bd7a71c001015f'
say=lambda v:f'<blockquote><p>{html.escape(v[0])}</p><cite>{html.escape(v[1])}{", "+html.escape(v[2]) if v[2] else ""}<span>Posted on {html.escape(v[3])}</span></cite></blockquote>'
def hero(img,file,p,acts=True):
    real="/" in img;note="" if real else "<small class=note>Illustration</small>"
    return f'<section class="hero">'+pic(img if real else 'img/'+img,alt=PH[img.split("/")[1]][0] if real else '',attrs=' fetchpriority="high"')+f'{note}<div><h1>{HEAD[file][1]}</h1><p>{p}</p>'+(f'<div class="acts">{call}{quote}</div>' if acts else '')+'</div></section>'
end=f'<section class="band pine"><div class="in cta"><div><h2>Got one like this?</h2><p>Quotes are free. Call, or send a few details and a photo.</p></div><div class="acts">{call}{quote}</div></div></section>'
facts=f'<section class="facts"><div class="in"><div><h3>Free quotes</h3><p>Call Lee or send the form.</p></div><div><h3>Emergency and storm calls</h3><p>Tree down? Call {TEL}{', day or night' if EMERGENCY_24H else ''}.</p></div><div><h3>Insured, with WSIB</h3><p>Liability insurance and WSIB coverage.</p></div></div></section>'
PH={'felled-tree':('A long tree trunk on the ground, cut into sections, with a chainsaw in the sawdust',2000,933,'On the ground and cut into sections, with houses on both sides.'),
'truck-winter':('Truck hood with the Rancho Hermoza logo and a crew clearing brush in the snow',1080,1430,'Winter cleanup. We work in the snow too.'),
'giant-stump':('A man lying across the top of a huge standing log',1080,1070,'Big enough to nap on.'),
'big-saw':('A man standing beside a chainsaw with a bar taller than he is',1080,1430,'For the really big ones.'),
'giant-slab':('A man looking up at a wood slab nearly twice his height',1080,1420,'One slab from one big tree.'),
'loader':('A small wheeled loader parked in the shop',1080,1214,'The loader, back in the shop.')}
def fig(k,c=''):
    a,w,h,t=PH[k];return f'<figure class="{c}">{pic("photos/"+k,"(max-width:820px) 100vw, "+("1240px" if c else "620px"),a,' loading="lazy"')}<figcaption>{t}</figcaption></figure>'
photos='<div class="shots">'+fig('felled-tree','wide')+fig('giant-stump')+fig('truck-winter')+fig('big-saw')+'</div>'
_F=json.load(open('../film/film.json'))
def _c(a): # moment in the climb -> position in the scroll
    q=_F['p'];i=max(0,min(len(q)-2,next((k for k,v in enumerate(q) if v>a),len(q))-1));return round((i+(a-q[i])/(q[i+1]-q[i]))/_F['aerial']*_F['s'],4)
caps=[(0,.05,None,None),(_c(.17),_c(.38),'Up we go','Leaning, dead, or way too close to the house. Problem trees are our specialty.'),(_c(.44),_c(.60),'Trimming and pruning',"This limb's hanging over the roof. We cut it, then rope it down clear of the house."),(_c(.655),_c(.77),'Tree removal','When the whole tree has to go, it comes down piece by piece.'),(round(_F['s']+(1-_F['s'])*.55,4),1,'All across Niagara','From Grimsby to Fort Erie, and every town in between. Got a problem tree? Give Lee a call.')]
cap=''.join(f'<div class="cap{" last" if b==1 else ""}" data-a="{a}" data-b="{b}"><h2>{h}</h2><p>{p}</p>'+(f'<div class="acts">{call.replace("btn","btn tel")}<a class="btn dark" href="contact.html">Get a free quote</a></div>' if b==1 else '')+'</div>' for a,b,h,p in caps[1:])
GN={g[0]:g for g in GUIDES}
more=lambda a:'<ul class="svc">'+''.join(f'<li><a href="{g[0]}.html"><h3>{g[2]}</h3><p>{g[4]}</p></a></li>' for g in a)+'</ul>'
home=f'''<section id="ride" aria-label="A tree job from the climber's point of view"><div class="stage"><canvas id="cv" aria-hidden="true"></canvas>
<div class="cap open" data-a="0" data-b=".05"><h1><span class="kick">Tree service in Niagara Falls and across Niagara</span>Got a problem tree? Call Lee.</h1><p>Free quotes across Niagara. Scroll down and climb this one with us.</p><div class="acts">{call.replace("btn","btn tel")}{quote}</div></div>{cap}
<div id="pins" aria-hidden="true"></div><small class="note sat">Real satellite photo. Contains modified Copernicus Sentinel data 2025</small><div id="load" role="status">Loading the climb</div><div id="ft" aria-hidden="true">0 ft up</div><button id="hint" class="btn" type="button">Cut this branch</button><a class="skip" href="#services">Skip the climb</a></div></section>
<section class="band" id="services"><div class="in"><h2>What we do</h2><ul class="svc">'''+''.join(f'<li><a href="{a}.html"><h3>{b}</h3><p>{c}</p></a></li>' for a,b,c in SV)+f'''</ul></div></section>{facts}
<section class="band saw"><div class="in"><h2>Our work</h2>{photos}<p><a href="our-work.html">See more of our work</a></p></div></section>
<section class="band"><div class="in two"><div><h2>Where we work</h2><p class="lead">Every town and city in Niagara.</p><ul class="towns">'''+''.join(f'<li><a href="service-areas.html#{slug(t)}">{t}</a></li>' for t,_ in TOWNS)+f'''</ul><p style="margin-top:18px"><a href="tree-permits.html">Do I need a permit to cut down a tree?</a></p></div><div><h2>What customers say</h2>'''+(say(REVIEWS[0]) if REVIEWS else '<div class="todo" style="margin-top:22px"><b>Real reviews go here,</b> word for word from Google or Facebook.</div>')+f'''<p style="margin-top:18px"><a href="reviews.html">All reviews</a></p></div></div></section><section class="band saw"><div class="in"><h2>Good to know before you cut</h2>{more([GN[x] for x in('tree-permits','oak-trees','dangerous-tree-signs','moving-firewood')])}<p style="margin-top:22px"><a href="tree-tips.html">All tree tips</a></p></div></section>{end}'''
page('index',home,'<script type="module" src="assets/film.js"></script>','<link rel="preload" as="image" href="img/start-1600.webp" fetchpriority="high" media="(min-aspect-ratio:19/20)"><link rel="preload" as="image" href="img/start-tall-810.webp" fetchpriority="high" media="not all and (min-aspect-ratio:19/20)"><meta name="claude:search" content="Draft website for a tree service in Niagara. The home page is a realistic 3D scroll story seen through a climber\'s eyes: up an oak, cutting two limbs, then rising over the real Niagara. Other pages cover services, towns, reviews and a quote form.">')
CHECKED='December 30, 2026'
GRIND='<a href="stump-grinding.html">Grind the stump'
FAQ={'tree-removal':[('Do I need a permit to cut down my tree?','It depends on the town. Some towns in Niagara need a permit even for a tree in your own yard. <a href="tree-permits.html">See what we found for each town</a>, then check with your town before any cutting.'),
('What if the tree is right on the property line?',"If the base of the tree grows on the line, you and your neighbour both own it. Under Ontario's Forestry Act, you both have to agree before it is cut."),
('Can you cut down a city tree out front?','No. That one belongs to the city or town. In Niagara Falls, call the City at <a href="tel:+19053567521">905-356-7521</a>.'),
('Does a quote cost anything?',f'No, quotes are free. Call Lee at {TEL} or <a href="contact.html">send the form</a>.')],
'trimming-and-pruning':[("My neighbour's branches hang over my yard. Can you trim them?","Talk to your neighbour first. Trimming what hangs over your side is usually fine, but if it harms the tree it can turn into a legal problem. It is a lot easier when everyone agrees."),
('Can you trim a city tree out front?','No, the city or town looks after its own trees. In Niagara Falls, call the City at <a href="tel:+19053567521">905-356-7521</a>.'),
('What if there is something under the limb?','Tell Lee what is there. Heavy limbs can be roped down when there is a roof, fence or shed underneath.'),
('Does a quote cost anything?','No, quotes are free. A photo of the tree helps. <a href="contact.html">Send the details</a> or call.')],
'stump-grinding':[('Can you grind a stump if someone else took the tree down?','Yes. We take on stumps from trees that are already gone.'),
('Can you do more than one?','Yes, one stump or a bunch. Tell Lee how many and about how wide they are.'),
('The stump is in my back yard. What do you need to know?','How wide the gate is, and if there are any tight spots on the way in. Also mention any buried lines, pipes or sprinklers nearby.'),
('Can you take the tree down too?','Yes. See <a href="tree-removal.html">tree removal</a>, and ask for one quote for both.')],
'lot-clearing':[('Do I need a permit to clear a lot?',"Maybe. The Region's by-law covers woodlands of one hectare or more, and smaller ones in some towns. That counts the whole woodland, even if only part of it is on your lot. Talk to the Region and your town early, before you book any cutting. <a href=\"tree-permits.html\">More on permits</a>."),
('Can I keep some of the trees?','Yes. Tell Lee which ones you want left standing.'),
('Do you clear lots in winter?','Yes. Snow on the ground is no problem.'),
('What about the stumps?','We can grind them too, if you need it. See <a href="stump-grinding.html">stump grinding</a>.')],
'storm-and-emergency':[('What should I do first?',f'Keep everyone away from the tree. If wires are down, call 911 and your hydro company. Then call Lee at {TEL}.'),
('Do you go anywhere in Niagara?','Yes, every town and city in Niagara. <a href="service-areas.html">See the list</a>.'),
('Do I need a permit for a dead or damaged tree?','In some towns, yes. Fort Erie and Niagara-on-the-Lake can both need one even when the tree is dead. <a href="tree-permits.html">See the rules by town</a> and call your town.')]}
def faq(f):return '<section class="band faq"><div class="in"><h2>Common questions</h2>'+''.join(f'<div><h3>{q}</h3><p>{a}</p></div>' for q,a in FAQ[f])+'<p class="lead"><b>Good to know:</b> '+', '.join(f'<a href="{g[0]}.html">{g[2]}</a>' for g in GUIDES if f in g[8]).replace('?</a>, ','?</a> ')+'</p></div></section>'
def service(f,img,h,lead,when,do,ask,extra=''):
    li=lambda a:'<ul class="list">'+''.join(f'<li>{x}</li>' for x in a)+'</ul>'
    others=''.join(f'<li><a href="{a}.html"><h3>{b}</h3><p>{c}</p></a></li>' for a,b,c in SV if a!=f)
    page(f,hero(img,f,lead)+extra+f'<section class="band"><div class="in two"><div><h2>When to call</h2>{li(when)}</div><div><h2>What we do</h2>{li(do)}</div></div></section>'+(f'<section class="band pine"><div class="in two"><div><h2>All year round</h2><p class="lead">Snow on the ground is no problem. This crew is clearing brush in the middle of winter.</p></div>{fig("truck-winter")}</div></section>' if f=='lot-clearing' else '')+f'<section class="band saw"><div class="in two"><div><h2>For a quick quote</h2><p class="lead">Tell Lee these things when you call or send the form.</p></div>{li(ask)}</div></section>{faq(f)}<section class="band saw"><div class="in"><h2>Other work we do</h2><ul class="svc">{others}</ul></div></section>{end}')
service('tree-removal','photos/felled-tree','Tree removal','Big, leaning, dead or jammed in beside the house. Problem trees are our specialty.',['The tree is dead or dropping limbs','It has started to lean, or the lean is getting worse','It is too close to the house, garage or shed','The roots are lifting a driveway or walkway','It is in the way of something you want to build'],['Take a look and give you a free quote','Bring the tree down in pieces when there is no room to drop it',GRIND+' too</a>, if you want it gone'],['What town you are in','Roughly how tall the tree is','What is under or beside it: house, wires, fence, pool','If there is a gate or a tight spot to get through','A photo, if you can'])
service('trimming-and-pruning','trimming','Trimming and pruning','Limbs on the roof, over the driveway or blocking the light? We cut it back.',['Branches are touching the roof or eavestroughs','Limbs hang low over the driveway or yard','There is dead wood up in the tree','The tree is blocking light or a view','It has just gotten too big for the spot'],['Cut back limbs from the house and driveway','Take out dead, broken and rubbing branches','Rope heavy limbs down where there is something underneath'],['What town you are in','How many trees','Which limbs are bugging you','If any are close to wires','A photo, if you can'])
service('stump-grinding','photos/giant-stump','Stump removal and grinding','Old stump in the way? We grind it down so you can use the spot again.',['You keep mowing around it','Someone keeps tripping on it','It is sprouting again','You want to put in grass, a garden or a patio'],['Grind the stump down below the ground','Take on stumps from trees that are already gone','Do one stump or a bunch'],['What town you are in','How many stumps, and about how wide','How wide the gate is, if it is in a back yard','If there are any buried lines, pipes or sprinklers nearby'])
service('lot-clearing','clearing','Lot clearing','Overgrown lot, new build or a back field you want back? We clear it.',['You are getting ready to build','The lot has grown over','You want a bigger yard, a lane or a trail','There is brush and dead trees along the edge'],['Take down trees and clear brush','Keep the trees you want to keep',GRIND+'s</a>, if you need it'],['Where the lot is','About how big it is','What you want to use it for','Any trees you want left standing','If a truck can get in'])
service('storm-and-emergency','storm','Storm and emergency calls',f'Tree or big limb down? Call Lee at {TEL}.',['A tree has come down on a house, garage or car','A limb is cracked and hanging','A tree is blocking the driveway','A tree started leaning after a storm'],['Take emergency and storm calls','Remove fallen trees and broken limbs','Look over what is still standing'],['The address','What the tree is on or near','If anyone is still inside the building','If any wires are down'],'<section class="facts"><div class="in one"><div><h3>Wires down? Stay well back.</h3><p>Do not touch the tree or anything it is touching. Call 911 and your hydro company first, then call Lee.</p></div></div></section>')
page('our-work','<section class="band pine top"><div class="in"><h1>'+HEAD['our-work'][1]+'</h1><p class="lead">Real photos from Lee. No stock pictures.</p></div></section>'+f'<section class="band"><div class="in"><div class="shots">{"".join(fig(k,"wide" if k=="felled-tree" else "") for k in PH)}</div><p class="lead">More photos on <a href="{FB}">Lee\'s Facebook page</a>.</p></div></section>{end}')
PERMITS=[('Niagara-on-the-Lake','In the five urban areas (Old Town, Virgil, Queenston, St. Davids and Glendale), you need a permit before removing a private tree 12.5 cm or more across. Dead and dying trees need one too.','https://www.notl.com/trees/private-tree-protection','Town of Niagara-on-the-Lake'),
('Lincoln','In the urban area, you need a permit at 15 cm or more across. In a Natural Environment Area, any size counts. By-law 2025-40.','https://www.lincoln.ca/parks-forestry-recreation-culture/trees-urban-forestry/tree-protection','Town of Lincoln'),
('Fort Erie','Inside the urban boundary, you need a permit at 30 cm or more across. In the Natural Heritage System, smaller trees count too. A dead or hazardous tree can still need a permit. By-law 33-2024, changed in 2025.','https://www.forterie.ca/living-in-fort-erie/trees-and-forestry/tree-by-law/','Town of Fort Erie'),
('Woodlands, all of Niagara','Woodlands of one hectare or more fall under the Region\'s Woodland Conservation By-law 2020-79. In Grimsby, Niagara Falls, Niagara-on-the-Lake, Pelham, St. Catharines and West Lincoln, the Region looks after smaller woodlands too.','https://www.niagararegion.ca/water-and-environment/trees-and-forests/forestry-and-tree-cutting/','Niagara Region')]
page('service-areas',hero('niagara','service-areas','Based in Niagara Falls, working from Grimsby to Fort Erie.')+'<section class="band"><div class="in"><h2>Where we work</h2><ul class="area">'+''.join(f'<li id="{slug(a)}"><h3>{a}</h3><p>{b}</p></li>' for a,b in TOWNS)+'</ul></div></section>'
 +f'<section class="band saw" id="permits"><div class="in"><h2>Do I need a permit to cut down a tree?</h2><p class="lead">In some towns, yes, even in your own yard. Niagara-on-the-Lake, Lincoln and Fort Erie all have rules for private trees, and the Region has one for woodlands.</p><div class="acts"><a class="btn dark" href="tree-permits.html">See the rules by town</a></div></div></section>{end}')
# tree tips
SN={a:b for a,b,_ in SV}
def guide(g):
    f,_,h,_,_,short,secs,src,sv,rel=g;when=GCHECK
    if f=='tree-permits':
        when=CHECKED;src=[(f'{n}: '+('woodlands' if 'Region' in n else 'private trees'),u) for _,_,u,n in PERMITS]
        rest=[t for t,_ in TOWNS if t not in('Niagara-on-the-Lake','Lincoln','Fort Erie')]
        secs=[(a,f'<p>{b}</p>'+('<p>Council has been working on changes to this by-law, so call the Town before you plan anything.</p>' if a=='Niagara-on-the-Lake' else '')+f'<p><a href="{u}">Read it from the {n}</a></p>') for a,b,u,n in PERMITS]
        secs+=[('The other towns',f'<p>{", ".join(rest[:-1])} and {rest[-1]}: we looked and did not find a permit rule for a single tree in your own yard. That does not mean there is none. Call your town and ask before any cutting.</p><p>In Pelham, a tree can also be named a heritage or significant tree. Those are protected, even on private land.</p>'),
        ('How to measure',"<p>Lincoln and Fort Erie measure straight across the trunk, 1.37 m up from the ground. No big ruler? Wrap a tape around the trunk at that height and divide by 3.14. A trunk 94 cm around is about 30 cm across.</p>"),
        ('City trees','<p>A tree on city land is never yours to cut, even if it is right out front. In Niagara Falls, call the City at <a href="tel:+19053567521">905-356-7521</a>.</p>'),
        ('What to ask your town','<ul class="list"><li>Do I need a permit for this tree, at this size?</li><li>Does it matter that it is dead or dangerous?</li><li>What does it cost, and how long does it take?</li><li>Do I have to plant a new one?</li></ul>')]
    page(f,f'<section class="band pine top"><div class="in"><p class="crumb"><a href="tree-tips.html">Tree tips</a></p><h1 class="ask">{h}</h1><p class="lead"><b>Short answer:</b> {short}</p></div></section>'
    +'<section class="band"><div class="in guide"><article>'+''.join(f'<h2>{a}</h2>{b}' for a,b in secs)+f'</article><aside><div><h3>Need a hand?</h3><p>Quotes are free.</p><div class="acts">{call}{quote.replace("btn alt","btn dark")}</div><p class="sv">'+'<br>'.join(f'<a href="{x}.html">{SN[x]}</a>' for x in sv)+'</p></div><div><h3>Where this comes from</h3><ul>'+''.join(f'<li><a href="{u}">{html.escape(n)}</a></li>' for n,u in src)+f'</ul><p>Checked {when}. Rules change, so confirm before you cut.</p></div></aside></div></section><section class="band saw"><div class="in"><h2>More tree tips</h2>{more([GN[x] for x in rel])}</div></section>')
for g in GUIDES:guide(g)
page('tree-tips',f'<section class="band pine top"><div class="in"><h1>{HEAD["tree-tips"][1]}</h1><p class="lead">Short answers to the things people ask before they call. Every rule links to the town, the Region or the government page it came from.</p></div></section><section class="band"><div class="in">{more(GUIDES)}</div></section>{end}')
page('reviews',hero('climb','reviews','In their own words.',False)+f'<section class="band"><div class="in"><div class="says">'+(''.join(map(say,REVIEWS)) or '<div class="todo"><b>Real review:</b> word for word, with first name and town.</div>'*3)+f'</div><p class="lead">Already a customer? A review really helps a local business. Leave one on <a href="{REVIEW_LINK or GM}">Google</a> or <a href="{FB}">Facebook</a>.</p></div></section>{end}')
box=lambda b,t,st='':f'<div class="todo"{st}><b>{b}</b> {t}</div>'
story=(f'<p class="lead">Doing tree work since {SINCE}.</p>' if SINCE else '')+''.join(f'<p class="lead">{html.escape(p)}</p>' for p in STORY or [])+('<h3 style="margin-top:26px">Certifications</h3><ul class="ticks">'+''.join(f'<li>{html.escape(c)}</li>' for c in CERTS)+'</ul>' if CERTS else '')
boxes=(box("Lee's story:",'how he got into tree work and where the name comes from.') if not STORY else '')+(box('How long:','what year did he start doing tree work?') if SINCE is None else '')+(box('Certifications:','which ones does he have? This box comes out if there are none to list.') if CERTS is None else '')
page('about',hero('photos/truck-winter','about','Lee runs Rancho Hermoza Tree Service &amp; Lot Clearing out of Niagara Falls.')+f'<section class="band"><div class="in two"><div><h2>Problem trees are the specialty</h2><p class="lead">Leaning over the roof, wedged between two houses or dead at the top. Those are the ones to call Lee about.</p><p class="lead">You call, he takes a look, and the quote is free.</p>{story}</div><div class="stack">{fig('giant-stump')}{boxes}</div></div></section>{facts}{end}')
# The form is sent by FormSubmit (formsubmit.co), which emails it to Lee. The very first request makes FormSubmit send Lee a confirmation email.
# Nothing is delivered until he clicks it. Once he has, take out the yellow box on the contact page.
opt=lambda a:''.join(f'<option>{x}</option>' for x in a)
form=f'''<form id="f" action="https://formsubmit.co/{MAIL}" method="POST" enctype="multipart/form-data"><input type="hidden" name="_subject" value="Quote request from the website"><input type="hidden" name="_template" value="table"><input class="hp" type="text" name="_honey" tabindex="-1" autocomplete="off" aria-hidden="true">
<label for="n">Your name<input id="n" name="Name" autocomplete="name" required></label><label for="p">Phone number<input id="p" name="Phone" type="tel" autocomplete="tel" required></label><label for="e">Email, if you'd like a written reply<input id="e" name="email" type="email" autocomplete="email"></label><label for="w">Town<select id="w" name="Town" required><option value="">Pick your town</option>{opt(t for t,_ in TOWNS)}</select></label><label for="j">What do you need?<select id="j" name="Job">{opt(['Tree removal','Trimming or pruning','Stump removal or grinding','Lot clearing','Storm or emergency','Not sure'])}</select></label><label for="t">When do you need it?<select id="t" name="When">{opt(['As soon as possible','In the next month','In the next few months','Just looking for a price'])}</select></label><label for="d">What's going on with it?<textarea id="d" name="Details" rows="4"></textarea></label><label for="a">Photo of the tree, if you have one<input id="a" name="attachment" type="file" accept="image/*"></label>
<button class="btn">Send to Lee</button><p id="m" role="status">Tree down right now? Don't wait on the form, call <a href="tel:+19053293114">{TEL}</a>.</p><p>The form is sent through FormSubmit, which emails it to Lee. You can also email <a href="mailto:{MAIL}">{MAIL}</a>.</p></form>'''
fs='''<script>{const f=document.getElementById('f'),a=document.getElementById('a'),m=document.getElementById('m'),b=f.querySelector('button'),MB=1048576;let busy=null;
const nx=document.createElement('input');nx.type='hidden';nx.name='_next';nx.value=new URL('thanks.html',location.href).href;f.append(nx);
// phone photos are big: shrink before sending
const shrink=async()=>{const x=a.files[0];if(!x||x.size<MB)return;try{const i=await createImageBitmap(x),k=Math.min(1,1800/Math.max(i.width,i.height)),c=document.createElement('canvas');c.width=Math.round(i.width*k);c.height=Math.round(i.height*k);c.getContext('2d').drawImage(i,0,0,c.width,c.height);const o=await new Promise(r=>c.toBlob(r,'image/jpeg',.82));if(o&&o.size<x.size){const d=new DataTransfer;d.items.add(new File([o],x.name.replace(/\\.[^.]*$/,'')+'.jpg',{type:'image/jpeg'}));a.files=d.files}}catch{}};
a.addEventListener('change',()=>{busy=shrink()});
f.addEventListener('submit',async e=>{e.preventDefault();b.disabled=true;b.textContent='Sending';await busy;if(a.files[0]&&a.files[0].size>9*MB){m.textContent='That photo is too big to send. Pick a smaller one, or take it off and call Lee.';b.disabled=false;b.textContent='Send to Lee';return}f.querySelector('[name=_subject]').value='Quote request: '+f.Job.value+', '+f.Town.value;HTMLFormElement.prototype.submit.call(f)});
addEventListener('pageshow',()=>{b.disabled=false;b.textContent='Send to Lee'})}</script>'''
cbox=(box('Hours:','what days and times should people call? Are emergency calls really day and night?',' style="margin-top:24px"') if HOURS is None or EMERGENCY_24H is None else '')+('' if FORM_ON else box('Lee, turn the form on:','send one test request, then click the link in the email you get from FormSubmit. Until then, requests will not reach you.',' style="margin-top:16px"'))
page('contact',f'<section class="band pine"><div class="in two"><div><h1>{HEAD['contact'][1]}</h1><p class="lead">The quickest way is to call. Quotes are free.</p><a class="big" href="tel:+19053293114">{TEL}</a><p class="lead"><a href="mailto:{MAIL}">{MAIL}</a></p><p class="lead">8972 Thorold Stone Rd<br>Niagara Falls, ON L2H 0V7</p>{f'<p class="lead">{hours[4:]}</p>' if hours else ''}{cbox}</div>{form}</div></section>',fs)
page('thanks',f'<section class="band pine top"><div class="in"><h1>{HEAD["thanks"][1]}</h1><p class="lead">Your request is on its way to Lee. If it is urgent, call him.</p><div class="acts">{call}<a class="btn alt" href="index.html">Back to the home page</a></div></div></section>')
# ---- launch check: nothing is written unless everything passes
if SITE and not re.fullmatch(r'https://[a-z0-9.-]+\.[a-z]{2,}',SITE):sys.exit('SITE in lee.py should look like https://www.example.ca')
if LIVE:
    bad=[m for ok,m in[(SITE,'SITE is empty: no domain yet'),(INSURED,'INSURED: Lee has not confirmed the insurance and WSIB are current'),(PHOTOS_OK,'PHOTOS_OK: the people in the photos have not said yes')] if not ok]
    bad+=[f'{f}.html still has {n} yellow box'+'es'*(n>1) for f,p in PAGES.items() if (n:=p.count('class="todo"'))]
    if bad:sys.exit('Not ready to go live. Nothing was changed.\n- '+'\n- '.join(bad))
for f,p in PAGES.items():open(f'../{f}.html','w').write(p)
import shutil;shutil.copy('film.js','../assets/film.js')
extra={'CNAME':SITE[8:]+'\n','robots.txt':f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n','sitemap.xml':'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'<url><loc>{addr(f)}</loc></url>\n' for f in PAGES if f!='thanks')+'</urlset>\n'}
for f,t in extra.items():
    if SITE:open('../'+f,'w').write(t)
    elif os.path.exists('../'+f):os.remove('../'+f)
print(len(PAGES),'pages,','LIVE' if LIVE else 'draft')
