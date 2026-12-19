#!/usr/bin/env python3
"""Met à jour la section « Disponible » de docs/index.html d'après la boutique SumUp.

- Lit la liste des œuvres de la boutique (données publiques de chaque page produit).
- Garde celles qui sont en stock et en tire MAX_CARDS au hasard, toutes catégories confondues
  (nouveau tirage à chaque passage de l'Action, soit toutes les heures).
- Télécharge et réduit les images dans docs/images/boutique/.
- Réécrit le bloc entre <!--BOUTIQUE:DEBUT--> et <!--BOUTIQUE:FIN--> dans docs/index.html.

Si la boutique est injoignable, la page n'est PAS modifiée (le site garde sa dernière version).
Aucune dépendance obligatoire ; Pillow (facultatif) sert à réduire les images.
"""
import html, json, os, random, re, struct, sys, time, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "docs")
INDEX = os.path.join(SITE, "index.html")
IMG_DIR = os.path.join(SITE, "images", "boutique")

# ---- Réglages -------------------------------------------------------------
SHOP = "https://boutique.edouardfabre.fr"
CATEGORIES = ["/catégorie/gouache"]   # catégories toujours lues ; les autres (huile, aquarelle…) sont découvertes seules
MAX_CARDS = 8                         # nombre d'œuvres affichées sur l'accueil (maximum)
IMG_WIDTH = 1000                      # largeur maximale des images, en pixels
# ---------------------------------------------------------------------------

NB = " "
UA = {"User-Agent": "Mozilla/5.0 (compatible; fabreed-site-sync/1.0)"}
e = html.escape


def fetch_bytes(url, retries=3):
    """Retourne les octets, ou None si la page n'existe pas (404). Lève une erreur si le réseau échoue."""
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.read()
        except urllib.error.HTTPError as err:
            if err.code == 404:
                return None
            last = err
        except Exception as err:  # réseau, délai dépassé…
            last = err
        time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"échec de {url} : {last}")


def fetch_text(url):
    b = fetch_bytes(url)
    return None if b is None else b.decode("utf-8", "replace")


