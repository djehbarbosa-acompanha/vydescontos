"""Robô 'Comenta LINK': lê os comentários dos posts do motor e manda os links no direct
(resposta privada oficial da Meta) + uma resposta curta no comentário. Roda a cada 15 min.
"COMPARA air fryer" (no comentário ou no direct) recebe o mais barato bem avaliado de cada loja + link da busca."""
import json, os, random, sys
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(__file__))
import ig, insta

def _brl(v):
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

def _gatilho(txt, palavras):
    t = (txt or "").lower()
    return any(p in t for p in palavras)

def mensagem(post, cfg):
    """Links dos produtos do post + link de busca do tema (insta.mensagem_direct)."""
    return insta.mensagem_direct(post, cfg)

_CATALOGO = []


def _catalogo():
    if not _CATALOGO:
        _CATALOGO.extend(insta.carregar_catalogo())
    return _CATALOGO


def directs(cfg, feitos):
    """Mensagens no direct começando com COMPARA. Precisa da permissão de mensagens do Instagram no app da Meta;
    sem ela, só avisa no log e segue (o "COMPARA" nos comentários continua funcionando)."""
    dados = None
    for caminho in (f"{ig.conta()}/conversations", "me/conversations"):
        try:
            dados = ig.get(caminho, platform="instagram", fields="messages.limit(5){id,message,from,created_time}", limit=20)
            break
        except Exception as e:
            erro = str(e)[:200]
    if dados is None:
        print("Direct: não deu para ler as conversas (permissão de mensagens?):", erro); return 0
    eu = str(ig.conta())
    limite = datetime.now(timezone.utc) - timedelta(hours=23)  # a Meta só deixa responder em até 24h
    n = 0
    for conv in dados.get("data", []):
        for m in conv.get("messages", {}).get("data", []):
            de = (m.get("from") or {}).get("id")
            pedido = insta.pedido_compara(m.get("message"))
            chave = "dm:" + m["id"]
            if not pedido or chave in feitos or not de or de == eu:
                continue
            try:
                quando = datetime.strptime(m["created_time"], "%Y-%m-%dT%H:%M:%S%z")
            except Exception:
                quando = datetime.now(timezone.utc)
            if quando < limite:
                feitos[chave] = "antigo"; continue
            try:
                ig.post_json(f"{ig.conta()}/messages", {"recipient": {"id": de},
                                                         "message": {"text": insta.resposta_compara(_catalogo(), pedido, cfg)}})
                feitos[chave] = datetime.now(timezone.utc).isoformat(); n += 1
                print("Direct COMPARA respondido:", pedido)
            except Exception as e:
                print("Erro respondendo direct", e); feitos[chave] = "erro"
    return n


def rodar():
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if not os.environ.get("IG_TOKEN") or not os.path.exists(ig.POSTS):
        print("Sem token ou sem posts ainda."); return
    cfg = json.load(open("config.json", encoding="utf-8"))
    posts = json.load(open(ig.POSTS, encoding="utf-8"))
    ARQ = "data/comentarios.json"
    feitos = json.load(open(ARQ)) if os.path.exists(ARQ) else {}
    eu = ig.get(ig.conta(), fields="id,username")
    limite = datetime.now(timezone.utc) - timedelta(days=6)
    enviados = 0
    for mid, post in posts.items():
        if datetime.fromisoformat(post["data"]) < limite:
            continue
        try:
            coms = ig.get(f"{mid}/comments", fields="id,text,username,timestamp", limit=50).get("data", [])
        except Exception as e:
            print("Erro lendo comentários", mid, e); continue
        for c in coms:
            if c["id"] in feitos or c.get("username") == eu.get("username"):
                continue
            pedido = insta.pedido_compara(c.get("text"))
            if not pedido and not _gatilho(c.get("text"), cfg["palavras_gatilho"]):
                continue
            try:
                texto = insta.resposta_compara(_catalogo(), pedido, cfg) if pedido else mensagem(post, cfg)
                corpo = {"recipient": {"comment_id": c["id"]}, "message": {"text": texto}}
                try:
                    ig.post_json(f"{ig.conta()}/messages", corpo)
                except Exception as e1:
                    # token do login unificado/Facebook: a resposta privada pode exigir o endpoint "me"
                    print("Tentando endpoint alternativo de direct:", str(e1)[:120])
                    ig.post_json("me/messages", corpo)
                try:
                    ig.post(f"{c['id']}/replies", message=random.choice(cfg["resposta_publica"]))
                except Exception as e:
                    print("Resposta pública falhou", e)
                feitos[c["id"]] = datetime.now(timezone.utc).isoformat(); enviados += 1
                print("Direct enviado para", c.get("username"))
            except Exception as e:
                print("Erro direct", c.get("username"), e)
                feitos[c["id"]] = "erro"
    try:
        enviados += directs(cfg, feitos)
    except Exception as e:
        print("Direct: erro", e)
    feitos = dict(list(feitos.items())[-2000:])
    json.dump(feitos, open(ARQ, "w"), indent=0)
    print("Directs enviados nesta rodada:", enviados)

if __name__ == "__main__":
    rodar()
