"""Páginas por categoria para o Google (SEO): docs/c/<slug>.html + docs/c/index.html + docs/sitemap.xml.

Cada página responde a uma busca comum ("air fryer barata", "fone bluetooth barato", "presente até 50 reais")
com produtos reais do catálogo do dia (docs/catalogo.json), preço atual, nota, vendas e o link de afiliada.
É refeita junto com o catálogo (1x por dia). Página com poucos produtos (< MIN_ITENS) não é gerada,
para o Google não ver página fraca.

Regras do projeto: preço e desconto só como as lojas informam (nada inventado); Amazon sem preço
("Ver preço na loja"); Vyra Semijoias com link direto (já vem assim no catálogo).

Rodar sozinho: python motor/paginas.py
"""
import html, json, os, re, unicodedata
from datetime import datetime, timedelta, timezone

BRT = timezone(timedelta(hours=-3))
SITE = "https://vydescontos.com.br"
PASTA = "docs/c"
MIN_ITENS = 6
POR_PAGINA = 24

# slug, título (H1), termo de busca (todas as palavras precisam estar no título do produto), preço máx., grupo
PAGINAS = [
    ("mais-vendidos-da-semana", "Mais vendidos da semana", "__alta__", None, "Em alta"),
    ("air-fryer-barata", "Air fryer barata", "air fryer", None, "Casa e cozinha"),
    ("fritadeira-eletrica", "Fritadeira elétrica", "fritadeira|air fryer", None, "Casa e cozinha"),
    ("panela-de-pressao", "Panela de pressão", "panela pressao", None, "Casa e cozinha"),
    ("jogo-de-panelas", "Jogo de panelas", "jogo panelas", None, "Casa e cozinha"),
    ("frigideira-antiaderente", "Frigideira antiaderente", "frigideira", None, "Casa e cozinha"),
    ("liquidificador", "Liquidificador", "liquidificador", None, "Casa e cozinha"),
    ("cafeteira", "Cafeteira", "cafeteira", None, "Casa e cozinha"),
    ("garrafa-termica", "Garrafa térmica", "garrafa termica", None, "Casa e cozinha"),
    ("pote-hermetico", "Pote hermético", "pote", None, "Casa e cozinha"),
    ("organizador", "Organizadores para casa", "organizador", None, "Casa e cozinha"),
    ("aspirador-de-po", "Aspirador de pó", "aspirador", None, "Casa e cozinha"),
    ("jogo-de-cama", "Jogo de cama", "jogo cama", None, "Casa e cozinha"),
    ("toalha-de-banho", "Toalha de banho", "toalha", None, "Casa e cozinha"),
    ("fone-bluetooth-barato", "Fone bluetooth barato", "fone bluetooth", None, "Tecnologia"),
    ("smartwatch-barato", "Smartwatch barato", "smartwatch", None, "Tecnologia"),
    ("caixa-de-som-bluetooth", "Caixa de som bluetooth", "caixa som", None, "Tecnologia"),
    ("carregador-portatil", "Carregador portátil", "carregador portatil", None, "Tecnologia"),
    ("carregador-turbo", "Carregador turbo", "carregador turbo", None, "Tecnologia"),
    ("power-bank", "Power bank (carregador portátil)", "power bank", None, "Tecnologia"),
    ("mouse-sem-fio", "Mouse sem fio", "mouse", None, "Tecnologia"),
    ("teclado", "Teclado", "teclado", None, "Tecnologia"),
    ("camera-de-seguranca", "Câmera de segurança", "camera", None, "Tecnologia"),
    ("ring-light", "Ring light", "ring light", None, "Tecnologia"),
    ("perfume-feminino", "Perfume feminino", "perfume feminino", None, "Beleza"),
    ("perfume-masculino", "Perfume masculino", "perfume masculino", None, "Beleza"),
    ("kit-maquiagem", "Kit de maquiagem", "maquiagem", None, "Beleza"),
    ("protetor-solar", "Protetor solar", "protetor solar", None, "Beleza"),
    ("chapinha", "Chapinha (prancha de cabelo)", "chapinha", None, "Beleza"),
    ("secador-de-cabelo", "Secador de cabelo", "secador", None, "Beleza"),
    ("escova-secadora", "Escova secadora", "escova secadora", None, "Beleza"),
    ("tenis-feminino", "Tênis feminino", "tenis feminino", None, "Moda"),
    ("tenis-masculino", "Tênis masculino", "tenis masculino", None, "Moda"),
    ("bolsa-feminina", "Bolsa feminina", "bolsa", None, "Moda"),
    ("mochila", "Mochila", "mochila", None, "Moda"),
    ("relogio", "Relógio", "relogio", None, "Moda"),
    ("oculos-de-sol", "Óculos de sol", "oculos", None, "Moda"),
    ("semijoias", "Semijoias", "semijoia", None, "Moda"),
    ("brinquedos", "Brinquedos", "brinquedo", None, "Infantil"),
    ("creatina", "Creatina", "creatina", None, "Saúde e academia"),
    ("whey-protein", "Whey protein", "whey", None, "Saúde e academia"),
    ("racao", "Ração para cachorro e gato", "racao", None, "Pet"),
    ("presente-ate-50-reais", "Presente até 50 reais", "", 50, "Presentes"),
    ("presente-ate-100-reais", "Presente até 100 reais", "", 100, "Presentes"),
    ("decoracao-de-natal", "Decoração de Natal", "natal", None, "Presentes"),
    ("presente-para-mae", "Presente para mãe", "perfume feminino|escova secadora|body splash|kit skincare|chapinha|bolsa|relogio feminino|modelador", 250, "Presentes"),
    ("presente-para-pai", "Presente para pai", "perfume masculino|aparador|fone bluetooth|relogio masculino|carteira|kit barba|smartwatch|camisa polo", 250, "Presentes"),
    ("presente-para-namorada", "Presente para namorada", "perfume feminino|body splash|kit skincare|bolsa|relogio feminino|semijoia|colar|brinco|maquiagem", 250, "Presentes"),
    ("presente-para-namorado", "Presente para namorado", "perfume masculino|fone bluetooth|smartwatch|relogio masculino|carteira|caixa som|kit barba|tenis masculino", 250, "Presentes"),
    ("presente-para-crianca", "Presente para criança", "brinquedo|lego|boneca|carrinho|quebra cabeca|patinete|pelucia|blocos montar", 300, "Presentes"),
    ("amigo-secreto-ate-50-reais", "Amigo secreto até 50 reais", "fone bluetooth|caneca|garrafa termica|body splash|kit skincare|luminaria|caixa som|organizador|carregador", 50, "Presentes"),
]