def ld_nodes(page):
    nodes = []
    for m in re.finditer(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', page, re.S | re.I):
        try:
            data = json.loads(m.group(1))
        except ValueError:
            continue
        for d in (data if isinstance(data, list) else [data]):
            nodes.extend(d.get("@graph", [d]) if isinstance(d, dict) else [])
    return nodes


def list_category(cat):
    """[(nom, url), …] de toutes les pages de la catégorie. None si la boutique n'a pas répondu."""
    base = SHOP + urllib.parse.quote(cat)
    seen, out = set(), []
    for page in range(1, 30):
        text = fetch_text(base if page == 1 else f"{base}?page={page}")
        if text is None:
            if page == 1:
                return None
            break
        new = 0
        for n in ld_nodes(text):
            if n.get("@type") == "ItemList":
                for it in n.get("itemListElement", []):
                    url, name = it.get("item"), it.get("name", "")
                    if url and url not in seen:
                        seen.add(url); out.append((name, url)); new += 1
        if not new:
            break
    return out


def load_product(url):
    text = fetch_text(url)
    if text is None:
        return None
    for n in ld_nodes(text):
        if n.get("@type") == "Product":
            offers = n.get("offers") or {}
            if isinstance(offers, list):
                offers = offers[0] if offers else {}
            images = n.get("image") or []
            if isinstance(images, str):
                images = [images]
            avail = str(offers.get("availability", ""))
            try:
                price = float(offers.get("price"))
            except (TypeError, ValueError):
                price = None
            return {
                "name": (n.get("name") or "").strip(),
                "desc": n.get("description") or "",
                "image": images[0] if images else None,
                "price": price,
                "url": n.get("url") or url,
                "in_stock": not re.search(r"OutOfStock|SoldOut|Discontinued", avail, re.I),
            }
    return None


def order_key(item):
    nums = re.findall(r"\d+", item[0])
    return int(nums[-1]) if nums else -1


def parse_desc(desc):
    medium = re.search(r"M[ée]dium\s*:\s*(.+)", desc, re.I)
    fmt = re.search(r"(\d+(?:[.,]\d+)?)\s*[x×]\s*(\d+(?:[.,]\d+)?)\s*cm", desc, re.I)
    tech, framed = None, False
    if medium:
        tech = medium.group(1).strip()
        framed = bool(re.search(r"encadr", tech, re.I))
        tech = re.sub(r"[, ]*vendu[e]?s?\s+encadr[ée]e?s?", "", tech, flags=re.I).strip(" ,.")
        tech = tech[:1].upper() + tech[1:] if tech else None
    dim = None
    if fmt:
        dim = f"{fmt.group(1)}{NB}×{NB}{fmt.group(2)}{NB}cm".replace(".", ",")
        if framed:
            dim += ", encadrée"
    return tech, dim


def money(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".") if v is not None else ""
    return s.replace(".", ",")


def png_size(b):
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", b[16:24])
    return None


def get_image(url):
    """Retourne (chemin relatif dans docs/, largeur, hauteur). Retombe sur l'URL d'origine si besoin."""
    key = re.sub(r"[^A-Za-z0-9_-]", "", url.rstrip("/").split("/")[-1])[:60] or "img"
    rel = f"images/boutique/{key}.jpg"
    path = os.path.join(SITE, rel)
    try:
        from PIL import Image
    except ImportError:
        Image = None
    if Image and os.path.exists(path):
        with Image.open(path) as im:
            return rel, im.width, im.height
    try:
        data = fetch_bytes(url)
        if data is None:
            raise RuntimeError("image introuvable")
        if Image:
            import io
            with Image.open(io.BytesIO(data)) as im:
                im = im.convert("RGB")
                im.thumbnail((IMG_WIDTH, IMG_WIDTH * 2))
                os.makedirs(IMG_DIR, exist_ok=True)
                im.save(path, "JPEG", quality=82, progressive=True)
                return rel, im.width, im.height
        size = png_size(data)
        return url, (size[0] if size else 3), (size[1] if size else 2)
    except Exception as err:
        print(f"  ! image non téléchargée ({err}) : {url}", file=sys.stderr)
        return url, 3, 2


def card(p, img):
    src, w, h = img
    tech, dim = parse_desc(p["desc"])
    metas = " · ".join(x for x in (tech, dim) if x)
    meta = f'<div class="meta"><span>{e(metas)}</span></div>\n' if metas else ""
    price = f'<span class="price">{money(p["price"])}{NB}€</span>' if p["price"] is not None else "<span></span>"
    alt = f'{tech or "Peinture"}, {p["name"]}'
    return (
        f'<article class="card">\n'
        f'<div class="ph" style="aspect-ratio:{w}/{h}"><img src="{e(src)}" width="{w}" height="{h}" alt="{e(alt)}" loading="lazy" decoding="async"></div>\n'
        f'<h3><a class="card-link" href="{e(p["url"])}" target="_blank" rel="noopener">{e(p["name"])}</a></h3>\n'
        f'{meta}'
        f'<div class="meta meta--price">{price}</div>\n'
        f'</article>'
    )


def discover_categories():
    """Catégories publiées par la boutique (plan du site). Liste vide si indisponible."""
    try:
        text = fetch_text(SHOP + "/sitemap.categories.xml")
    except Exception:
        return []
    paths = [urllib.parse.unquote(urllib.parse.urlparse(u).path)
             for u in re.findall(r"<loc>([^<]+)</loc>", text or "")]
    return [p for p in paths if p.startswith("/cat")]


def collect():
    """Liste d'œuvres en stock tirées au hasard parmi toutes les catégories de la boutique.
    None si la boutique est injoignable."""
    cats = list(CATEGORIES)
    for c in discover_categories():
        if c not in cats:
            cats.append(c)
    per_cat, seen = [], set()
    for cat in cats:
        items = list_category(cat)
        if items is None:      # catégorie absente (pas encore créée) : on l'ignore
            continue
        items = [it for it in items if it[1] not in seen]
        seen.update(it[1] for it in items)
        items.sort(key=order_key, reverse=True)
        per_cat.append(items)
    if not per_cat:
        return None
    mixed = [it for items in per_cat for it in items]
    random.shuffle(mixed)      # tirage au hasard parmi toutes les œuvres de la boutique
    picked = []
    for name, url in mixed:
        p = load_product(url)
        if p and p["in_stock"] and p["name"]:
            picked.append(p)
            if len(picked) >= MAX_CARDS:
                break
    return picked


def render(picked):
    if not picked:
        grid = ('<p class="empty-shop">Toutes les œuvres sont parties pour le moment. '
                'La prochaine mise en ligne est annoncée sur Instagram.</p>')
        return grid, None
    cards = [card(p, get_image(p["image"])) if p["image"] else card(p, ("", 3, 2)) for p in picked]
    prices = [p["price"] for p in picked if p["price"] is not None]
    return "\n".join(cards), (money(min(prices)) if prices else None)


def prune_images(keep):
    if not os.path.isdir(IMG_DIR):
        return
    for f in os.listdir(IMG_DIR):
        if f.endswith(".jpg") and f"images/boutique/{f}" not in keep:
            os.remove(os.path.join(IMG_DIR, f))


# ---- Diaporama d'ouverture (accueil, version ordinateur) ----------------------
# La photo actuelle (images/hero.jpg) reste la première. Toute photo déposée dans
# docs/images/diaporama/ (01.jpg, 02.jpg…) s'ajoute à la suite, dans l'ordre des noms.
# Sans photo dans ce dossier, l'accueil reste exactement comme avant. Mobile : photo fixe.
SLIDES_DIR = os.path.join(SITE, "images", "diaporama")
SLIDES_EXT = (".jpg", ".jpeg", ".webp")
SLIDES_MAX = 8                 # photos au total, la première comprise
SLIDES_DELAY = 6000            # durée d'affichage de chaque photo, en millisecondes
SLIDES_ALT = "Edouard Fabre peignant sur le motif, sur le littoral breton"

SLIDES_JS = """(function(){
var box=document.querySelector('.slides');if(!box)return;
if(!window.matchMedia('(min-width:641px)').matches)return;
var extra=[].slice.call(box.querySelectorAll('img.slide')),all=[box.querySelector('picture')].concat(extra);
var dots=[].slice.call(box.querySelectorAll('.slides-dot')),btn=box.querySelector('.slides-pause');
var delay=parseInt(box.getAttribute('data-delay'),10)||6000,cur=0,z=1,timer=null;
var paused=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
function load(i){var e=all[i];if(!e)return;var s=e.getAttribute('data-src');if(s){e.src=s;e.removeAttribute('data-src');}}
function mark(){dots.forEach(function(d,k){d.setAttribute('aria-current',k===cur?'true':'false');});}
function show(i){
if(i===cur)return;cur=i;load(i);load((i+1)%all.length);
if(i===0){extra.forEach(function(e){e.classList.remove('is-on');});}
else{var el=all[i];z+=1;el.style.zIndex=z;el.classList.add('is-on');
setTimeout(function(){if(cur!==i)return;extra.forEach(function(e){if(e!==el)e.classList.remove('is-on');});},1400);}
mark();}
function next(){show((cur+1)%all.length);}
function stop(){if(timer){clearTimeout(timer);timer=null;}}
function plan(){stop();if(paused||document.hidden)return;timer=setTimeout(function(){next();plan();},delay);}
function label(){if(btn){btn.textContent=paused?'Lecture':'Pause';btn.setAttribute('aria-label',paused?'Relancer le diaporama':'Mettre le diaporama en pause');}}
dots.forEach(function(d,k){d.addEventListener('click',function(){show(k);plan();});});
if(btn)btn.addEventListener('click',function(){paused=!paused;label();plan();});
box.addEventListener('focusin',stop);box.addEventListener('focusout',plan);
document.addEventListener('visibilitychange',plan);
window.addEventListener('load',function(){load(1);});
label();mark();plan();
})();"""


def slides_markup(block):
    """HTML de l'ouverture : photo seule, ou diaporama si des photos sont dans images/diaporama."""
    m = re.search(r"<picture.*?</picture>", block, re.S)
    if not m:
        return None
    base = re.sub(r"<picture[^>]*>", "<picture>", m.group(0), count=1)
    files = []
    if os.path.isdir(SLIDES_DIR):
        files = sorted(f for f in os.listdir(SLIDES_DIR)
                       if f.lower().endswith(SLIDES_EXT) and not f.startswith("."))[:SLIDES_MAX - 1]
    if not files:
        return "\n" + base + "\n"
    try:
        from PIL import Image
    except ImportError:
        Image = None
    imgs, dots = [], []
    total = len(files) + 1
    for k in range(total):
        dots.append(f'<button type="button" class="slides-dot" aria-label="Photo {k + 1} sur {total}" '
                    f'aria-current="{"true" if k == 0 else "false"}"></button>')
    for f in files:
        w, h = 2000, 1124
        if Image:
            try:
                with Image.open(os.path.join(SLIDES_DIR, f)) as im:
                    w, h = im.width, im.height
            except Exception:
                pass
        imgs.append(f'<img class="slide" data-src="images/diaporama/{e(f)}" width="{w}" height="{h}" '
                    f'alt="{e(SLIDES_ALT)}" decoding="async">')
        size = os.path.getsize(os.path.join(SLIDES_DIR, f)) // 1024
        if size > 900:
            print(f"  ! {f} pèse {size} Ko : visez moins de 600 Ko pour garder un accueil rapide.", file=sys.stderr)
    return (
        f'\n<div class="slides" data-delay="{SLIDES_DELAY}" role="group" aria-roledescription="carrousel" '
        f'aria-label="Photos d\'ouverture">\n{base}\n' + "\n".join(imgs) + "\n"
        f'<div class="slides-ui"><div class="slides-dots">{"".join(dots)}</div>'
        f'<button type="button" class="slides-pause label">Pause</button></div>\n'
        f'<script>{SLIDES_JS}</script>\n</div>\n'
    )


def update_slides():
    if not os.path.exists(INDEX):
        return
    page = open(INDEX, encoding="utf-8").read()
    m = re.search(r"(<!--DIAPORAMA:DEBUT-->)(.*?)(<!--DIAPORAMA:FIN-->)", page, re.S)
    if not m:
        return
    block = slides_markup(m.group(2))
    if block is None or block == m.group(2):
        return
    open(INDEX, "w", encoding="utf-8").write(page[:m.start(2)] + block + page[m.end(2):])
    print("Diaporama d'ouverture mis à jour.")


def main():
    update_slides()
    try:
        picked = collect()
    except Exception as err:
        print(f"Boutique injoignable : {err}\nLa page n'est pas modifiée.", file=sys.stderr)
        return 0
    if picked is None:
        print("Boutique injoignable : la page n'est pas modifiée.", file=sys.stderr)
        return 0
    grid, minprice = render(picked)
    page = open(INDEX, encoding="utf-8").read()
    new = re.sub(r"(<!--BOUTIQUE:DEBUT-->).*?(<!--BOUTIQUE:FIN-->)",
                 lambda m: f"{m.group(1)}\n{grid}\n{m.group(2)}", page, flags=re.S)
    if minprice:
        new = re.sub(r"(<!--PRIX-->).*?(<!--/PRIX-->)", lambda m: f"{m.group(1)}{minprice}{m.group(2)}", new, flags=re.S)
    if new == page:
        print("Rien à changer.")
    else:
        open(INDEX, "w", encoding="utf-8").write(new)
        print(f"Section Disponible mise à jour : {len(picked)} œuvre(s).")
    keep = set(re.findall(r'src="(images/boutique/[^"]+)"', new))
    prune_images(keep)
    for p in picked:
        print(f"  - {p['name']} · {money(p['price'])} € · {p['url']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
