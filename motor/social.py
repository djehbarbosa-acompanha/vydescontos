"""Publica no Instagram (Reels das 12h + carrossel/educativo das 19h) e no Pinterest. Estratégia em insta.py.
Roda DEPOIS do push, porque artes e vídeos precisam estar públicos no GitHub."""
import json, os, sys, time, urllib.request
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(__file__))
import ig

BRT = timezone(timedelta(hours=-3))

def _brl(v):
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

def url_publica(caminho):
    return f"https://raw.githubusercontent.com/{os.environ['GITHUB_REPOSITORY']}/main/{caminho}"

def pinterest(rodada, cfg):
    token, board = os.environ.get("PINTEREST_TOKEN"), os.environ.get("PINTEREST_BOARD")
    if not (token and board):
        return
    for o in rodada["ofertas"]:
        try:
            req = urllib.request.Request("https://api.pinterest.com/v5/pins", method="POST",
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                data=json.dumps({"board_id": board, "title": o["titulo"][:95], "link": o["links"]["pinterest"],
                    "description": f"{o['titulo'][:300]} por {_brl(o['preco'])}. {cfg['aviso_afiliado']}",
                    "media_source": {"source_type": "image_url", "url": url_publica(o["card"])}}).encode())
            urllib.request.urlopen(req, timeout=60).read()
            print("Pin criado:", o["titulo"][:50])
        except Exception as e:
            print("Erro Pinterest", e)

def _aguardar(container):
    for _ in range(40):
        st = ig.get(container, fields="status_code").get("status_code")
        if st == "FINISHED": return
        if st in ("ERROR", "EXPIRED"): raise RuntimeError("container " + st)
        time.sleep(10)
    raise RuntimeError("tempo esgotado processando mídia")


def _pacote(arq, data):
    if not os.path.exists(arq):
        return None
    p = json.load(open(arq, encoding="utf-8"))
    return p if p.get("data_post") == data else None


def _rastrear(reg):
    """Links da Shopee com subId do Instagram e do post (para saber qual post trouxe a venda)."""
    if not os.environ.get("SHOPEE_APP_ID"):
        return
    import shopee
    for o in reg.get("ofertas", []):
        if o.get("loja") == "Shopee":
            o["link"] = shopee.link_rastreado(o["link"], "instagram", reg["slug"])


def reels(cfg, hist, agora):
    """Reels das 12h: pacote gerado por reels.py (vídeo já público em docs/reels)."""
    data = agora.date().isoformat()
    reg = _pacote("data/reels_post.json", data)
    if hist.get("ultimo_reels") == data or not reg or not os.path.exists(reg["video"]):
        return
    try:
        _rastrear(reg)
        c = ig.post(f"{ig.conta()}/media", media_type="REELS", video_url=url_publica(reg["video"]), share_to_feed="true",
                    caption=reg["legenda"])["id"]
        _aguardar(c)
        mid = ig.post(f"{ig.conta()}/media_publish", creation_id=c)["id"]
        ig.registrar(mid, reg)
        hist["ultimo_reels"] = data
        print("Instagram: Reels publicado", mid, reg["slug"])
    except Exception as e:
        print("Erro Reels", e)


def carrossel(cfg, hist, agora):
    """Feed das 19h: carrossel temático ou educativo (terça e sexta), pacote gerado por ig_post.py."""
    data = agora.date().isoformat()
    reg = _pacote("data/carrossel_post.json", data)
    if hist.get("ultimo_instagram") == data or not reg:
        return
    try:
        _rastrear(reg)
        filhos = [ig.post(f"{ig.conta()}/media", image_url=url_publica(c), is_carousel_item="true")["id"] for c in reg["slides"][:10]]
        c = ig.post(f"{ig.conta()}/media", media_type="CAROUSEL", children=",".join(filhos), caption=reg["legenda"])["id"]
        _aguardar(c)
        mid = ig.post(f"{ig.conta()}/media_publish", creation_id=c)["id"]
        ig.registrar(mid, reg)
        hist["ultimo_instagram"] = data
        print("Instagram:", reg["tipo"], "publicado com", len(filhos), "artes", reg["slug"])
    except Exception as e:
        print("Erro carrossel", e)


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    cfg = json.load(open("config.json", encoding="utf-8"))
    rodada = json.load(open("data/rodada.json", encoding="utf-8"))
    hist = json.load(open("data/historico.json"))
    pinterest(rodada, cfg)
    if os.environ.get("IG_TOKEN"):
        agora = datetime.now(BRT)
        reels(cfg, hist, agora)
        carrossel(cfg, hist, agora)
        json.dump(hist, open("data/historico.json", "w"), ensure_ascii=False, indent=1)
