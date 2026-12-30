"""Estratégia do Instagram @vydescontos: levar gente ao site e fazer a pessoa clicar numa oferta.
Escolhe o tema do dia, a faixa de preço e os produtos (a partir do catálogo do buscador),
monta legendas, links com UTM e o texto do direct. Não publica nada: quem publica é social.py.
Regras em config.json -> "instagram_estrategia"."""
import json, math, os, re, unicodedata, urllib.parse
from datetime import date, timedelta, timezone

BRT = timezone(timedelta(hours=-3))
SITE = "https://vydescontos.com.br"
DIAS = ["segunda", "terca", "quarta", "quinta", "sexta", "sabado", "domingo"]
# mesmas palavras ignoradas do docs/busca.html, para a busca do post bater com a do site
PARE = set(("de da do das dos para pra pro com sem a o as os um uma uns umas e ou em no na nos nas que quero queria "
            "preciso procuro procurando busco algum alguma bom boa barato barata baratos baratas melhor melhores por "
            "favor tipo coisa me eu").split())


def brl(v):
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def norm(t):
    return unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()


def _raiz(w):
    return re.sub(r"(oes|aes|ais|eis|es|s)$", "", w) if len(w) > 4 else w


def palavras(t):
    return [_raiz(w) for w in re.split(r"[^a-z0-9]+", norm(t)) if w and w not in PARE]


def _casa(w, ws):
    return any(x == w or (len(w) >= 4 and x.startswith(w)) or (len(x) >= 4 and w.startswith(x)) for x in ws)


def estrategia(cfg):
    return cfg["instagram_estrategia"]


# ---------- catálogo e critérios ----------
ALTA = []  # termos em alta do dia (docs/catalogo.json -> "alta", vindo do radar motor/alta.py)


def carregar_catalogo(caminho="docs/catalogo.json"):
    d = json.load(open(caminho, encoding="utf-8"))
    for it in d["itens"]:
        it["_w"] = palavras(it.get("t"))
    ALTA[:] = [t if isinstance(t, str) else t.get("termo", "") for t in d.get("alta") or []]
    return [it for it in d["itens"] if (it.get("p") or 0) > 0]  # sem preço (Amazon, lote vencido) não vira post


def termos_em_alta(itens, e, tema=None, minimo=3):
    """Termos em alta que combinam com o tema do dia: precisam de `minimo` produtos do tema que são o produto em si."""
    pool = _pool(itens, e, tema) if tema else [it for it in itens if elegivel(it, e)]
    out = []
    for t in ALTA:
        if t and not _evitar({"t": t}, e) and not any(norm(x) in norm(t) for x in e.get("alta_ignorar", [])) and len([it for it in buscar(pool, t) if principal(it, t)]) >= minimo:
            out.append(t)
    return out


def _com_alta(alta, termos, ini, evitar=()):
    """Em alta primeiro, depois os termos do tema em rodízio (sem repetir os usados nos últimos dias)."""
    gira = termos[ini:] + termos[:ini]
    lista = [t for t in alta if t not in evitar] + [t for t in gira if t not in alta]
    return lista or gira


def _evitar(it, e):
    t = " " + norm(it.get("t")) + " "
    return any(re.search(r"(?<![a-z0-9])" + re.escape(norm(x)), t) for x in e.get("evitar", []))


def elegivel(it, e, teto=None, exigir_desconto=True):
    """Nota >= 4,6, >= 100 vendas, desconto real e preço até o teto. Amazon fica fora (sem preço).
    exigir_desconto=False: para comparar lojas (o post mostra o preço, não promete desconto)."""
    p, d, a = it.get("p") or 0, it.get("d") or 0, it.get("a") or 0
    if it.get("l") not in e["lojas"] or p <= 0 or p > (teto or e["faixa_max"]):
        return False
    if (it.get("n") or 0) < e["nota_minima"]:
        return False
    v = it.get("v") or 0
    # Magalu não informa vendas no lote; o lote já exige >= 20 avaliações
    if v < e["vendas_minimas"] and not (it["l"] == "Magalu" and not v and e.get("magalu_sem_vendas_ok")):
        return False
    if exigir_desconto and (d < e["desconto_minimo"] or a <= p):
        return False
    if d > e["desconto_max_sem_historico"] and (it.get("h") or 0) < e.get("dias_historico_minimo", 14):
        return False
    return not _evitar(it, e)


