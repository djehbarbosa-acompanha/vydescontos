"""Catálogo do buscador (docs/catalogo.json) e histórico próprio de preços (data/precos.json).

Roda uma vez por dia (na primeira rodada do motor após as 6h). Junta:
- Shopee: busca pela API oficial de afiliados em dezenas de termos (só produtos bem avaliados e vendidos);
- Mercado Livre, Magalu e Amazon: os lotes semanais em data/ml, data/magalu e data/amazon;
- a vitrine do dia.
O histórico de preços guarda 1 preço por dia por produto (até 90 dias). É o que permite
mostrar "menor preço em 30 dias" e provar se o desconto é real.
"""
import json, os, time, unicodedata, re
from datetime import datetime, timedelta, timezone

BRT = timezone(timedelta(hours=-3))
SAIDA = "docs/catalogo.json"
PRECOS = "data/precos.json"
DIAS_HIST = 90

# Categorias da Shopee (shopee.com.br/all_categories, número no link "-cat.N").
# De fora: Alimentos e Bebidas (bebida alcoólica), Automóveis, Motocicletas e Shopee Doações.
CATEGORIAS_SHOPEE = [
    (11059978, "Acessórios de Moda"), (11117089, "Acessórios para Veículos"), (11059991, "Animais Domésticos"),
    (11059974, "Beleza"), (11059997, "Bolsas Femininas"), (11059985, "Bolsas Masculinas"),
    (11059982, "Brinquedos e Hobbies"), (11059983, "Casa e Construção"), (11059988, "Celulares e Dispositivos"),
    (11059977, "Computadores e Acessórios"), (11059976, "Câmeras e Drones"), (11059984, "Eletrodomésticos"),
    (11059992, "Esportes e Lazer"), (11059980, "Jogos e Consoles"), (11059975, "Livros e Revistas"),
    (11059973, "Moda Infantil"), (11059989, "Mãe e Bebê"), (11059993, "Papelaria"), (11059996, "Relógios"),
    (11059998, "Roupas Femininas"), (11059986, "Roupas Masculinas"), (11116689, "Roupas Plus Size"),
    (11059999, "Sapatos Femininos"), (11059987, "Sapatos Masculinos"), (11059981, "Saúde"),
    (11059995, "Viagens e Bagagens"), (11059971, "Áudio"),
]

TERMOS = [
    "fone bluetooth", "smartwatch", "caixa de som bluetooth", "carregador turbo", "power bank", "mouse sem fio",
    "teclado", "ring light", "câmera de segurança", "lâmpada inteligente", "tv box", "suporte celular",
    "air fryer", "panela", "jogo de panelas", "organizador", "pote hermético", "garrafa térmica", "liquidificador",
    "cafeteira", "aspirador", "mop",
    # cozinha (categorias fracas: variações para trazer mais itens)
    "fritadeira elétrica", "air fryer 4l", "air fryer forno", "panela de pressão", "panela elétrica de arroz",
    "frigideira antiaderente", "jogo de panelas inox", "panela cerâmica", "caçarola", "assadeira",
    "jogo de facas", "tábua de corte", "utensílios de cozinha silicone", "escorredor de louça", "porta temperos",
    "mixer", "batedeira", "processador de alimentos", "sanduicheira", "chaleira elétrica",
    "aspirador robô", "aspirador vertical", "jogo de cama", "toalha de banho", "tapete", "cortina", "luminária",
    "ferramentas", "parafusadeira", "kit chave",
    "perfume feminino", "perfume masculino", "protetor solar", "sérum facial", "kit maquiagem", "escova secadora",
    "chapinha", "secador de cabelo", "hidratante", "shampoo",
    "tênis feminino", "tênis masculino", "bolsa feminina", "mochila", "vestido", "conjunto feminino", "camiseta masculina",
    "relógio", "óculos de sol", "semijoia",
    "brinquedo", "lego", "boneca", "roupa infantil", "mochila escolar",
    "creatina", "whey protein", "garrafa academia", "tapete yoga",
    "ração", "cama pet", "arranhador",
    "decoração natal", "árvore de natal", "kit presente",
    # produtos de valor maior (R$ 150 a R$ 1.000): a comissão em reais compensa mais que a do item de R$ 30
    "ventilador de coluna", "climatizador", "ventilador de teto", "forno elétrico", "cooktop", "micro-ondas",
    "cafeteira expresso", "purificador de água", "lavadora de alta pressão", "máquina de costura",
    "furadeira de impacto", "kit ferramentas completo", "smart tv", "monitor", "tablet", "projetor", "soundbar",
    "cadeira gamer", "cadeira de escritório", "mala de viagem", "bicicleta", "patinete", "carro elétrico infantil",
    "carrinho de bebê", "piscina", "colchão", "vitrola", "material escolar",
]