# páginas feitas para uma busca exata do Google (ex.: "fritadeira eletrica menor preço", vista no Search Console):
# título e H1 com as palavras da busca, e quadro "menor preço por loja" em destaque
FOCO = {
    "fritadeira-eletrica": {"title": "Fritadeira elétrica: menor preço hoje ({dia}) em {n} lojas | Vydescontos",
                            "sub": "menor preço hoje", "nome": "fritadeira elétrica (air fryer)"},
    # buscas vistas no Search Console: "camera de segurança preço", "quanto custa uma câmera de segurança?"...
    "camera-de-seguranca": {"title": "Câmera de segurança: preço hoje ({dia}) em {n} lojas | Vydescontos",
                            "sub": "preço hoje e onde comprar mais barato", "nome": "câmera de segurança",
                            "faixa": True,
                            "guia": [
                                ("Wi-Fi e aplicativo", "As câmeras Wi-Fi mandam a imagem para o celular por um aplicativo (Yoosee, iCSee, Mibo, Tapo...). "
                                 "Antes de comprar, veja qual aplicativo a câmera usa e se ela funciona na rede de 2,4 GHz da sua casa."),
                                ("Interna, externa ou lâmpada", "Para área externa, procure proteção contra água (IP65 ou IP66). "
                                 "As de lâmpada encaixam no bocal E27 e são as mais fáceis de instalar."),
                                ("Visão noturna e 360°", "Infravermelho mostra a imagem no escuro em preto e branco; algumas têm visão noturna colorida. "
                                 "Modelos com giro de 360° (PTZ) cobrem o cômodo todo com uma câmera só."),
                                ("Onde fica a gravação", "Muitas gravam em cartão de memória (vendido à parte) ou em nuvem, que pode ser paga. "
                                 "Confira isso na página do produto antes de comparar só o preço."),
                            ]},
}
# preço mínimo para não entrar acessório (forma de papel, cesto...) na página do aparelho
PRECO_MIN = {"fritadeira-eletrica": 100, "air-fryer-barata": 100, "camera-de-seguranca": 30}
_FORMAS = {"papel", "forma", "formas", "tapete", "cesto", "descartavel", "descartaveis", "silicone", "grelha", "capa", "refil", "assadeira"}