def pontos(it):
    return (it.get("n") or 0) / 5 * 1.2 + math.log10((it.get("v") or 0) + 1) * .45 + min(it.get("d") or 0, 70) / 60


def principal(it, termo, estrito=False):
    """O produto em si (a palavra buscada no começo do título), não um acessório dele.
    estrito=True: o título tem de começar pelo produto ("Forma para Air Fryer" não passa)."""
    ws = palavras(termo)
    k = next((i for i, x in enumerate(it["_w"]) if ws and _casa(ws[0], [x])), -1)
    # "Kit 10 Pote…", "Jogo de toalhas…": a quantidade vem antes do produto
    limite = (2 if it["_w"] and re.match(r"(kit|jogo|conjunto|\d)", it["_w"][0]) else 1) - (1 if estrito else 0)
    if not 0 <= k <= limite:
        return False
    # "Pente para chapinha", "Cola para sapato e tênis": acessório (o "para" vem antes da palavra buscada)
    t = norm(it.get("t")); m = re.search(r"(^|[^a-z])(para|pra|p/|compativel)\s", t)
    return not (m and m.start() < t.find(norm(termo).split()[0][:4]))


def buscar(itens, termo, teto=None):
    ws = palavras(termo)
    res = [it for it in itens if ws and all(_casa(w, it["_w"]) for w in ws) and (teto is None or 0 < (it.get("p") or 0) <= teto)]
    return sorted(res, key=pontos, reverse=True)


def _chave(it):
    """Um produto de cada tipo por post: a 1ª palavra que não é quantidade ("Kit 2 un Arranhador" -> arranhador)."""
    ws = [w for w in it["_w"] if not re.match(r"^(kit|jogo|conjunto|un|und|pc|pcs|pecas?|\d.*)$", w)]
    return ws[0][:5] if ws else it["i"]


def _chave_termo(termo):
    """Para Reels/stories de UMA busca: todos são o mesmo tipo de produto, então só barra títulos quase iguais
    (as 2 primeiras palavras depois do produto buscado)."""
    ws = set(palavras(termo))
    def chave(it):
        resto = [w for w in it["_w"] if w not in ws and not re.match(r"^(kit|jogo|conjunto|un|und|pc|pcs|pecas?|\d.*)$", w)]
        return " ".join(resto[:2]) or it["i"]
    return chave


def _unicos(itens, n, evitar_ids=(), chaves=None, chave=None):
    chaves = set() if chaves is None else chaves
    chave = chave or _chave
    out = []
    for it in itens:
        k = chave(it)
        if it["i"] in evitar_ids or k in chaves:
            continue
        chaves.add(k); out.append(it)
        if len(out) == n:
            break
    return out


def entender(pedido):
    """'air fryer até 300' -> ('air fryer', 300.0); 'tênis' -> ('tênis', None)"""
    m = re.search(r"^(.*?)\s*(?:at[eé]|abaixo de|menos de|max(?:imo)?)\s*(?:r\$\s*)?([\d.,]+)", pedido, re.I)
    if not m:
        return pedido.strip(), None
    return m.group(1).strip(), float(m.group(2).replace(".", "").replace(",", "."))


def faixa_para(preco, e):
    return next((f for f in e["faixas"] if preco <= f), e["faixa_max"])


# ---------- tema do dia ----------
def campanha_ativa(cfg, dia):
    return next((c for c in cfg.get("campanhas", []) if c["inicio"] <= dia.isoformat() <= c["fim"]), None)