def _norm(t):
    return unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()


def precisa_atualizar():
    """Uma vez por dia, a partir das 6h (horário de Brasília)."""
    agora = datetime.now(BRT)
    if agora.hour < 6:
        return False
    try:
        dados = json.load(open(SAIDA, encoding="utf-8"))
        return dados.get("data") != agora.date().isoformat()
    except Exception:
        return True


def _shopee(cfg):
    import shopee, filtro, alta
    termos = list(cfg.get("busca_termos") or TERMOS)
    extras = [t for t in alta.termos_extras() if t not in termos]  # tendências descobertas ontem
    if extras:
        print("Catálogo: termos em alta incluídos:", ", ".join(extras))
    termos += extras
    itens = alta.top_shopee()  # lista oficial de mais vendidos (marcados com top=True)
    falhos = []
    for t in termos:
        try:
            itens += shopee.buscar(t, limite=50)
        except Exception as e:
            falhos.append(t)
        time.sleep(0.4)
    if falhos:  # segunda passada, mais devagar, nas buscas que falharam
        time.sleep(5)
        for t in list(falhos):
            try:
                itens += shopee.buscar(t, limite=50); falhos.remove(t)
            except Exception as e:
                print("Catálogo: Shopee falhou em", t, str(e)[:80])
            time.sleep(1.0)
    print(f"Catálogo: {len(termos) - len(falhos)} de {len(termos)} buscas da Shopee deram certo")
    # mais vendidos de cada categoria da Shopee: pega o que nenhuma palavra da lista cobre (vitrola, fantasia…)
    paginas = int(cfg.get("busca_categorias_paginas", 2))
    # A API usa números "globais" de categoria (não os do link do site): descobre pelos produtos de várias buscas
    globais = {}
    for t in termos[:40]:
        try:
            for c, n in shopee.categorias_de(t).items():
                globais[c] = globais.get(c, 0) + n
        except Exception as e:
            print("Catálogo: categorias de", t, "falhou", str(e)[:80])
        time.sleep(0.4)
    # os números do link do site (CATEGORIAS_SHOPEE) a API não aceita: sem os globais, pula esta parte
    cats = [(c, f"global {c}") for c, _ in sorted(globais.items(), key=lambda x: -x[1])]
    print("Catálogo: categorias da API:", len(cats), [c for c, _ in cats[:30]])
    for cat, nome in cats[:30]:
        n = 0
        for pg in range(1, paginas + 1):
            try:
                novos = shopee.buscar_categoria(cat, pg)
            except Exception as e:
                print("Catálogo: Shopee falhou na categoria", nome, e)
                break
            itens += novos; n += len(novos)
            time.sleep(0.4)
            if len(novos) < 50:
                break
        print(f"Catálogo: categoria {nome}: {n}")
    nota, vend = cfg.get("busca_nota_minima", 4.5), cfg.get("busca_vendas_minimas", 50)
    itens = [o for o in itens if o["nota"] >= nota and o["vendas"] >= vend]
    return filtro.filtrar(itens, cfg.get("bloqueio_replicas"))


