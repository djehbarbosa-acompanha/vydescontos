"""Prepara o post de feed das 19h (educativo, comparação, preço caiu ou carrossel temático) ANTES do push:
gera as artes em docs/ig/AAAA-MM-DD/ e o pacote data/carrossel_post.json, que social.py publica.
python motor/ig_post.py [--forcar]"""
import json, os, shutil, sys
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(__file__))
import artes, insta, reels

BRT = timezone(timedelta(hours=-3))
PACOTE = "data/carrossel_post.json"


def exemplo_busca(itens_cat):
    """Busca de exemplo para a arte do buscador: resultados reais do catálogo de hoje."""
    for consulta in ["fone bluetooth até 100", "air fryer até 300", "perfume até 150", "tênis até 150"]:
        termo, teto = consulta.rsplit(" até ", 1)
        res = [it for it in insta.buscar(itens_cat, termo, float(teto)) if insta.principal(it, termo)]
        if len(res) >= 3:
            return consulta, res[:4], len(insta.buscar(itens_cat, termo, float(teto)))
    return "fone bluetooth", [], None


def slides_carrossel(post, pasta, itens_cat):
    n = len(post["itens"]) + 2; arqs = []
    p = os.path.join(pasta, "01-capa.jpg"); artes.capa(post, p); arqs.append(p)
    for k, it in enumerate(post["itens"], 2):
        p = os.path.join(pasta, f"{k:02d}-produto.jpg"); artes.produto(it, k, n, p); arqs.append(p)
    p = os.path.join(pasta, f"{n:02d}-buscador.jpg"); artes.chamada_buscador(p, *exemplo_busca(itens_cat), i=n, n=n); arqs.append(p)
    return arqs


def slides_comparacao(post, pasta, itens_cat):
    n = len(post["itens"]) + 2; arqs = []
    p = os.path.join(pasta, "01-capa.jpg"); artes.capa_comparacao(post, p); arqs.append(p)
    for k, it in enumerate(post["itens"], 2):
        p = os.path.join(pasta, f"{k:02d}-opcao.jpg")
        artes.produto(it, k, n, p, selo=it.get("_rot", it["l"]).upper()); arqs.append(p)
    res = [it for it in insta.buscar(itens_cat, post["termo"]) if insta.principal(it, post["termo"]) and it.get("p")]
    exemplo = (post["termo"], res[:4], len(insta.buscar(itens_cat, post["termo"]))) if len(res) >= 3 else exemplo_busca(itens_cat)
    p = os.path.join(pasta, f"{n:02d}-buscador.jpg"); artes.chamada_buscador(p, *exemplo, i=n, n=n); arqs.append(p)
    return arqs


def slides_preco_caiu(post, pasta, itens_cat):
    n = len(post["itens"]) + 2; arqs = []
    p = os.path.join(pasta, "01-capa.jpg"); artes.capa(post, p); arqs.append(p)
    for k, it in enumerate(post["itens"], 2):
        p = os.path.join(pasta, f"{k:02d}-produto.jpg")
        artes.produto(it, k, n, p, selo=f"MENOR PREÇO EM {it['h']} DIAS", nota=f"Chegou a {insta.brl(it['x'])} no período")
        arqs.append(p)
    p = os.path.join(pasta, f"{n:02d}-buscador.jpg"); artes.chamada_buscador(p, *exemplo_busca(itens_cat), i=n, n=n); arqs.append(p)
    return arqs


def slides_educativo(post, pasta, itens_cat):
    n = len(post["slides"]) + 1; arqs = []
    for k, sl in enumerate(post["slides"], 1):
        p = os.path.join(pasta, f"{k:02d}.jpg"); artes.educativo(sl, k, n, p); arqs.append(p)
    p = os.path.join(pasta, f"{n:02d}-buscador.jpg"); artes.chamada_buscador(p, *exemplo_busca(itens_cat), i=n, n=n); arqs.append(p)
    return arqs


def preparar(cfg, dia, pasta=None):
    itens = insta.carregar_catalogo()
    ids, termos = reels.recentes(insta.estrategia(cfg).get("dias_sem_repetir", 14))
    if os.path.exists(reels.POST):  # não repete no carrossel o que saiu no Reels de hoje
        r = json.load(open(reels.POST, encoding="utf-8"))
        if r.get("data_post") == dia.isoformat():
            ids |= {o["id"] for o in r.get("ofertas", [])}
    pasta = pasta or f"docs/ig/{dia.isoformat()}"
    shutil.rmtree(pasta, ignore_errors=True); os.makedirs(pasta, exist_ok=True)
    conteudo = json.load(open("motor/educativos.json", encoding="utf-8"))
    post = insta.educativo_do_dia(cfg, dia, conteudo)
    if post:
        slides = slides_educativo(post, pasta, itens)
    else:
        formato = insta.formato_do_dia(cfg, dia); post = None
        if formato == "comparacao":
            post = insta.montar_comparacao(itens, cfg, dia, termos)
        elif formato == "preco_caiu":
            post = insta.montar_preco_caiu(itens, cfg, dia, ids)
        if formato in ("comparacao", "preco_caiu") and not post:
            print(f"{formato}: sem produtos suficientes hoje; vai o carrossel do tema de apoio.")
        post = post or insta.montar_carrossel(itens, cfg, dia, ids)
        if not post:
            print("Carrossel: poucas ofertas na faixa de preço hoje."); return None
        post["data"] = dia.strftime("%d/%m")
        fazer = {"comparacao": slides_comparacao, "preco_caiu": slides_preco_caiu}.get(post["tipo"], slides_carrossel)
        slides = fazer(post, pasta, itens)
    reg = insta.registro(post)
    reg.update({"data_post": dia.isoformat(), "legenda": insta.legenda(cfg, post), "slides": [s.replace("\\", "/") for s in slides],
                "nome": post.get("nome")})
    return reg


def limpar(dia):
    if os.path.isdir("docs/ig"):
        for d in os.listdir("docs/ig"):
            if d < (dia - timedelta(days=3)).isoformat():
                shutil.rmtree(f"docs/ig/{d}", ignore_errors=True)


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    cfg = json.load(open("config.json", encoding="utf-8")); hist = json.load(open("data/historico.json"))
    agora = datetime.now(BRT); dia = agora.date()
    ja = os.path.exists(PACOTE) and json.load(open(PACOTE, encoding="utf-8")).get("data_post") == dia.isoformat()
    if "--forcar" not in sys.argv and (agora.hour < insta.estrategia(cfg)["horarios"]["carrossel"]
                                       or hist.get("ultimo_instagram") == dia.isoformat() or ja):
        sys.exit(0)
    reg = preparar(cfg, dia)
    if reg:
        json.dump(reg, open(PACOTE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("Post de feed pronto:", reg["tipo"], reg["slug"], len(reg["slides"]), "artes")
    limpar(dia)