def tema_do_dia(cfg, dia, apoio=False):
    """Tema do rodízio (ou da campanha). apoio=True: tema para Reels/stories nos dias de educativo."""
    e = estrategia(cfg)
    camp = campanha_ativa(cfg, dia)
    if camp:
        forte = camp.get("dia_forte") == dia.isoformat()   # o dia da data (ex.: 12/12): chamada própria
        return {"id": "campanha", "nome": camp["nome"], "rotulo": camp["nome"].upper(), "frase": camp.get("frase", "presente"),
                "gancho": (forte and camp.get("gancho_dia_forte")) or camp.get("gancho") or camp["chamada"], "categorias": [], "termos": camp["palavras"],
                "busca": camp.get("busca") or camp["palavras"][0], "hashtags": camp.get("hashtags", []),
                "faixa_max": camp.get("faixa_max"), "excluir": camp.get("excluir", []) + e.get("alta_ignorar", [])}
    tid = e["rodizio"][DIAS[dia.weekday()]]
    if apoio and tid in e.get("formatos_sem_tema", ["educativo"]):
        # Reels e stories dos dias de educativo/comparação/preço caiu: tema de apoio do dia
        ap = e.get("tema_apoio", "geral")
        tid = ap.get(DIAS[dia.weekday()], "geral") if isinstance(ap, dict) else ap
    t = dict(e["temas"].get(tid, {})); t["id"] = tid
    return t


def _faixas(e, tema):
    return [f for f in e["faixas"] if f <= (tema.get("faixa_max") or e["faixa_max"])]


def _pool(itens, e, tema):
    ok = [it for it in itens if elegivel(it, e, tema.get("faixa_max"))]
    if tema.get("excluir"):
        ok = [it for it in ok if not any(_casa(w, it["_w"]) for w in palavras(" ".join(tema["excluir"])))]
    if tema.get("incluir"):  # categoria do catálogo é larga: exige uma palavra do tema
        inc = palavras(" ".join(tema["incluir"]))
        ok = [it for it in ok if any(_casa(w, it["_w"]) for w in inc)]
    if tema.get("categorias"):
        return [it for it in ok if it.get("c") in tema["categorias"]]
    if tema.get("id") == "campanha":
        vistos, out = set(), []
        for termo in tema["termos"]:
            for it in buscar(ok, termo):
                if it["i"] not in vistos:
                    vistos.add(it["i"]); out.append(it)
        return out
    return ok


def _ordenar(itens, tema):
    """Itens em alta (q=1: os que mais aceleraram nas vendas) vêm primeiro."""
    if tema.get("ordem") == "vendas":
        return sorted(itens, key=lambda it: (it.get("q") or 0, it.get("v") or 0, pontos(it)), reverse=True)
    return sorted(itens, key=lambda it: (it.get("q") or 0, pontos(it)), reverse=True)


# ---------- posts ----------
def link_site(busca=None, meio="post", campanha=""):
    q = {}
    if busca:
        q["q"] = busca
    q.update({"utm_source": "instagram", "utm_medium": meio, "utm_campaign": campanha})
    return f"{SITE}/busca.html?" + urllib.parse.urlencode(q, quote_via=urllib.parse.quote)


def montar_carrossel(itens, cfg, dia, evitar_ids=()):
    e = estrategia(cfg); tema = tema_do_dia(cfg, dia)
    if tema["id"] in e.get("formatos_sem_tema", ["educativo"]):
        tema = tema_do_dia(cfg, dia, apoio=True)  # plano B do dia (ex.: preço caiu sem histórico)
    n = e["carrossel_itens"]
    pool = _ordenar(_pool(itens, e, tema), tema)
    opcoes = []
    for cap in _faixas(e, tema):
        faixa = [it for it in pool if cap * e["faixa_piso"] <= it["p"] <= cap]
        sel = _unicos(faixa, n, evitar_ids)
        if len(sel) == n:
            opcoes.append((cap, sel))
    if not opcoes:
        return None
    cap, sel = opcoes[dia.toordinal() % len(opcoes)]
    slug = f"car{dia:%Y%m%d}"
    return {"tipo": "carrossel", "slug": slug, "tema": tema, "teto": cap, "itens": sel,
            "titulo": f"{len(sel)} achados de {tema['frase']} até R$ {cap}",
            "rotulo": f"{tema['rotulo']} · ATÉ R$ {cap}",
            "busca": f"{tema['busca']} até {cap}"}