# palavras que tiram o produto de uma página específica (achados errados vistos no catálogo)
EXCLUIR = {
    "protetor-solar": {"carro", "parabrisa", "brisa", "veicular"}, "bolsa-feminina": {"necessaire", "elastico", "elasticos"},
    "toalha-de-banho": {"nicho", "tempero", "temperos"}, "racao": {"pote", "comedouro", "bebedouro"},
    "pote-hermetico": {"cachorro", "racao", "pet"}, "tenis-masculino": {"infantil", "menino"},
    "tenis-feminino": {"infantil", "menina"}, "semijoias": {"tag", "saquinho", "saquinhos", "embalagem"},
    "oculos-de-sol": {"guarda", "chuva"}, "chapinha": {"barba"},
    "fritadeira-eletrica": _FORMAS, "air-fryer-barata": _FORMAS,
    "camera-de-seguranca": {"fotografica", "instantanea", "instax", "filmadora", "esportiva", "acao", "veicular", "automotiva",
                            "re", "falsa", "fake", "cartao", "webcam", "infantil", "brinquedo", "selfie", "lomografica"},
}
_ELA = {"masculino", "masculina", "infantil", "crianca", "menino", "menina", "necessaire", "termica", "termicas", "lancheira",
        "lancheiras", "limpa", "limpador", "gato", "gatos", "cachorro", "pet", "bebe", "auxiliar", "guarda", "tarraxa",
        "tarraxas", "ring", "brand", "feromonio", "feromonios"}
_ELE = {"feminino", "feminina", "infantil", "crianca", "menino", "menina", "gatinho", "dormir", "karaoke", "brincadeira", "bebe", "brand",
        "feromonio", "feromonios"}
EXCLUIR.update({
    "presente-para-mae": _ELA, "presente-para-namorada": _ELA, "presente-para-pai": _ELE, "presente-para-namorado": _ELE,
    "presente-para-crianca": {"gato", "gatos", "cachorro", "cachorros", "pet", "caes", "estante", "prateleira", "organizadora",
                              "luz", "rua", "vila", "natal", "colchao", "colchonete", "moises"},
    "amigo-secreto-ate-50-reais": {"infantil", "crianca", "saco", "cobertor", "guarda", "karaoke", "bebe"},
})

# palavras que indicam acessório (capa, película...) quando a pessoa procurou o produto principal
ACESSORIO = {"capa", "capinha", "pelicula", "suporte", "cabo", "pulseira", "case", "refil", "adesivo", "protetor",
             "forma", "formas", "tapete", "saquinho", "saquinhos", "bateria", "kit"}


def _norm(t):
    return unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()


def _palavras(t):
    return re.findall(r"[a-z0-9]+", _norm(t))


LIGA = {"de", "da", "do", "das", "dos", "para", "com", "sem", "e", "em", "a", "o"}


def _igual(w, a):
    return w == a or w == a + "s" or w == a + "es" or (len(a) >= 5 and w.startswith(a))


def _casa(item, termo):
    if "|" in termo:  # páginas de presente: qualquer um dos produtos da lista
        return any(_casa(item, t) for t in termo.split("|"))
    """O produto precisa SER o que a pessoa procurou: as palavras do termo logo no começo do título,
    em sequência (aceita "de", "com"... no meio), e sem acessório antes delas."""
    tit = [w for w in _palavras(item["t"]) if w not in LIGA]
    alvo = [a for a in _palavras(termo) if a not in LIGA]
    if not alvo:
        return True
    for ini in range(min(5, len(tit))):
        if not _igual(tit[ini], alvo[0]):
            continue
        pos, ok = ini, True
        for a in alvo[1:]:
            prox = [k for k in range(pos + 1, min(pos + 4, len(tit))) if _igual(tit[k], a)]
            if not prox:
                ok = False; break
            pos = prox[0]
        if ok and not any(w in ACESSORIO - set(alvo) for w in tit[:ini]):
            return True
    return False


def _pontos(it):
    """Mais confiável primeiro: nota, vendas e desconto informado pela loja."""
    return ((it.get("n") or 0) * 2 + min(it.get("v") or 0, 20000) / 4000 + min(it.get("d") or 0, 60) / 20
            + (1.5 if it.get("q") else 0))  # em alta sobe


def menor_por_loja(itens, termo, slug=""):
    """O mais barato de cada loja entre os confiáveis (nota ≥ 4,5 e vendas, quando a loja informa): responde "menor preço"."""
    fora, piso = EXCLUIR.get(slug, set()), PRECO_MIN.get(slug, 0)
    ok = [x for x in itens if (x.get("p") or 0) >= max(piso, 0.01) and x.get("u") and x.get("l") != "Amazon"
          and not fora & set(_palavras(x["t"])) and (x.get("n") or 0) >= 4.5
          and ((x.get("v") or 0) >= 50 or x.get("l") == "Magalu") and _casa(x, termo)]
    por = {}
    for x in sorted(ok, key=lambda x: x["p"]):
        por.setdefault(x["l"], x)
    return sorted(por.values(), key=lambda x: x["p"])


