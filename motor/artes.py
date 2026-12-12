"""Artes do Instagram na identidade do site (fundo escuro, ciano -> verde).
Feed 1080x1350 (carrossel e educativo) e vertical 1080x1920 (stories e Reels)."""
import glob, io, os, urllib.request
from PIL import Image, ImageDraw, ImageFont, ImageOps

W, H, HS = 1080, 1350, 1920
BG, S1, S2, BD, BD2 = (7, 11, 16), (13, 19, 27), (18, 26, 36), (28, 39, 51), (42, 56, 71)
TX, MU, C1, C2, HOT, GOLD = (232, 238, 244), (138, 152, 168), (34, 211, 238), (163, 230, 53), (255, 92, 57), (245, 196, 81)
X = 90
LOJAS4 = "Shopee · Mercado Livre · Magalu · Amazon"


def _achar(padroes):
    for p in padroes:
        achou = sorted(glob.glob(p, recursive=True))  # sem recursive o "**" não desce em /opentype/inter/
        if achou:
            return achou[0]
    return None


# Inter/JetBrains Mono no GitHub Actions (apt fonts-inter fonts-jetbrains-mono); Segoe/Consolas no Windows; DejaVu de reserva
FONTES = {
    "x": _achar(["/usr/share/fonts/**/Inter-ExtraBold.*", "/usr/share/fonts/**/Inter*Bold*.otf", "C:/Windows/Fonts/seguibl.ttf",
                 "C:/Windows/Fonts/segoeuib.ttf", "/usr/share/fonts/**/InterVariable.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]),
    "b": _achar(["/usr/share/fonts/**/Inter-Bold.*", "/usr/share/fonts/**/Inter*Bold*.otf", "C:/Windows/Fonts/segoeuib.ttf",
                 "/usr/share/fonts/**/InterVariable.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]),
    "r": _achar(["/usr/share/fonts/**/Inter-Medium.*", "/usr/share/fonts/**/Inter-Regular.*", "C:/Windows/Fonts/segoeui.ttf",
                 "/usr/share/fonts/**/InterVariable.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]),
    "m": _achar(["/usr/share/fonts/**/JetBrainsMono-Bold.ttf", "C:/Windows/Fonts/consolab.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"]),
}

PESO = {"x": 800, "b": 700, "r": 500}


def f(tipo, tam):
    try:
        fonte = ImageFont.truetype(FONTES[tipo], tam)
    except Exception:
        return ImageFont.load_default()
    if "Variable" in (FONTES[tipo] or "") and tipo in PESO:  # Inter variável (alguns Ubuntu só trazem essa)
        try:
            fonte.set_variation_by_axes([PESO[tipo]])
        except Exception:
            pass
    return fonte


def caber(txt, tipo, tam, largura=None):
    """Fonte do maior tamanho (até `tam`) em que o texto cabe numa linha."""
    largura = largura or (W - 2 * X)
    medir = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    fonte = f(tipo, tam)
    while tam > 20 and medir.textlength(txt, font=fonte) > largura:
        tam -= 2; fonte = f(tipo, tam)
    return fonte


def linha(d, xy, txt, tipo, tam, cor, largura=None, anchor="ls"):
    """Uma linha de texto que nunca passa da margem: diminui a fonte até caber."""
    largura = largura or (W - 2 * X)
    fonte = f(tipo, tam)
    while tam > 20 and d.textlength(txt, font=fonte) > largura:
        tam -= 2; fonte = f(tipo, tam)
    d.text(xy, txt, font=fonte, fill=cor, anchor=anchor)
    return fonte


def brl(v):
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def vendas_txt(v):
    if not v:
        return ""
    if v >= 1000:
        return (f"{v / 1000:.0f}" if v >= 10000 else f"{v / 1000:.1f}".replace(".", ",")) + " mil vendidos"
    return f"{v} vendidos"


# ---------- base ----------
def _grad(w, h):
    w, h = int(round(w)), int(round(h))
    m = Image.linear_gradient("L").rotate(90, expand=True).resize((max(w, 1), max(h, 1)))
    return Image.composite(Image.new("RGB", (max(w, 1), max(h, 1)), C2), Image.new("RGB", (max(w, 1), max(h, 1)), C1), ImageOps.mirror(m))


def fundo(h=H):
    im = Image.new("RGB", (W, h), BG); d = ImageDraw.Draw(im)
    for x in range(0, W + 1, 54):
        d.line([(x, 0), (x, h)], fill=(14, 21, 29))
    for y in range(0, h + 1, 54):
        d.line([(0, y), (W, y)], fill=(14, 21, 29))
    # brilho ciano no canto de cima
    r = Image.radial_gradient("L").resize((1800, 1800))
    a = ImageOps.invert(r).point(lambda v: int(max(0, v - 70) * 0.42))
    glow = Image.new("RGB", (1800, 1800), C1)
    im.paste(glow, (int(W * .85) - 900, -960), a)
    # escurece o pé
    v = Image.linear_gradient("L").resize((W, h // 2)).point(lambda x: int(x * .8))
    im.paste(Image.new("RGB", (W, h // 2), BG), (0, h - h // 2), v)
    return im


def texto_grad(im, xy, txt, fonte, anchor="la"):
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = (int(round(v)) for v in d.textbbox(xy, txt, font=fonte, anchor=anchor))
    mask = Image.new("L", im.size, 0); ImageDraw.Draw(mask).text(xy, txt, font=fonte, fill=255, anchor=anchor)
    camada = Image.new("RGB", im.size, BG); camada.paste(_grad(x1 - x0, y1 - y0), (x0, y0))
    im.paste(camada, (0, 0), mask)
    return x1


def quebra(d, txt, fonte, largura):
    linhas, atual = [], ""
    for p in (txt or "").split():
        t = (atual + " " + p).strip()
        if d.textlength(t, font=fonte) <= largura or not atual:
            atual = t
        else:
            linhas.append(atual); atual = p
    return linhas + ([atual] if atual else [])


def bloco(d, txt, xy, fonte, cor, largura, entre=1.15, max_linhas=9, anchor="la"):
    x, y = xy
    linhas = quebra(d, txt, fonte, largura)
    if len(linhas) > max_linhas:
        linhas = linhas[:max_linhas]; linhas[-1] = linhas[-1].rstrip(".,;") + "…"
    tam = fonte.size
    for l in linhas:
        d.text((x, y), l, font=fonte, fill=cor, anchor=anchor); y += int(tam * entre)
    return y


def topo(im, i=None, n=None):
    d = ImageDraw.Draw(im)
    fm = f("m", 30)
    d.text((X, 118), "VY", font=fm, fill=TX, anchor="ls")
    texto_grad(im, (X + d.textlength("VY ", font=fm), 118), "DESCONTOS", fm, anchor="ls")
    if i:
        d.text((W - X, 118), f"{i:02d} / {n:02d}", font=f("m", 26), fill=MU, anchor="rs")


def pe(im, extra=None):
    d = ImageDraw.Draw(im); h = im.height
    im.paste(_grad(180, 6), (X, h - 110))
    d.text((W - X, h - 92), "@vydescontos", font=f("m", 26), fill=MU, anchor="rs")
    if extra:
        linha(d, (X, h - 150), extra, "b", 32, TX)


def pilula(im, xy, txt, cor=C1, tam=28):
    d = ImageDraw.Draw(im); fm = f("m", tam)
    w = d.textlength(txt, font=fm); x, y = xy
    d.rounded_rectangle([x, y, x + w + 48, y + tam * 2.05], radius=tam, outline=cor, width=2)
    d.text((x + 24, y + tam * 1.03), txt, font=fm, fill=cor, anchor="lm")
    return x + w + 48


_FOTOS = {}


def foto(url):
    if url not in _FOTOS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                _FOTOS[url] = Image.open(io.BytesIO(r.read())).convert("RGB")
        except Exception as e:
            print("Aviso: foto não baixou", url[:60], e); _FOTOS[url] = None
    return _FOTOS[url]


def painel_foto(im, it, caixa, raio=36, selo=True):
    """Foto do produto num cartão branco arredondado (as fotos das lojas têm fundo branco)."""
    x0, y0, x1, y1 = caixa
    pn = Image.new("RGB", (x1 - x0, y1 - y0), "white")
    ft = foto(it.get("img") or it.get("imagem") or "")
    if ft:
        ft = ft.copy(); ft.thumbnail((int(pn.width * .86), int(pn.height * .86)))
        pn.paste(ft, ((pn.width - ft.width) // 2, (pn.height - ft.height) // 2))
    m = Image.new("L", pn.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, pn.width - 1, pn.height - 1], raio, fill=255)
    im.paste(pn, (x0, y0), m)
    d = ImageDraw.Draw(im)
    if selo and it.get("d"):
        fb = f("x", 54); t = f"-{it['d']}%"; w = d.textlength(t, font=fb)
        d.rounded_rectangle([x0 + 28, y0 + 28, x0 + 68 + w, y0 + 120], 22, fill=HOT)
        d.text((x0 + 48 + w / 2, y0 + 74), t, font=fb, fill="white", anchor="mm")


def preco_bloco(im, it, x, y, tam=104):
    d = ImageDraw.Draw(im)
    fim = texto_grad(im, (x, y), brl(it["p"]), f("x", tam), anchor="ls")
    if it.get("a") and it["a"] > it["p"]:
        fa = f("r", 34); t = brl(it["a"])
        d.text((fim + 26, y), t, font=fa, fill=MU, anchor="ls")
        w = d.textlength(t, font=fa); d.line([(fim + 26, y - 12), (fim + 26 + w, y - 12)], fill=MU, width=3)
    meta = " · ".join(p for p in [f"nota {str(it.get('n')).replace('.', ',')}" if it.get("n") else "", vendas_txt(it.get("v")), it.get("l", "")] if p)
    d.text((x, y + 56), meta, font=f("r", 34), fill=MU, anchor="ls")


# ---------- feed (1080x1350) ----------
def capa(post, caminho):
    im = fundo(); d = ImageDraw.Draw(im); topo(im, 1, len(post["itens"]) + 2)
    pilula(im, (X, 250), post["rotulo"])
    y = bloco(d, post["titulo"], (X, 360), f("x", 92), TX, W - 2 * X, 1.08, 4)
    im.paste(_grad(140, 8), (X, y + 40))
    linha(d, (X, y + 130), f"Preços de hoje ({post['data']}) · arraste →", "r", 38, MU)
    # miniaturas dos 3 primeiros
    lado, gap = 250, 30; x0 = X; y0 = H - 140 - lado - 30
    for it in post["itens"][:3]:
        painel_foto(im, it, (x0, y0, x0 + lado, y0 + lado), 28, selo=False); x0 += lado + gap
    if len(post["itens"]) > 3:
        d.text((x0 + 10, y0 + lado / 2), f"+{len(post['itens']) - 3}", font=f("x", 64), fill=MU, anchor="lm")
    pe(im); im.save(caminho, "JPEG", quality=90)


CTA_FEED = "Salva o post · Comenta LINK e eu mando no direct"


def produto(it, i, n, caminho, selo=None, nota=None):
    """Slide de produto. selo: pílula sobre a foto (ex.: "SHOPEE", "MENOR PREÇO EM 21 DIAS");
    nota: linha curta abaixo do preço (ex.: "Maior preço no período: R$ 39,90")."""
    im = fundo(); d = ImageDraw.Draw(im); topo(im, i, n)
    painel_foto(im, it, (X, 170, W - X, 790))
    if selo:
        fm = f("m", 28); w = d.textlength(selo, font=fm) + 48
        d.rounded_rectangle([X + 24, 712, X + 24 + w, 712 + 58], 29, fill=BG)  # embaixo da foto: não cobre o selo de % da loja
        pilula(im, (X + 24, 712), selo, C2)
    y = bloco(d, it["t"], (X, 830), f("b", 46), TX, W - 2 * X, 1.18, 2)
    yp = max(y + 110, 1060)
    preco_bloco(im, it, X, yp)
    if nota:
        d.text((X, yp + 102), nota, font=f("b", 32), fill=C2, anchor="ls")
    pe(im, None if nota else CTA_FEED)
    im.save(caminho, "JPEG", quality=90)


def capa_comparacao(post, caminho):
    """Capa do formato Comparação: a mesma busca em cada loja, com o preço real de hoje."""
    n = len(post["itens"]) + 2
    im = fundo(); d = ImageDraw.Draw(im); topo(im, 1, n)
    lojas = post.get("modo") != "escolhas"
    pilula(im, (X, 220), "COMPAREI AS LOJAS" if lojas else "MESMA BUSCA, 3 ESCOLHAS")
    y = bloco(d, post["titulo"], (X, 330), f("x", 84 if lojas else 76), TX, W - 2 * X, 1.08, 3)
    im.paste(_grad(140, 8), (X, y + 30))
    sub = "O mais barato bem avaliado de cada uma" if lojas else "Todos com nota 4,6+. Qual vale mais?"
    linha(d, (X, y + 100), f"{sub} · {post['data']}", "r", 34, MU)
    yy = y + 150; alt = 150
    barato = min(it["p"] for it in post["itens"])
    for it in post["itens"]:
        if yy + alt > H - 170:
            break
        d.rounded_rectangle([X, yy, W - X, yy + alt - 20], 26, fill=S1, outline=C2 if it["p"] == barato else BD2, width=3)
        painel_foto(im, it, (X + 18, yy + 16, X + 18 + alt - 52, yy + alt - 36), 18, selo=False)
        tx = X + alt + 4
        d.text((tx, yy + 52), it.get("_rot", it["l"]), font=f("x", 40), fill=TX, anchor="ls")
        meta = " · ".join(p for p in [f"nota {str(it.get('n')).replace('.', ',')}" if it.get("n") else "", vendas_txt(it.get("v")),
                                        "" if lojas else it["l"]] if p)
        d.text((tx, yy + 96), meta, font=f("r", 28), fill=MU, anchor="ls")
        texto_grad(im, (W - X - 30 - d.textlength(brl(it["p"]), font=f("x", 52)), yy + 80), brl(it["p"]), f("x", 52), anchor="ls")
        yy += alt
    pe(im, "Arraste para ver cada um →")
    im.save(caminho, "JPEG", quality=90)


def tela_busca(im, caixa, consulta, itens, achados=None):
    """Desenho da tela do buscador (vydescontos.com.br/busca) com resultados reais do catálogo."""
    x0, y0, x1, y1 = caixa; d = ImageDraw.Draw(im)
    d.rounded_rectangle(caixa, 40, fill=S1, outline=BD2, width=3)
    d.text((x0 + 40, y0 + 52), "vydescontos.com.br/busca", font=f("m", 26), fill=MU, anchor="ls")
    # caixa de busca
    by = y0 + 80
    d.rounded_rectangle([x0 + 30, by, x1 - 30, by + 88], 24, fill=BG, outline=C1, width=3)
    d.text((x0 + 62, by + 44), consulta, font=f("b", 38), fill=TX, anchor="lm")
    bw = 170; im.paste(_grad(bw, 64), (x1 - 43 - bw, by + 12))
    d.rounded_rectangle([x1 - 43 - bw, by + 12, x1 - 43, by + 76], 18, outline=S1, width=4)
    d.text((x1 - 43 - bw / 2, by + 44), "Buscar", font=f("x", 32), fill=(6, 18, 26), anchor="mm")
    y = by + 128
    if achados:
        d.text((x0 + 40, y), f"{achados} resultados · {LOJAS4}", font=f("r", 26), fill=MU, anchor="ls")
    y += 24
    # selos verdadeiros: "mais barato"/"mais vendido" só no item que é mesmo o mais barato/vendido da lista mostrada
    caber = itens[:max(0, int((y1 - 24 - y) // 146))]
    barato = min(caber, key=lambda it: it["p"])["i"] if caber else None
    vendido = max(caber, key=lambda it: it.get("v") or 0) if caber else None
    vendido = vendido["i"] if vendido and vendido.get("v") else None
    def rotulo(k, it):
        if k == 0:
            return "MELHOR ESCOLHA"
        if it["i"] == barato:
            return "MAIS BARATO"
        if it["i"] == vendido:
            return "MAIS VENDIDO"
        return "OUTRA OPÇÃO"
    alt = 146
    for k, it in enumerate(itens):
        if y + alt > y1 - 24:
            break
        d.rounded_rectangle([x0 + 30, y, x1 - 30, y + alt - 18], 22, fill=S2, outline=BD, width=2)
        painel_foto(im, it, (x0 + 50, y + 16, x0 + 50 + alt - 50, y + alt - 34), 16, selo=False)
        tx = x0 + 50 + alt - 30
        d.text((tx, y + 40), rotulo(k, it), font=f("b", 22), fill=C1, anchor="ls")
        t = it["t"]; ft = f("r", 26)
        while d.textlength(t, font=ft) > x1 - 60 - tx and len(t) > 10:
            t = t[:-2]
        d.text((tx, y + 76), t.rstrip() + ("…" if t != it["t"] else ""), font=ft, fill=(207, 216, 226), anchor="ls")
        d.text((tx, y + 116), brl(it["p"]), font=f("x", 34), fill=TX, anchor="ls")
        d.text((tx + d.textlength(brl(it["p"]) + "  ", font=f("x", 34)), y + 116), it["l"], font=f("r", 24), fill=MU, anchor="ls")
        y += alt


def chamada_buscador(caminho, exemplo, itens, achados=None, vertical=False, i=None, n=None, seta="Toque no link ↓"):
    """Arte fixa de chamada para o buscador: último slide do carrossel e story."""
    h = HS if vertical else H
    im = fundo(h); d = ImageDraw.Draw(im); topo(im, i, n)
    y0 = 300 if vertical else 230
    pilula(im, (X, y0 - 60), "BUSCADOR VYDESCONTOS")
    y = bloco(d, "Quer outra coisa?", (X, y0 + 90), f("x", 96 if vertical else 88), TX, W - 2 * X, 1.05, 2)
    fb = f("x", 60 if vertical else 54)
    texto_grad(im, (X, y + fb.size + 10), "Busque no link da bio", fb, anchor="ls")
    y += fb.size + 10
    y = bloco(d, "Diga o que procura e o valor: eu comparo Shopee, Mercado Livre, Magalu e Amazon.", (X, y + 40),
              f("r", 36), MU, W - 2 * X, 1.35, 3)
    fim = h - (520 if vertical else 140)
    tela_busca(im, (X - 20, y + 20, W - X + 20, fim), exemplo, itens, achados)
    if vertical:
        d.text((W / 2, h - 330), seta, font=f("x", 48), fill=TX, anchor="mm")
    pe(im); im.save(caminho, "JPEG", quality=90)


def visto(im, x, y, lado):
    """Sinal de "certo" desenhado (não depende da fonte ter o símbolo)."""
    m = Image.new("L", im.size, 0); dm = ImageDraw.Draw(m)
    dm.line([(x, y + lado * .55), (x + lado * .38, y + lado * .9), (x + lado, y + lado * .1)], fill=255, width=int(lado * .16), joint="curve")
    camada = Image.new("RGB", im.size, BG); camada.paste(_grad(lado, lado), (x, y))
    im.paste(camada, (0, 0), m)


# ---------- educativo (porta do docs/posts.html) ----------
def educativo(slide, i, n, caminho):
    im = fundo(); d = ImageDraw.Draw(im); topo(im, i, n); M = W - 2 * X
    t = slide["tipo"]
    if t == "capa":
        pilula(im, (X, 330), slide["kicker"])
        y = bloco(d, slide["titulo"], (X, 450), f("x", 96), TX, M, 1.08, 5)
        im.paste(_grad(140, 8), (X, y + 40))
        bloco(d, slide["sub"], (X, y + 90), f("r", 38), MU, M, 1.35)
    elif t == "item":
        texto_grad(im, (X - 8, 470), slide["n"], f("m", 210), anchor="ls")
        y = bloco(d, slide["titulo"], (X, 540), f("x", 70), TX, M, 1.12, 4)
        bloco(d, slide["texto"], (X, y + 40), f("r", 40), (184, 196, 208), M, 1.45, 8)
    elif t == "lista":
        y = bloco(d, slide["titulo"], (X, 300), f("x", 68), TX, M, 1.12, 3) + 50
        for item in slide["itens"]:
            d.rounded_rectangle([X, y, X + M, y + 104], 22, fill=BD)
            im.paste(_grad(24, 24), (X + 32, y + 40))
            d.text((X + 84, y + 52), item, font=f("b", 42), fill=TX, anchor="lm"); y += 128
    else:  # fim
        visto(im, X, 330, 140)
        y = bloco(d, slide["titulo"], (X, 560), f("x", 80), TX, M, 1.1, 5)
        bloco(d, slide["sub"], (X, y + 40), f("r", 40), MU, M, 1.4)
    pe(im); im.save(caminho, "JPEG", quality=90)


# ---------- stories (1080x1920) ----------
def _seta(im, txt="Toque no link ↓"):
    d = ImageDraw.Draw(im)
    d.text((W / 2, HS - 420), txt, font=f("x", 50), fill=TX, anchor="mm")
    # espaço livre (HS-370 .. HS-170) para a figurinha de link


SETA_BIO = "Compare no link da bio"


def story_oferta(s, tema, caminho, auto=False):
    it = s["item"]; im = fundo(HS); d = ImageDraw.Draw(im); topo(im)
    pilula(im, (X, 190), f"ACHADO DE HOJE · {tema.upper()}")
    painel_foto(im, it, (X, 320, W - X, 1080))
    y = bloco(d, it["t"], (X, 1130), f("b", 46), TX, W - 2 * X, 1.18, 2)
    preco_bloco(im, it, X, y + 100)
    _seta(im, SETA_BIO if auto else "Toque no link e compare ↓")
    pe(im); im.save(caminho, "JPEG", quality=90)


def story_pedido(caminho):
    """Story automático (sem figurinha): convida a mandar "COMPARA + produto" no direct."""
    im = fundo(HS); d = ImageDraw.Draw(im); topo(im)
    pilula(im, (X, 260), "VOCÊ PEDE, EU COMPARO")
    y = bloco(d, "Vai comprar alguma coisa?", (X, 400), f("x", 104), TX, W - 2 * X, 1.06, 3)
    y = bloco(d, "Me manda no direct:", (X, y + 60), f("r", 48), MU, W - 2 * X)
    d.rounded_rectangle([X, y + 50, W - X, y + 250], 40, fill=S1, outline=C1, width=4)
    texto_grad(im, (X + 60, y + 182), "COMPARA air fryer", f("x", 76), anchor="ls")
    y = bloco(d, "Eu te respondo com o mais barato bem avaliado de cada loja e o link para ver tudo.",
              (X, y + 330), f("r", 42), (184, 196, 208), W - 2 * X, 1.4, 4)
    x = X; yy = HS - 380
    for ex in ["COMPARA tênis", "COMPARA perfume", "COMPARA fone"]:
        fm = f("m", 28); w = d.textlength(ex, font=fm) + 44
        if x + w > W - X:
            break
        d.rounded_rectangle([x, yy, x + w, yy + 62], 31, fill=S1, outline=BD2, width=2)
        d.text((x + w / 2, yy + 31), ex, font=fm, fill=MU, anchor="mm"); x += w + 14
    pe(im); im.save(caminho, "JPEG", quality=90)


def story_enquete(caminho):
    im = fundo(HS); d = ImageDraw.Draw(im); topo(im)
    pilula(im, (X, 260), "VOCÊ PEDE, EU PROCURO")
    y = bloco(d, "O que você quer que eu procure?", (X, 400), f("x", 100), TX, W - 2 * X, 1.06, 4)
    im.paste(_grad(140, 8), (X, y + 40))
    y = bloco(d, "Escreva o produto e o valor. Eu comparo Shopee, Mercado Livre, Magalu e Amazon e mostro aqui.",
              (X, y + 100), f("r", 40), MU, W - 2 * X, 1.4, 4)
    # espaço para a caixinha de perguntas (y ~ 1150-1500) e exemplos embaixo
    x = X; yy = HS - 360
    for ex in ["air fryer até 300", "tênis até 150", "presente até 100"]:
        fm = f("m", 26); w = d.textlength(ex, font=fm) + 44
        if x + w > W - X:
            break
        d.rounded_rectangle([x, yy, x + w, yy + 60], 30, fill=S1, outline=BD2, width=2)
        d.text((x + w / 2, yy + 30), ex, font=fm, fill=MU, anchor="mm"); x += w + 14
    pe(im); im.save(caminho, "JPEG", quality=90)


def story_resposta(pedido, itens, achados, caminho):
    """A resposta da enquete vira story com o link da busca."""
    im = fundo(HS); d = ImageDraw.Draw(im); topo(im)
    pilula(im, (X, 200), "VOCÊS PEDIRAM")
    y = bloco(d, pedido, (X, 330), f("x", 88), TX, W - 2 * X, 1.06, 3)
    tela_busca(im, (X - 20, y + 30, W - X + 20, HS - 480), pedido, itens, achados)
    _seta(im, "Toque no link e veja tudo ↓")
    pe(im); im.save(caminho, "JPEG", quality=90)


# ---------- Reels (quadros 1080x1920) ----------
def reels_gancho(post, caminho):
    im = fundo(HS); d = ImageDraw.Draw(im); topo(im)
    d.text((X, 620), "PROCUREI", font=f("m", 44), fill=C1, anchor="ls")
    y = bloco(d, f"{post['termo']} até R$ {post['teto']}", (X, 700), f("x", 118), TX, W - 2 * X, 1.04, 4)
    y = bloco(d, "nas 4 lojas", (X, y + 10), f("x", 80), MU, W - 2 * X)
    texto_grad(im, (X, y + 90), "e achei isso ↓", caber("e achei isso ↓", "x", 96), anchor="ls")
    # o preço aparece já no 1º segundo (quem vê o preço fica para ver o resto)
    menor = min(it["p"] for it in post["itens"])
    d.rounded_rectangle([X, y + 170, W - X, y + 330], 36, fill=S1, outline=C2, width=4)
    d.text((X + 50, y + 266), "a partir de", font=f("r", 44), fill=MU, anchor="ls")
    texto_grad(im, (X + 50 + d.textlength("a partir de  ", font=f("r", 44)), y + 274), brl(menor), f("x", 86), anchor="ls")
    pe(im); im.save(caminho, "JPEG", quality=90)


def reels_busca(post, digitado, caminho, mostrar_resultados=False):
    im = fundo(HS); d = ImageDraw.Draw(im); topo(im)
    d.text((X, 300), "Buscando em", font=f("r", 40), fill=MU, anchor="ls")
    linha(d, (X, 360), LOJAS4, "b", 40, TX)
    tela_busca(im, (X - 20, 420, W - X + 20, 1500 if mostrar_resultados else 700), digitado + ("" if mostrar_resultados else "|"),
               post["itens"] if mostrar_resultados else [], post.get("achados") if mostrar_resultados else None)
    pe(im); im.save(caminho, "JPEG", quality=90)


def reels_item(post, it, k, caminho):
    im = fundo(HS); d = ImageDraw.Draw(im); topo(im)
    d.text((X, 240), f"ACHADO {k} DE {len(post['itens'])}", font=f("m", 40), fill=C1, anchor="ls")
    painel_foto(im, it, (X, 300, W - X, 1100))
    y = bloco(d, it["t"], (X, 1160), f("b", 48), TX, W - 2 * X, 1.18, 2)
    preco_bloco(im, it, X, y + 110, 112)
    linha(d, (X, HS - 330), "Salva o vídeo · Comenta LINK", "b", 40, TX)
    pe(im); im.save(caminho, "JPEG", quality=90)


def reels_fim(caminho):
    im = fundo(HS); d = ImageDraw.Draw(im); topo(im)
    y = bloco(d, "Busca o seu", (X, 700), f("x", 130), TX, W - 2 * X, 1.04)
    texto_grad(im, (X, y + 100), "no link da bio", caber("no link da bio", "x", 120), anchor="ls")
    bloco(d, "Diga o que procura e o valor: eu comparo Shopee, Mercado Livre, Magalu e Amazon.", (X, y + 220),
          f("r", 44), MU, W - 2 * X, 1.4)
    linha(d, (X, HS - 330), "Manda pra quem vive comprando online", "b", 44, TX)
    pe(im); im.save(caminho, "JPEG", quality=90)