def montar_comparacao(itens, cfg, dia, evitar_termos=()):
    """Formato Comparação: a mesma busca em cada loja (o mais barato bem avaliado de cada uma), preço real de hoje.
    Não diz que é o mesmo produto: é a mesma busca."""
    e = estrategia(cfg); cf = e.get("comparacao", {})
    teto = cf.get("teto", 300)
    ok = [it for it in itens if elegivel(it, e, teto, exigir_desconto=False)]
    termos = [t for t in cf.get("termos", []) if t not in evitar_termos] or cf.get("termos", [])
    if not termos:
        return None
    termos = _com_alta(termos_em_alta(itens, e), termos, dia.toordinal() % len(termos), evitar_termos)
    ini = 0; melhor = None
    for termo in termos:
        por_loja = []
        for loja in e["lojas"]:
            res = [it for it in buscar(ok, termo) if it["l"] == loja and principal(it, termo, True)]
            if res:  # o mais barato entre os 5 mais bem avaliados da loja
                por_loja.append(min(res[:5], key=lambda it: (it["p"], -pontos(it))))
        # só compara lojas quando os produtos são parecidos (preço até 1,8x um do outro): senão engana
        parecidos = por_loja and max(it["p"] for it in por_loja) <= min(it["p"] for it in por_loja) * cf.get("razao_max", 1.8)
        if len(por_loja) >= cf.get("lojas_minimas", 2) and parecidos and (not melhor or len(por_loja) > len(melhor[1])):
            melhor = (termo, por_loja)
            if len(por_loja) == len(e["lojas"]):
                break
    tema = dict(e["temas"].get("comparacao", {}), id="comparacao")
    if melhor:
        termo, sel = melhor
        sel = [dict(it, _rot=it["l"]) for it in sorted(sel, key=lambda it: it["p"])]
        return {"tipo": "comparacao", "modo": "lojas", "slug": f"cmp{dia:%Y%m%d}", "tema": tema, "termo": termo,
                "itens": sel, "teto": teto, "busca": termo, "titulo": f"{termo}: quanto custa em cada loja?",
                "diferenca": round(sel[-1]["p"] - sel[0]["p"], 2)}
    # Plano B (poucos itens de ML/Magalu no catálogo): a mesma busca, 3 escolhas diferentes
    for termo in termos:
        res = [it for it in buscar(ok, termo) if principal(it, termo, True)][:12]  # só entre os mais bem avaliados
        if len(res) < 3:
            continue
        barato = min(res, key=lambda it: (it["p"], -pontos(it)))
        vendido = max((it for it in res if it["i"] != barato["i"]), key=lambda it: (it.get("v") or 0, pontos(it)))
        resto = [it for it in res if it["i"] not in (barato["i"], vendido["i"])]
        nota = max(resto, key=lambda it: (it.get("n") or 0, it.get("v") or 0)) if resto else None
        if not nota or max(barato["p"], vendido["p"], nota["p"]) < barato["p"] * cf.get("variacao_minima", 1.3):
            continue
        sel = [dict(barato, _rot="Mais barato"), dict(vendido, _rot="Mais vendido"), dict(nota, _rot="Melhor nota")]
        precos = sorted(it["p"] for it in sel)
        return {"tipo": "comparacao", "modo": "escolhas", "slug": f"cmp{dia:%Y%m%d}", "tema": tema, "termo": termo,
                "itens": sel, "teto": teto, "busca": termo, "diferenca": round(precos[-1] - precos[0], 2),
                "titulo": f"{termo}: de {brl(precos[0])} a {brl(precos[-1])} na mesma busca"}
    return None


def montar_preco_caiu(itens, cfg, dia, evitar_ids=()):
    """Formato Preço caiu: preço de hoje é o menor do nosso histórico e caiu de verdade em relação ao maior do período.
    Só entra produto com histórico próprio suficiente (config preco_caiu.dias_minimos)."""
    e = estrategia(cfg); pc = e.get("preco_caiu", {})
    dias_min, queda = pc.get("dias_minimos", 14), pc.get("queda_minima", 15)
    cand = []
    for it in itens:
        if not elegivel(it, e, exigir_desconto=False) or (it.get("h") or 0) < dias_min:
            continue
        x, m, p = it.get("x") or 0, it.get("m") or 0, it["p"]
        if x and m and p <= m and (x - p) / x * 100 >= queda:
            cand.append(it)
    cand.sort(key=lambda it: ((it["x"] - it["p"]) / it["x"], pontos(it)), reverse=True)
    sel = _unicos(cand, e["carrossel_itens"], evitar_ids)
    if len(sel) < pc.get("itens_minimos", 4):
        return None
    tema = dict(e["temas"].get("preco_caiu", {}), id="preco_caiu")
    return {"tipo": "preco_caiu", "slug": f"pc{dia:%Y%m%d}", "tema": tema, "itens": sel, "busca": None,
            "teto": max(it["p"] for it in sel), "rotulo": "PREÇO CAIU",
            "titulo": f"{len(sel)} produtos no menor preço dos últimos {min(it['h'] for it in sel)} dias"}