def selecionar(itens, termo, maximo=None, slug=""):
    fora, piso = EXCLUIR.get(slug, set()), PRECO_MIN.get(slug, 0)
    com_preco = [x for x in itens if (x.get("p") or 0) > max(piso, 0) and x.get("u") and not fora & set(_palavras(x["t"]))]
    if termo == "__alta__":  # radar em alta (motor/alta.py): o que mais acelerou nas vendas
        com_preco = [x for x in com_preco if x.get("q") and (x.get("n") or 0) >= 4.5]
        termo = ""
    elif termo:
        com_preco = [x for x in com_preco if _casa(x, termo)]
    if maximo:  # páginas de presente: só categorias que costumam virar presente
        cats = {"presentes", "beleza", "tech", "moda", "infantil"} | ({"casa", "saude"} if termo else set())
        com_preco = [x for x in com_preco if (x.get("c") in cats or termo) and x["p"] <= maximo and (x.get("n") or 0) >= 4.5 and (x.get("v") or 0) >= 100]
    # tira repetidos de título (a mesma oferta em vários anúncios)
    vistos, unicos = set(), []
    for x in sorted(com_preco, key=_pontos, reverse=True):
        k = " ".join(_palavras(x["t"])[:6])
        if k in vistos:
            continue
        vistos.add(k); unicos.append(x)
    # sem preço no site: Amazon (regra dela) e lotes de ML/Magalu que venceram ("Ver preço na loja")
    sem = [x for x in itens if not x.get("p") and x.get("u") and termo and _casa(x, termo) and not fora & set(_palavras(x["t"]))]
    sem.sort(key=_pontos, reverse=True)
    amazon = [x for x in sem if x["l"] == "Amazon"][:4] + [x for x in sem if x["l"] != "Amazon"][:8]
    if termo and "|" in termo:
        grupos = [[x for x in unicos if _casa(x, t)] for t in termo.split("|")]
        mistura, ja = [], set()
        for k in range(POR_PAGINA):
            for g in grupos:
                if k < len(g) and g[k]["i"] not in ja:
                    ja.add(g[k]["i"]); mistura.append(g[k])
        unicos = mistura
    return unicos[:POR_PAGINA], amazon


def _brl(v):
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _e(t):
    return html.escape(str(t or ""), quote=True)


def _card(it):
    selo = ""
    if it.get("h", 0) >= 7 and it.get("m") and it["p"] <= it["m"]:
        selo = '<span class="selo">menor preço em 30 dias</span>'
    de = f'<s>{_brl(it["a"])}</s> ' if it.get("a") and it["a"] > it["p"] else ""
    desc = f'<span class="off">-{it["d"]}%</span>' if it.get("d") else ""
    nota = f'★ {it["n"]:.1f}'.replace(".", ",") if it.get("n") else ""
    vend = f' · {it["v"]:,} vendidos'.replace(",", ".") if it.get("v") else ""
    alta = '<span class="selo quente">🔥 Em alta</span>' if it.get("q") else ""
    return (f'<article class="card"><img src="{_e(it["img"])}" alt="{_e(it["t"])}" loading="lazy" width="200" height="200">'
            f'<div class="info"><div class="loja">{_e(it["l"])}</div>{alta}<h3>{_e(it["t"])}</h3>'
            f'<div class="nota">{nota}{vend}</div>{selo}'
            f'<div class="preco">{de}<b>{_brl(it["p"])}</b> {desc}</div>'
            f'<a class="btn" href="{_e(it["u"])}" target="_blank" rel="sponsored nofollow noopener">Ver na loja</a></div></article>')


def _card_amazon(it):
    return (f'<article class="card"><img src="{_e(it["img"])}" alt="{_e(it["t"])}" loading="lazy" width="200" height="200">'
            f'<div class="info"><div class="loja">{_e(it["l"])}</div><h3>{_e(it["t"])}</h3>'
            f'<a class="btn" href="{_e(it["u"])}" target="_blank" rel="sponsored nofollow noopener">Ver preço na loja</a></div></article>')


