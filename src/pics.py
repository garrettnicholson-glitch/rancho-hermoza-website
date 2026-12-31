# python3 pics.py -> writes the web-sized pictures from the originals in pics/. Needs Pillow. Run it when a picture changes, then build.py.
import os
from PIL import Image
os.chdir(os.path.dirname(os.path.abspath(__file__)))
def out(n,w,d,q=74):
    i=Image.open(f'pics/{n}.jpg').convert('RGB');i.resize((w,round(i.height*w/i.width)),Image.LANCZOS).save(f'../{d}/{n}-{w}.webp',quality=q,method=6)
for n in('climb','trimming','storm','clearing','niagara'):[out(n,w,'img') for w in(800,1200,1600)]
out('start',1600,'img');out('start-tall',810,'img')
for n in('felled-tree','truck-winter','giant-stump','big-saw','giant-slab','loader'):[out(n,w,'photos') for w in((640,1080,1600) if n=='felled-tree' else (640,1080))]
L=Image.open('pics/logo.png').convert('LA');L.resize((260,round(L.height*260/L.width)),Image.LANCZOS).save('../img/logo.webp',lossless=True)
for n,s in(('favicon-48.png',48),('favicon-192.png',192),('apple-touch-icon.png',180)): # white logo on the site's green
    b=Image.new('RGB',(720,720),'#173f2c');w=660;l=L.resize((w,round(L.height*w/L.width)),Image.LANCZOS);b.paste(Image.new('RGB',l.size,'white'),((720-w)//2,(720-l.height)//2),l.getchannel('A'));b.resize((s,s),Image.LANCZOS).save('../img/'+n,optimize=True)