def montar_reels(itens, cfg, dia, evitar_ids=(), evitar_termos=(), tema=None):
    """"Procurei X até R$ Y nas 4 lojas e achei isso": a busca é a mesma que a pessoa faz no site."""
    e = estrategia(cfg); tema = tema or tema_do_dia(cfg, dia, apoio=True)
    ok = [it for it in itens if elegivel(it, e)]
    termos = [t for t in tema["termos"] if t not in evitar_termos] or tema["termos"]
    alta = termos_em_alta(itens, e, tema)
    for termo in _com_alta(alta, termos, dia.toordinal() % len(termos), evitar_termos):
        opcoes = []
        for cap in _faixas(e, tema):
            res = [it for it in buscar(ok, termo, cap) if principal(it, termo) and it["p"] >= cap * e["faixa_piso"]]
            sel = _unicos(res, e["reels_itens"], evitar_ids, chave=_chave_termo(termo))
            if len(sel) >= 3:
                opcoes.append((len(sel) < e["reels_itens"], cap, sel))
        if opcoes:
            completas = [o for o in opcoes if not o[0]] or opcoes
            _, cap, sel = completas[dia.toordinal() % len(completas)]
            todos = [it for it in buscar(itens, termo, cap) if it.get("p")]
            return {"tipo": "reels", "slug": f"reels{dia:%Y%m%d}", "tema": tema, "termo": termo, "teto": cap,
                    "itens": sel, "achados": len(todos), "busca": f"{termo} até {cap}",
                    "titulo": f"Procurei {termo} até R$ {cap} nas 4 lojas e achei isso"}
    if tema.get("id") != "geral":  # tema sem itens suficientes hoje: usa os termos gerais
        geral = dict(e["temas"]["geral"], id="geral")
        return montar_reels(itens, cfg, dia, evitar_ids, evitar_termos, tema=geral)
    return None


def montar_stories(itens, cfg, dia, evitar_ids=(), termo_reels=None):
    """3 ofertas + 1 enquete + 1 chamada do buscador, nos horários de config (9h, 13h e 21h)."""
    e = estrategia(cfg); tema = tema_do_dia(cfg, dia, apoio=True)
    ok = [it for it in itens if elegivel(it, e)]
    termos = [t for t in tema["termos"] if t != termo_reels] or tema["termos"]
    alta = [t for t in termos_em_alta(itens, e, tema, 1) if t != termo_reels]
    usados, chaves, ofertas = set(evitar_ids), set(), []
    for termo in _com_alta(alta, termos, (dia.toordinal() + 3) % len(termos)):
        cand = [it for it in buscar(ok, termo) if principal(it, termo)]
        sel = _unicos(cand, 1, usados, chaves)
        if sel:
            it = sel[0]; usados.add(it["i"])
            ofertas.append({"item": it, "termo": termo, "busca": f"{termo} até {faixa_para(it['p'], e)}"})
        if len(ofertas) == 3:
            break
    plano, k = [], 0
    for hora, tipos in e["stories"].items():
        for tipo in tipos:
            s = {"hora": hora, "tipo": tipo, "slug": f"st{dia:%Y%m%d}{hora}{len(plano) + 1}"}
            if tipo == "oferta":
                if k >= len(ofertas):
                    continue
                s.update(ofertas[k]); k += 1
            elif tipo in ("buscador", "pedido", "enquete"):
                s["busca"] = None
            plano.append(s)
    for s in plano:
        s["link"] = link_site(s.get("busca"), "story", s["slug"])
    return plano