CSS = """<style>
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:14px;margin:18px 0}
.card{background:var(--s1);border:1px solid var(--bd);border-radius:16px;overflow:hidden;display:flex;flex-direction:column}
.card img{width:100%;aspect-ratio:1;object-fit:cover;background:#fff}
.card .info{padding:12px 14px 14px;display:flex;flex-direction:column;gap:6px;flex:1}
.card h3{font-size:13.5px;line-height:1.35;margin:0;font-weight:600;color:var(--tx);display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.loja{font-size:11px;text-transform:uppercase;letter-spacing:.6px;color:var(--c1);font-weight:700}
.nota{font-size:12px;color:var(--mu)}
.preco{margin-top:auto;font-size:13px;color:var(--mu)}.preco b{font-size:19px;color:var(--tx)}
.off{color:var(--c2);font-weight:700}
.selo{font-size:11px;color:#0b1a07;background:var(--c2);border-radius:6px;padding:2px 7px;align-self:flex-start;font-weight:700}
.selo.quente{background:#ff6b2c;color:#fff}
.btn{display:block;text-align:center;background:linear-gradient(90deg,var(--c1),var(--c2));color:#05202a;font-weight:800;text-decoration:none;border-radius:10px;padding:10px;font-size:14px}
.resumo{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px;margin:18px 0}
.resumo div{background:var(--s1);border:1px solid var(--bd);border-radius:14px;padding:12px 14px;font-size:13px;color:var(--mu)}
.resumo b{display:block;color:var(--tx);font-size:17px}
.cta{display:inline-block;margin:6px 0 10px;padding:12px 18px;border-radius:12px;border:1px solid var(--bd2);color:var(--tx);text-decoration:none;font-weight:700}
.outras{display:flex;flex-wrap:wrap;gap:8px}.outras a{font-size:13px;padding:6px 11px;border:1px solid var(--bd);border-radius:999px;color:var(--mu);text-decoration:none}
.wrap.larga{max-width:1240px}
.menores{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px;margin:12px 0 18px}
.menores a{display:flex;flex-direction:column;gap:4px;background:var(--s1);border:1px solid var(--bd2);border-radius:14px;padding:12px 14px;text-decoration:none;color:var(--mu)}
.menores b{font-size:22px;color:var(--tx)}.menores small{font-size:12px;line-height:1.35}.menores .ir{color:var(--c2);font-weight:700;font-size:13px;margin-top:2px}
</style>"""

TOPO = """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<meta name="description" content="__DESC__">
<link rel="canonical" href="__URL__">
<meta property="og:type" content="website"><meta property="og:title" content="__TITLE__"><meta property="og:description" content="__DESC__">
<meta property="og:url" content="__URL__"><meta property="og:image" content="__OGIMG__"><meta property="og:locale" content="pt_BR">
<meta name="theme-color" content="#070b10"><link rel="icon" href="https://vydescontos.com.br/marca/logo-vy.jpg">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/pagina.css">__CSS__
__JSONLD__
</head><body>
<header class="top"><div class="wrap">
<a class="brand" href="/"><img src="https://vydescontos.com.br/marca/logo-vy.jpg" alt="">Vy<span>descontos</span></a>
<nav><a href="/">Ofertas do dia</a><a href="/busca.html">Buscador</a><a href="/c/">Categorias</a></nav>
</div></header>
<main class="wrap larga">
"""

RODAPE = """</main>
<footer><div class="wrap">
<nav><a href="/">Ofertas do dia</a><a href="/busca.html">Buscador</a><a href="/c/">Categorias</a><a href="/sobre.html">Como funciona</a><a href="/privacidade.html">Privacidade</a><a href="/termos.html">Termos de uso</a></nav>
<div>__AVISO__ Preços, cupons e estoque são definidos pelas lojas e podem mudar a qualquer momento. © __ANO__ Vydescontos.</div>
</div></footer>
<script src="/clique.js" defer></script>
</body></html>
"""


