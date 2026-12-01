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
def carregar_catalogo(caminho="docs/catalogo.json"):
    d = json.load(open(caminho, encoding="utf-8"))
    for it in d["itens"]:
        it["_w"] = palavras(it.get("t"))
    return d["itens"]


def _evitar(it, e):
    t = " " + norm(it.get("t")) + " "
    return any(re.search(r"(?<![a-z0-9])" + re.escape(norm(x)), t) for x in e.get("evitar", []))


def elegivel(it, e, teto=None):
    """Nota >= 4,6, >= 100 vendas, desconto real e preço até o teto. Amazon fica fora (sem preço)."""
    p, d, a = it.get("p") or 0, it.get("d") or 0, it.get("a") or 0
    if it.get("l") not in e["lojas"] or p <= 0 or p > (teto or e["faixa_max"]):
        return False
    if (it.get("n") or 0) < e["nota_minima"]:
        return False
    v = it.get("v") or 0
    # Magalu não informa vendas no lote; o lote já exige >= 20 avaliações
    if v < e["vendas_minimas"] and not (it["l"] == "Magalu" and not v and e.get("magalu_sem_vendas_ok")):
        return False
    if d < e["desconto_minimo"] or a <= p:
        return False
    if d > e["desconto_max_sem_historico"] and (it.get("h") or 0) < e.get("dias_historico_minimo", 14):
        return False
    return not _evitar(it, e)


def pontos(it):
    return (it.get("n") or 0) / 5 * 1.2 + math.log10((it.get("v") or 0) + 1) * .45 + min(it.get("d") or 0, 70) / 60


def principal(it, termo):
    """O produto em si (a palavra buscada no começo do título), não um acessório dele."""
    ws = palavras(termo)
    k = next((i for i, x in enumerate(it["_w"]) if ws and _casa(ws[0], [x])), -1)
    # "Kit 10 Pote…", "Jogo de toalhas…": a quantidade vem antes do produto
    limite = 2 if it["_w"] and re.match(r"(kit|jogo|conjunto|\d)", it["_w"][0]) else 1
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


def _unicos(itens, n, evitar_ids=(), chaves=None):
    chaves = set() if chaves is None else chaves
    out = []
    for it in itens:
        k = _chave(it)
        if it["i"] in evitar_ids or k in chaves:
            continue
        chaves.add(k); out.append(it)
        if len(out) == n:
            break
    return out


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
        return {"id": "campanha", "nome": camp["nome"], "rotulo": camp["nome"].upper(), "frase": camp.get("frase", "presente"),
                "gancho": camp.get("gancho") or camp["chamada"], "categorias": [], "termos": camp["palavras"],
                "busca": camp.get("busca") or camp["palavras"][0], "hashtags": camp.get("hashtags", []),
                "faixa_max": camp.get("faixa_max")}
    tid = e["rodizio"][DIAS[dia.weekday()]]
    if tid == "educativo" and apoio:
        tid = e.get("tema_apoio_educativo", "geral")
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
    if tema.get("ordem") == "vendas":
        return sorted(itens, key=lambda it: (it.get("v") or 0, pontos(it)), reverse=True)
    return sorted(itens, key=pontos, reverse=True)


# ---------- posts ----------
def link_site(busca=None, meio="post", campanha=""):
    q = {}
    if busca:
        q["q"] = busca
    q.update({"utm_source": "instagram", "utm_medium": meio, "utm_campaign": campanha})
    return f"{SITE}/busca.html?" + urllib.parse.urlencode(q, quote_via=urllib.parse.quote)


def montar_carrossel(itens, cfg, dia, evitar_ids=()):
    e = estrategia(cfg); tema = tema_do_dia(cfg, dia)
    if tema["id"] == "educativo":
        return None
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