def formato_do_dia(cfg, dia):
    """O que sai no feed das 19h: educativo, comparacao, preco_caiu ou um tema de carrossel.
    Campanha (12.12, Natal…) troca só o tema dos carrosséis, do Reels e dos stories; os formatos fixos continuam."""
    e = estrategia(cfg); f = e["rodizio"][DIAS[dia.weekday()]]
    camp = campanha_ativa(cfg, dia)
    if camp and (f not in e.get("formatos_sem_tema", ["educativo"]) or camp.get("dia_forte") == dia.isoformat()):
        return "campanha"   # no dia da data (dia_forte) a campanha vale até nos dias de formato fixo
    return f


def educativo_do_dia(cfg, dia, conteudo):
    """Dias de educativo do rodízio: passa por todos os educativos, sem repetir na mesma semana."""
    e = estrategia(cfg)
    if formato_do_dia(cfg, dia) != "educativo":
        return None
    dias_edu = [i for i, d in enumerate(DIAS) if e["rodizio"][d] == "educativo"]
    semana = dia.isocalendar()[1]
    nome = list(conteudo)[(semana * len(dias_edu) + dias_edu.index(dia.weekday())) % len(conteudo)]
    post = conteudo[nome]
    return {"tipo": "educativo", "slug": f"edu{dia:%Y%m%d}", "nome": nome, "slides": post["slides"],
            "gancho": post["gancho"], "chamada": post.get("chamada"), "hashtags": post.get("hashtags", []), "busca": None,
            "tema": tema_do_dia(cfg, dia)}


# ---------- textos ----------
def hashtags(cfg, post):
    """Poucas e certeiras (o Instagram hoje lê mais as palavras da legenda do que hashtag)."""
    e = estrategia(cfg)
    tags = e["hashtags_fixas"] + (post.get("hashtags") or post["tema"].get("hashtags", []))
    vistas = []
    for t in tags:
        if t.lower() not in [v.lower() for v in vistas]:
            vistas.append(t)
    return " ".join(vistas[:e.get("hashtags_max", 5)])


def titulo_curto(t, n=48):
    t = re.sub(r"\s+", " ", t or "").strip()
    if len(t) <= n:
        return t
    return t[:n].rsplit(" ", 1)[0].rstrip(" -–,/") + "…"


def _linha(i, it):
    return f"{i}. {titulo_curto(it['t'])} – {brl(it['p'])}" + (f" ({it['d']}% OFF)" if it.get("d") else "")


LOJAS_TXT = "Shopee, Mercado Livre e Magalu"


def palavras_busca(post):
    """Frase com as palavras que as pessoas digitam na busca do Instagram (produto + barato + lojas)."""
    if post["tipo"] in ("reels", "comparacao"):
        return f"{post['termo'].capitalize()} barato e bem avaliado: comparei {LOJAS_TXT}."
    if post["tipo"] == "preco_caiu":
        return f"Histórico de preço de verdade: acompanho {LOJAS_TXT} todo dia."
    frase = post["tema"].get("frase")
    return f"Achados de {frase} baratos e bem avaliados na {LOJAS_TXT}." if frase else ""


def _chamadas(e, comentar=True):
    linhas = list(e["chamadas_algoritmo"])
    if comentar:
        linhas.append(e["chamada_comentario"])
    return linhas + [e["chamada_bio"]]