def _pagina(slug, titulo, termo, maximo, grupo, itens, amazon, todas, cfg, hoje, menores=()):
    url = f"{SITE}/c/{slug}.html"
    foco = FOCO.get(slug) or {}
    nome = foco.get("nome") or re.sub(r"\s+barat[oa]$", "", titulo.lower())  # "Air fryer barata" -> "air fryer"
    dia = hoje.strftime("%d/%m/%Y")
    # o grid mostra também o mais barato de cada loja (quem procura "menor preço" quer vê-lo)
    ja = {y["i"] for y in itens}
    novos = [x for x in menores if x["i"] not in ja]
    if novos:  # entram no lugar dos últimos da lista (nunca no lugar de outro "menor preço")
        fixos = {x["i"] for x in menores}
        sobra = POR_PAGINA - len(novos)
        manter, k = [], 0
        for y in itens:
            if y["i"] in fixos or k < sobra - sum(1 for z in itens if z["i"] in fixos):
                manter.append(y); k += y["i"] not in fixos
        itens = manter + novos
    melhor = itens[0]
    lojas = sorted({x["l"] for x in itens})  # só as que têm preço comparado hoje
    barato = min(itens, key=lambda x: x["p"])
    sub = foco.get("sub") or ("melhores preços hoje" if not maximo else "achados bem avaliados")
    h1 = f"{titulo}: {sub}"
    title = foco["title"].format(dia=dia, n=len(lojas)).replace(" em 1 lojas", "") if foco.get("title") else f"{h1} ({dia}) | Vydescontos"
    desc = (f"{len(itens)} opções de {nome} comparadas em {', '.join(lojas)}. "
            f"A partir de {_brl(barato['p'])}, com nota e vendas de cada loja. Atualizado em {dia}.")
    q = titulo.lower() if "|" in termo else (termo or titulo.lower())
    q = re.sub(r"\s+at[eé]\s+\d+\s+reais$", "", q)
    busca = f"/busca.html?q={html.escape(q.replace(' ', '+'))}" + (f"+at%C3%A9+{maximo}" if maximo else "")
    if termo == "__alta__":
        nome, busca = "produtos em alta", "/busca.html"
        h1 = "Mais vendidos da semana: o que está em alta"
        title = f"Mais vendidos da semana ({dia}): o que está em alta | Vydescontos"
        desc = (f"Os {len(itens)} produtos que mais aceleraram nas vendas esta semana em {', '.join(lojas)}, "
                f"bem avaliados, a partir de {_brl(barato['p'])}. Atualizado em {dia}.")

    perguntas = [
        (f"Qual {nome} mais barato hoje?" if not maximo else f"Qual o presente mais barato da lista hoje?",
         f"Hoje, {dia}, o menor preço que encontramos foi {_brl(barato['p'])}: {barato['t']} ({barato['l']})."),
        (f"Qual {nome} tem melhor avaliação?" if not maximo else "Qual presente tem melhor avaliação?",
         f"Entre os que comparamos, {melhor['t']} ({melhor['l']}) tem nota {melhor['n']:.1f}".replace(".", ",", 1)
         + (f" e {melhor['v']:,} vendas.".replace(",", ".") if melhor.get("v") else ".")),
    ] + ([(f"Onde comprar {nome} com menor preço?",
            "Hoje, o mais barato de cada loja (entre os bem avaliados): "
            + "; ".join(f"{x['l']} {_brl(x['p'])}" for x in menores) + ".")] if len(menores) >= 2 else []) + [
    ] + ([(f"Quanto custa uma {nome}?",
            f"Hoje, entre {len(itens)} opções bem avaliadas, os preços vão de {_brl(min(x['p'] for x in itens))} a {_brl(max(x['p'] for x in itens))}; "
            f"a metade custa até {_brl(sorted(x['p'] for x in itens)[len(itens) // 2])}. Modelos de marca, externos ou com duas lentes costumam ficar na parte de cima.")]
          if foco.get("faixa") else []) + [
        ("Os preços são confiáveis?",
         "Mostramos o preço que cada loja informa no dia da atualização. Preço, frete e cupom podem mudar: vale sempre o que aparecer na loja na hora da compra."),
    ]
    jsonld = [
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Vydescontos", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Categorias", "item": SITE + "/c/"},
            {"@type": "ListItem", "position": 3, "name": titulo, "item": url}]},
        {"@context": "https://schema.org", "@type": "ItemList", "name": h1, "numberOfItems": len(itens),
         "itemListElement": [{"@type": "ListItem", "position": k + 1, "name": x["t"]} for k, x in enumerate(itens[:10])]},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": p, "acceptedAnswer": {"@type": "Answer", "text": r}} for p, r in perguntas]},
    ]
    corpo = [
        f'<p class="atual"><a href="/c/">Categorias</a> › {_e(grupo)}</p>',
        f"<h1>{_e(titulo)}: <em>{'o que está em alta' if termo == '__alta__' else _e(sub)}</em></h1>",
        f'<p class="lead">Comparamos {len(itens)} opções de {_e(nome)} em {_e(", ".join(lojas))}, '
        f"só com produtos bem avaliados e com muitas vendas. Atualizado em {dia}.</p>",
        '<div class="resumo">'
        f'<div>Menor preço hoje<b>{_brl(barato["p"])}</b>{_e(barato["l"])}</div>'
        f'<div>Melhor avaliado<b>★ {melhor["n"]:.1f}</b>{_e(melhor["l"])}</div>'.replace(".", ",", 1)
        + f'<div>Lojas comparadas<b>{len(lojas)}</b>{_e(", ".join(lojas))}</div></div>',
        f'<a class="cta" href="{busca}">🔎 Ver todos os resultados no buscador (atualiza na hora)</a>',
    ]
    if len(menores) >= 2:
        corpo.append(f"<h2>Menor preço de {_e(nome)} em cada loja hoje</h2><div class=\"menores\">"
                     + "".join(f'<a href="{_e(x["u"])}" target="_blank" rel="sponsored nofollow noopener">'
                               f'<span class="loja">{_e(x["l"])}</span><b>{_brl(x["p"])}</b><small>{_e(x["t"][:70])}</small>'
                               f'<small>★ {x["n"]:.1f}'.replace(".", ",", 1) + (f' · {x["v"]:,} vendidos'.replace(",", ".") if x.get("v") else "")
                               + '</small><span class="ir">Ver na loja ›</span></a>' for x in menores) + "</div>")
        corpo.append(f"<h2>Todas as opções de {_e(nome)} comparadas</h2>")
    corpo.append('<div class="grid">' + "".join(_card(x) for x in itens) + "</div>")
    if amazon:
        corpo.append(f"<h2>Mais opções de {_e(nome)}: veja o preço na loja</h2><div class=\"grid\">" + "".join(_card_amazon(x) for x in amazon) + "</div>")
    corpo.append("<h2>Perguntas frequentes</h2>" + "".join(f"<h3 style=\"font-size:16px;margin:18px 0 4px\">{_e(p)}</h3><p>{_e(r)}</p>" for p, r in perguntas))
    if foco.get("guia"):
        corpo.append(f"<h2>Como escolher {_e(nome)}</h2>" + "".join(f"<h3 style=\"font-size:16px;margin:18px 0 4px\">{_e(a)}</h3><p>{_e(b)}</p>" for a, b in foco["guia"]))
    corpo.append('<div class="box"><p><b>Como escolhemos:</b> o Vydescontos consulta as lojas todo dia, tira produto com nota baixa, '
                 'poucas vendas, réplica ou marca falsificada, e ordena pelos mais confiáveis. Os links podem ser de afiliado: '
                 'se você comprar, a loja paga uma comissão sem custo a mais para você. <a href="/sobre.html">Saiba mais</a>.</p></div>')
    vizinhas = [p for p in todas if p[4] == grupo and p[0] != slug] + [p for p in todas if p[4] != grupo]
    corpo.append("<h2>Outras categorias</h2><div class=\"outras\">"
                 + "".join(f'<a href="/c/{p[0]}.html">{_e(p[1])}</a>' for p in vizinhas[:14]) + "</div>")
    topo = (TOPO.replace("__TITLE__", _e(title)).replace("__DESC__", _e(desc)).replace("__URL__", url)
            .replace("__OGIMG__", _e(barato["img"] or SITE + "/og.jpg")).replace("__CSS__", CSS)
            .replace("__JSONLD__", "\n".join(f'<script type="application/ld+json">{json.dumps(j, ensure_ascii=False)}</script>' for j in jsonld)))
    return topo + "\n".join(corpo) + RODAPE.replace("__AVISO__", _e(cfg.get("aviso_afiliado", ""))).replace("__ANO__", str(hoje.year))