def atualizar(cfg, vitrine_itens):
    import mercadolivre, amazon, filtro
    hoje = datetime.now(BRT).date().isoformat()
    fontes = []
    try:  # lotes vencidos: ficam no site sem preço ("Ver preço na loja"); os lotes novos vêm depois e prevalecem
        fontes += mercadolivre.carregar_vencidos(cfg.get("magalu", {}).get("loja", "magazinein_2469289"))
    except Exception as e:
        print("Catálogo: lotes vencidos falhou", e)
    if os.environ.get("SHOPEE_APP_ID"):
        fontes += _shopee(cfg)
    for nome, fn in (("Mercado Livre", lambda: mercadolivre.carregar()),
                     ("Magalu", lambda: mercadolivre.carregar_magalu(cfg.get("magalu", {}).get("loja", "magazinein_2469289"))),
                     ("Amazon", lambda: amazon.carregar(cfg)),
                     ("Escolhidos", lambda: mercadolivre.carregar_escolhidos())):
        try:
            fontes += fn()
        except Exception as e:
            print("Catálogo:", nome, "falhou", e)
    fontes += vitrine_itens

    # um registro por produto (a vitrine tem o link rastreado do site, então vem por último e prevalece)
    por_id = {}
    for o in fontes:
        if o.get("id") and o.get("titulo"):
            por_id[o["id"]] = o
    # o mesmo produto num lote novo, com preço: tira o vencido
    chave = lambda o: (o["loja"], _norm(o["titulo"]))
    com_preco = {chave(o) for o in por_id.values() if float(o.get("preco") or 0) > 0}
    por_id = {k: o for k, o in por_id.items() if float(o.get("preco") or 0) > 0 or chave(o) not in com_preco}

    # radar "em alta": vendas por dia de cada produto + lista oficial da Shopee
    em_alta, termos_alta = set(), []
    try:
        import alta
        hv = alta.registrar_vendas(por_id, hoje)
        r = alta.calcular(por_id, hv, list(cfg.get("busca_termos") or TERMOS), hoje, cfg.get("bloqueio_replicas"))
        em_alta = {x["id"] for x in r["produtos"]}
        termos_alta = [x["termo"] for x in r["termos"][:10]]
    except Exception as e:
        print("Aviso: radar em alta falhou", e)

    # histórico de preços
    try:
        hist = json.load(open(PRECOS, encoding="utf-8"))
    except Exception:
        hist = {}
    corte = (datetime.now(BRT).date() - timedelta(days=DIAS_HIST)).isoformat()
    for pid, o in por_id.items():
        p = float(o.get("preco") or 0)
        if p <= 0:
            continue
        serie = [x for x in hist.get(pid, []) if x[0] >= corte and x[0] != hoje]
        serie.append([hoje, round(p, 2)])
        hist[pid] = serie
    hist = {k: v for k, v in hist.items() if v and v[-1][0] >= corte}
    json.dump(hist, open(PRECOS, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

    from vitrine import categoria
    c30 = (datetime.now(BRT).date() - timedelta(days=30)).isoformat()
    itens = []
    for pid, o in por_id.items():
        p = float(o.get("preco") or 0)
        d = int(o.get("desconto") or 0)
        serie = [x[1] for x in hist.get(pid, []) if x[0] >= c30]
        it = {
            "i": pid, "l": o.get("loja") or "", "t": (o.get("titulo") or "")[:120], "p": p, "d": d,
            "n": round(float(o.get("nota") or 0), 1), "v": int(o.get("vendas") or 0),
            "img": o.get("imagem") or "", "u": o.get("link_vitrine") or o.get("link") or "",
            "c": categoria(o.get("titulo") or ""),
        }
        if p > 0 and 0 < d < 95:
            it["a"] = round(p / (1 - d / 100), 2)
        if len(serie) >= 2:
            it["m"] = min(serie); it["x"] = max(serie); it["h"] = len(serie)
        if pid in em_alta:
            it["q"] = 1  # 🔥 em alta
        g = filtro.ganho(o)
        if g >= 8:  # faixa da comissão estimada: só para os destaques da página inicial (ver filtro.ganho)
            it["g"] = 3 if g >= 50 else 2 if g >= 20 else 1
        itens.append(it)
    itens.sort(key=lambda x: (x["l"] != "Shopee", -x["v"]))
    lojas = sorted({x["l"] for x in itens})
    json.dump({"data": hoje, "gerado": datetime.now(BRT).strftime("%d/%m às %H:%M"), "lojas": lojas, "alta": termos_alta, "itens": itens},
              open(SAIDA, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"Catálogo: {len(itens)} produtos ({', '.join(lojas)}); histórico de preços com {len(hist)} produtos.")