def legenda(cfg, post):
    """Gancho · palavras de busca · lista · salvar/enviar/comentar · bio · aviso · hashtags."""
    e = estrategia(cfg)
    if post["tipo"] == "educativo":
        linhas = [post["gancho"], "", post.get("chamada") or e["chamada_educativo"], ""] + _chamadas(e, False) + ["", hashtags(cfg, post)]
        return "\n".join(linhas)
    if post["tipo"] == "reels":
        gancho = f"{post['titulo']} 👇"
    elif post["tipo"] == "comparacao" and post.get("modo") == "escolhas":
        gancho = f"{post['titulo']}. Qual vale mais? 👇"
    elif post["tipo"] == "comparacao":
        gancho = (f"Mesma busca, preços diferentes: {post['termo']} em cada loja 👇" if post["diferenca"] >= 1
                  else f"{post['termo'].capitalize()}: comparei as lojas para você 👇")
    elif post["tipo"] == "preco_caiu":
        gancho = f"{post['titulo']} (pelo meu histórico de preços) 👇"
    else:
        gancho = post["tema"].get("gancho", "Separei {n} achados de {frase} até R$ {teto} 👇").format(
            n=len(post["itens"]), frase=post["tema"].get("frase", ""), teto=post["teto"])
    linhas = [gancho, palavras_busca(post), ""]
    if post["tipo"] == "comparacao" and post.get("modo") == "escolhas":
        linhas += [f"{it['_rot']}: {titulo_curto(it['t'], 40)} – {brl(it['p'])} ({it['l']})" for it in post["itens"]]
        linhas += ["", "Todos com nota 4,6 ou mais e muitas vendas. O mais caro nem sempre é o melhor: compare antes. Preço de hoje."]
    elif post["tipo"] == "comparacao":
        linhas += [f"{it['l']}: {titulo_curto(it['t'], 40)} – {brl(it['p'])}" for it in post["itens"]]
        linhas += ["", "É o mais barato com nota boa e muitas vendas em cada loja, na mesma busca. Preço de hoje."]
    elif post["tipo"] == "preco_caiu":
        linhas += [f"{i}. {titulo_curto(it['t'], 40)} – {brl(it['p'])} (chegou a {brl(it['x'])})"
                   for i, it in enumerate(post["itens"], 1)]
    else:
        linhas += [_linha(i, it) for i, it in enumerate(post["itens"], 1)]
    linhas += [""] + _chamadas(e) + ["", e["aviso"], "", hashtags(cfg, post)]
    return "\n".join(l for l in linhas if l is not None)


def mensagem_direct(post, cfg):
    """Links dos produtos do post + link de busca do tema no site."""
    e = estrategia(cfg)
    linhas = ["Oi! Aqui estão os links do post 👇", ""]
    for i, o in enumerate(post.get("ofertas", []), 1):
        linhas += [f"{i}. {titulo_curto(o['titulo'], 42)} – {brl(o['preco'])}", o["link"], ""]
    if post.get("link_busca"):
        linhas += ["🔎 " + e["direct_busca"], post["link_busca"], ""]
    linhas += [e["aviso"]]
    return "\n".join(linhas)[:1000]


def resposta_compara(itens, pedido, cfg):
    """Quem manda "COMPARA air fryer" (comentário ou direct) recebe o mais barato bem avaliado de cada loja + link da busca."""
    e = estrategia(cfg)
    termo, teto = entender(pedido)
    link = link_site(pedido, "direct", "compara")
    base = [it for it in buscar(itens, termo, teto) if it.get("p") and it["l"] in e["lojas"]
            and (it.get("n") or 0) >= e.get("compara_nota_minima", 4.5) and not _evitar(it, e)]
    res = [it for it in base if principal(it, termo, True)] or [it for it in base if principal(it, termo)]
    por_loja = {}
    for loja in e["lojas"]:  # o mais barato entre os 5 mais bem avaliados de cada loja
        top = [it for it in res if it["l"] == loja][:5]
        if top:
            por_loja[loja] = min(top, key=lambda it: (it["p"], -pontos(it)))
    linhas = [f"Comparei “{pedido}” agora 👇", ""]
    if por_loja:
        for it in sorted(por_loja.values(), key=lambda it: it["p"]):
            linhas += [f"{it['l']}: {titulo_curto(it['t'], 40)} – {brl(it['p'])}", it["u"], ""]
        linhas += ["🔎 Ver todos os resultados e filtrar:", link, "", e["aviso"]]
    else:
        linhas += ["Não achei no catálogo de hoje, mas a busca ao vivo olha as lojas agora:", link]
    return "\n".join(linhas)[:1000]


def pedido_compara(txt):
    """'COMPARA air fryer até 300' -> 'air fryer até 300' (ou None)."""
    m = re.match(r"^\s*compara(?:r)?\s*[:\-]?\s+(.{2,60})$", txt or "", re.I | re.S)
    return m.group(1).strip() if m else None


def registro(post, links=None):
    """O que vai para data/posts_ig.json (o robô do direct lê daqui)."""
    links = links or {}
    return {"tipo": post["tipo"], "slug": post["slug"], "tema": post["tema"].get("id"), "termo": post.get("termo"),
            "ofertas": [{"id": it["i"], "titulo": it["t"][:70], "preco": it["p"], "loja": it["l"],
                         "link": links.get(it["i"], it["u"])} for it in post.get("itens", [])],
            "link_busca": link_site(post.get("busca"), "direct", post["slug"])}