def gerar(cfg=None, catalogo="docs/catalogo.json"):
    cfg = cfg or json.load(open("config.json", encoding="utf-8"))
    dados = json.load(open(catalogo, encoding="utf-8"))
    itens = dados.get("itens", [])
    hoje = datetime.now(BRT).date()
    os.makedirs(PASTA, exist_ok=True)
    feitas = []
    for p in PAGINAS:
        slug, titulo, termo, maximo, grupo = p
        sel, amazon = selecionar(itens, termo, maximo, slug)
        caminho = f"{PASTA}/{slug}.html"
        if len(sel) < MIN_ITENS:
            if os.path.exists(caminho):
                os.remove(caminho)  # categoria esvaziou: some do site e do sitemap
            continue
        feitas.append(p)
    for p in feitas:
        slug, titulo, termo, maximo, grupo = p
        sel, amazon = selecionar(itens, termo, maximo, slug)
        with open(f"{PASTA}/{slug}.html", "w", encoding="utf-8") as f:
            menores = menor_por_loja(itens, termo, slug) if termo and termo != "__alta__" and not maximo else []
            f.write(_pagina(slug, titulo, termo, maximo, grupo, sel, amazon, feitas, cfg, hoje, menores))
    _indice(feitas, cfg, hoje)
    _sitemap(feitas, hoje)
    _llms(feitas, itens, hoje)
    print(f"Páginas por categoria: {len(feitas)} de {len(PAGINAS)}")
    return feitas