def montar_reels(itens, cfg, dia, evitar_ids=(), evitar_termos=(), tema=None):
    """"Procurei X até R$ Y nas 4 lojas e achei isso": a busca é a mesma que a pessoa faz no site."""
    e = estrategia(cfg); tema = tema or tema_do_dia(cfg, dia, apoio=True)
    ok = [it for it in itens if elegivel(it, e)]
    termos = [t for t in tema["termos"] if t not in evitar_termos] or tema["termos"]
    ini = dia.toordinal() % len(termos)
    for termo in termos[ini:] + termos[:ini]:
        opcoes = []
        for cap in _faixas(e, tema):
            res = [it for it in buscar(ok, termo, cap) if principal(it, termo) and it["p"] >= cap * e["faixa_piso"]]
            sel = _unicos(res, e["reels_itens"], evitar_ids)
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
    ini = (dia.toordinal() + 3) % len(termos)
    usados, chaves, ofertas = set(evitar_ids), set(), []
    for termo in termos[ini:] + termos[:ini]:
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
            elif tipo == "buscador":
                s["busca"] = None
            plano.append(s)
    for s in plano:
        s["link"] = link_site(s.get("busca"), "story", s["slug"])
    return plano


def educativo_do_dia(cfg, dia, conteudo):
    """Terça e sexta: alterna os educativos (2 por semana)."""
    e = estrategia(cfg)
    if campanha_ativa(cfg, dia) or e["rodizio"][DIAS[dia.weekday()]] != "educativo":
        return None
    semana = dia.isocalendar()[1]
    nome = list(conteudo)[(semana * 2 + (dia.weekday() >= 4)) % len(conteudo)]
    post = conteudo[nome]
    return {"tipo": "educativo", "slug": f"edu{dia:%Y%m%d}", "nome": nome, "slides": post["slides"],
            "gancho": post["gancho"], "chamada": post.get("chamada"), "hashtags": post.get("hashtags", []), "busca": None,
            "tema": tema_do_dia(cfg, dia)}


# ---------- textos ----------
def hashtags(cfg, post):
    e = estrategia(cfg)
    tags = e["hashtags_fixas"] + (post.get("hashtags") or post["tema"].get("hashtags", []))[:4]
    vistas = []
    for t in tags:
        if t.lower() not in [v.lower() for v in vistas]:
            vistas.append(t)
    return " ".join(vistas[:7])


def titulo_curto(t, n=48):
    t = re.sub(r"\s+", " ", t or "").strip()
    if len(t) <= n:
        return t
    return t[:n].rsplit(" ", 1)[0].rstrip(" -–,/") + "…"


def _linha(i, it):
    return f"{i}. {titulo_curto(it['t'])} – {brl(it['p'])}" + (f" ({it['d']}% OFF)" if it.get("d") else "")


def legenda(cfg, post):
    e = estrategia(cfg)
    if post["tipo"] == "educativo":
        linhas = [post["gancho"], "", post.get("chamada") or e["chamada_educativo"], "", e["chamada_bio"], "", hashtags(cfg, post)]
        return "\n".join(linhas)
    if post["tipo"] == "reels":
        gancho = f"{post['titulo']} 👇"
    else:
        gancho = post["tema"].get("gancho", "Separei {n} achados de {frase} até R$ {teto} 👇").format(
            n=len(post["itens"]), frase=post["tema"].get("frase", ""), teto=post["teto"])
    linhas = [gancho, ""] + [_linha(i, it) for i, it in enumerate(post["itens"], 1)]
    linhas += ["", e["chamada_comentario"], e["chamada_bio"], "", e["aviso"], "", hashtags(cfg, post)]
    return "\n".join(linhas)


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


def registro(post, links=None):
    """O que vai para data/posts_ig.json (o robô do direct lê daqui)."""
    links = links or {}
    return {"tipo": post["tipo"], "slug": post["slug"], "tema": post["tema"].get("id"),
            "ofertas": [{"id": it["i"], "titulo": it["t"][:70], "preco": it["p"], "loja": it["l"],
                         "link": links.get(it["i"], it["u"])} for it in post.get("itens", [])],
            "link_busca": link_site(post.get("busca"), "direct", post["slug"])}
