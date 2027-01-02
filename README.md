# Rancho Hermoza Tree Service & Lot Clearing

Website draft. Lee has to approve it before it counts as his live site.

- `index.html` and the other `.html` files are the finished pages.
- `photos/` and `img/` hold the pictures, `assets/` holds the styles and the player for the climb.
- `film/` holds the finished frames of the climb. `wide` is for computers, `tall` is for phones. The `.flow` files say how the picture moves between frames, so it glides.
- `src/` is where changes are made. To rebuild the pages: `cd src && python3 build.py`. Don't edit the `.html` files by hand, the build overwrites them.
- `src/pics/` holds the original pictures. After changing one, run `python3 pics.py` in `src` to make the web sizes.
- `src/guides.py` holds the Tree tips pages, with the source for every rule. Dates checked are `GCHECK` there and `CHECKED` in `build.py` for the permit rules. Check them again now and then.
- `src/film/` holds the Blender scripts that made the climb (`hand.py` cuts out the bare hands, `sharpen.py` sharpens the frames, `flow.py` makes the `.flow` files). The scans and satellite files they need are listed in `CREDITS.txt` and are not kept here.
- The quote form is sent by FormSubmit (formsubmit.co) to Lee's email. It only works after Lee clicks the confirmation email FormSubmit sends him on the first request.

## Launch

1. Put Lee's answers in `src/lee.py`. Each one fills in its yellow box. Only use what Lee has said.
2. Point his domain at GitHub Pages, then set `SITE` in `src/lee.py`. The build then adds the web addresses, share picture, `sitemap.xml`, `robots.txt` and `CNAME`.
3. When Lee approves, set `LIVE=True` and build. That takes off the draft bar and `noindex` (`thanks.html` keeps it). If anything is missing, the build stops, lists it and changes nothing.
4. Send a new test through the quote form from the new address.
