"""Gera docs/og.jpg: a capa que aparece quando o link do site é enviado no WhatsApp, Instagram etc."""
import io, urllib.request
from PIL import Image, ImageDraw, ImageFont, ImageFilter

B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
N = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
M = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
W, H = 1200, 630
BG, TX, MU, C1, C2, HOT = (7, 11, 16), (232, 238, 244), (138, 152, 168), (34, 211, 238), (163, 230, 53), (255, 92, 57)


def f(p, s):
    try:
        return ImageFont.truetype(p, s)
    except Exception:
        return ImageFont.load_default()


def _grad(w, h):
    g = Image.new("RGB", (w, h))
    px = g.load()
    for x in range(w):
        t = x / max(w - 1, 1)
        c = tuple(int(C1[i] + (C2[i] - C1[i]) * t) for i in range(3))
        for y in range(h):
            px[x, y] = c
    return g


def _texto_grad(img, xy, txt, fonte):
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).text(xy, txt, font=fonte, fill=255)
    bbox = mask.getbbox()
    if not bbox:
        return
    g = _grad(bbox[2] - bbox[0], bbox[3] - bbox[1])
    img.paste(g, bbox[:2], mask.crop(bbox))


def _foto(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return Image.open(io.BytesIO(r.read())).convert("RGB")


def gerar(ofertas, caminho="docs/og.jpg"):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    for x in range(0, W, 40):
        d.line([(x, 0), (x, H)], fill=(18, 26, 35))
    for y in range(0, H, 40):
        d.line([(0, y), (W, y)], fill=(18, 26, 35))
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    ImageDraw.Draw(glow).ellipse([700, -380, 1500, 380], fill=(20, 110, 125))
    img = Image.blend(img, Image.composite(glow, img, glow.convert("L").point(lambda v: 255 if v else 0)).filter(ImageFilter.GaussianBlur(120)), 0.55)
    d = ImageDraw.Draw(img)

    # marca
    d.text((64, 56), "Vy", font=f(B, 40), fill=TX)
    _texto_grad(img, (112, 56), "descontos", f(B, 40))
    d.ellipse([66, 136, 78, 148], fill=C2)
    d.text((90, 130), "OFERTAS MONITORADAS 3X AO DIA", font=f(M, 20), fill=C1)

    # título
    d.text((64, 190), "Só oferta com", font=f(B, 62), fill=TX)
    _texto_grad(img, (64, 262), "desconto real.", f(B, 62))
    d.text((64, 356), "Filtradas por nota, vendas e preço", font=f(N, 28), fill=MU)
    d.text((64, 394), "na Shopee e no Mercado Livre.", font=f(N, 28), fill=MU)

    # selo de desconto
    maior = max([int(o.get("desconto") or 0) for o in ofertas] or [0])
    if maior:
        t = f"até -{maior}%"
        tw = d.textlength(t, font=f(B, 44))
        d.rounded_rectangle([64, 474, 64 + tw + 44, 552], radius=18, fill=HOT)
        d.text((86, 484), t, font=f(B, 44), fill=(255, 255, 255))
        d.text((64 + tw + 70, 494), "vydescontos.com.br", font=f(M, 28), fill=TX)
    else:
        d.text((64, 494), "vydescontos.com.br", font=f(M, 28), fill=TX)

    # fotos de produtos
    fotos = []
    for o in ofertas:
        if len(fotos) == 3:
            break
        try:
            fotos.append((_foto(o["imagem"]), int(o.get("desconto") or 0)))
        except Exception:
            pass
    pos = [(760, 70, 300), (930, 300, 230), (720, 360, 200)]
    for (foto, desc), (x, y, s) in zip(fotos, pos):
        foto = foto.resize((s, s))
        m = Image.new("L", (s, s), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, s - 1, s - 1], radius=24, fill=255)
        sombra = Image.new("L", (s + 40, s + 40), 0)
        ImageDraw.Draw(sombra).rounded_rectangle([20, 20, s + 19, s + 19], radius=24, fill=160)
        img.paste((0, 0, 0), (x - 20, y - 6), sombra.filter(ImageFilter.GaussianBlur(14)))
        img.paste(foto, (x, y), m)
        dd = ImageDraw.Draw(img)
        dd.rounded_rectangle([x, y, x + s - 1, y + s - 1], radius=24, outline=(42, 56, 71), width=3)
        if desc:
            dd.rounded_rectangle([x + 12, y + 12, x + 108, y + 52], radius=10, fill=HOT)
            dd.text((x + 22, y + 16), f"-{desc}%", font=f(B, 26), fill=(255, 255, 255))
    img.save(caminho, "JPEG", quality=86, optimize=True)