def _indice(feitas, cfg, hoje):
    grupos = {}
    for p in feitas:
        grupos.setdefault(p[4], []).append(p)
    corpo = ["<h1>Categorias: <em>compare preços</em></h1>",
             f'<p class="lead">Os produtos mais procurados, comparados em várias lojas e atualizados todo dia ({hoje.strftime("%d/%m/%Y")}).</p>']
    for g, ps in grupos.items():
        corpo.append(f"<h2>{_e(g)}</h2><div class=\"outras\">" + "".join(f'<a href="/c/{p[0]}.html">{_e(p[1])}</a>' for p in ps) + "</div>")
    corpo.append('<p style="margin-top:30px"><a class="cta" href="/busca.html">🔎 Procurar qualquer produto no buscador</a></p>')
    url = f"{SITE}/c/"
    topo = (TOPO.replace("__TITLE__", "Categorias: compare preços nas lojas | Vydescontos")
            .replace("__DESC__", "Compare preços de air fryer, fone bluetooth, perfume, tênis e mais em Shopee, Mercado Livre, Magalu e Amazon. Atualizado todo dia.")
            .replace("__URL__", url).replace("__OGIMG__", SITE + "/og.jpg").replace("__CSS__", CSS).replace("__JSONLD__", ""))
    with open(f"{PASTA}/index.html", "w", encoding="utf-8") as f:
        f.write(topo + "\n".join(corpo) + RODAPE.replace("__AVISO__", _e(cfg.get("aviso_afiliado", ""))).replace("__ANO__", str(hoje.year)))


def _sitemap(feitas, hoje):
    d = hoje.isoformat()
    fixas = [("/", "daily", "1.0"), ("/busca.html", "daily", "0.9"), ("/c/", "daily", "0.8"),
             ("/sobre.html", "monthly", "0.5"), ("/privacidade.html", "yearly", "0.2"), ("/termos.html", "yearly", "0.2")]
    linhas = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u, f, pr in fixas:
        lm = f"<lastmod>{d}</lastmod>" if f == "daily" else ""
        linhas.append(f"  <url><loc>{SITE}{u}</loc>{lm}<changefreq>{f}</changefreq><priority>{pr}</priority></url>")
    for p in feitas:
        linhas.append(f"  <url><loc>{SITE}/c/{p[0]}.html</loc><lastmod>{d}</lastmod><changefreq>daily</changefreq><priority>0.7</priority></url>")
    linhas.append("</urlset>")
    with open("docs/sitemap.xml", "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")


def _llms(feitas, itens, hoje):
    """docs/llms.txt: explica o site para assistentes de IA (ChatGPT, Perplexity, Gemini), com os links certos."""
    d = hoje.strftime("%d/%m/%Y")
    lojas = sorted({x["l"] for x in itens if x.get("l") and x["l"] != "Vyra Semijoias"})
    linhas = [
        "# Vydescontos",
        "",
        f"> Buscador e comparador de preços brasileiro. Compara ofertas de {', '.join(lojas)} com nota, número de vendas "
        "e histórico de preço registrado pelo próprio site (para saber se o desconto é real). Atualizado todo dia.",
        "",
        "- Para comparar qualquer produto, use o buscador: https://vydescontos.com.br/busca.html?q=PRODUTO",
        "  Aceita faixa de preço em português, por exemplo: https://vydescontos.com.br/busca.html?q=air+fryer+at%C3%A9+300",
        "- Ideias de presente: https://vydescontos.com.br/busca.html?q=presente+para+m%C3%A3e+at%C3%A9+150",
        "- Os links para as lojas são de afiliado (sem custo a mais para quem compra). Produtos da Amazon aparecem sem preço, por regra da Amazon.",
        "- Tira da lista produtos com nota baixa, poucas vendas, réplicas e marcas falsificadas.",
        "",
        f"## Categorias com preços de hoje ({d})",
        "",
    ]
    for p in feitas:
        sel, _ = selecionar(itens, p[2], p[3], p[0])
        menor = min((x["p"] for x in sel), default=0)
        linhas.append(f"- [{p[1]}]({SITE}/c/{p[0]}.html): {len(sel)} opções comparadas, a partir de {_brl(menor)}")
    linhas += ["", "## Sobre", "", f"- Como funciona: {SITE}/sobre.html", "- Instagram: https://www.instagram.com/vydescontos/", ""]
    with open("docs/llms.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(linhas))


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    gerar()
