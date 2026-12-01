"""Publica ofertas no canal do Telegram pelo robô oficial (Bot API)."""
import html, json, os, urllib.parse, urllib.request

def _brl(v):
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

def legenda(o, aviso):
    t = html.escape(o["titulo"][:120])
    linhas = [f"🔥 <b>{t}</b>", ""]
    if o.get("desconto"):
        linhas.append(f"💸 <b>{o['desconto']}% OFF</b>")
    linhas.append(f"💰 Por <b>{_brl(o['preco'])}</b>")
    if o.get("nota"):
        linhas.append(f"⭐ {o['nota']:.1f}" + (f" · {o['vendas']}+ vendidos" if o.get("vendas") else ""))
    linhas += ["", f"🛒 <a href=\"{o.get('links',{}).get('telegram', o['link'])}\">Comprar na {o['loja']}</a>", "", f"<i>{html.escape(aviso)}</i>"]
    return "\n".join(linhas)

def publicar(o, aviso):
    token = os.environ["TELEGRAM_TOKEN"]; canal = os.environ["TELEGRAM_CANAL"]
    dados = urllib.parse.urlencode({
        "chat_id": canal, "photo": o["imagem"], "caption": legenda(o, aviso), "parse_mode": "HTML",
    }).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendPhoto", data=dados)
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.load(r)
    if not res.get("ok"):
        raise RuntimeError(res)


def resumo_para_mim(ofertas, campanha=None):
    """Manda para o SEU Telegram as ofertas já em texto de WhatsApp, prontas para copiar e colar."""
    token = os.environ.get("TELEGRAM_TOKEN"); chat = os.environ.get("TELEGRAM_MEU_CHAT")
    if not (token and chat and ofertas):
        return
    partes = []
    for o in ofertas:
        linha = [f"*{o['titulo'][:90]}*"]
        if o.get("desconto"):
            linha.append(f"🔥 {o['desconto']}% OFF")
        linha.append(f"💰 {_brl(o['preco'])}")
        linha.append(f"👉 {o.get('links',{}).get('whatsapp', o['link'])}")
        partes.append("\n".join(linha))
    topo = f"📲 Ofertas para o WhatsApp/stories" + (f" · {campanha}" if campanha else "") + "\n(copie cada bloco)\n\n"
    texto = topo + "\n\n———\n\n".join(partes)
    dados = urllib.parse.urlencode({"chat_id": chat, "text": texto[:4000], "disable_web_page_preview": "true"}).encode()
    urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=dados), timeout=30)


def _api(metodo, campos=None, arquivo=None):
    token = os.environ["TELEGRAM_TOKEN"]
    url = f"https://api.telegram.org/bot{token}/{metodo}"
    if arquivo:  # multipart: manda a arte do computador/runner, sem precisar estar pública
        limite = "----vydescontos" + os.urandom(8).hex(); corpo = b""
        for k, v in (campos or {}).items():
            corpo += f"--{limite}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()
        corpo += (f"--{limite}\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"{os.path.basename(arquivo)}\"\r\n"
                  "Content-Type: image/jpeg\r\n\r\n").encode() + open(arquivo, "rb").read() + f"\r\n--{limite}--\r\n".encode()
        req = urllib.request.Request(url, data=corpo, headers={"Content-Type": f"multipart/form-data; boundary={limite}"})
    else:
        req = urllib.request.Request(url, data=urllib.parse.urlencode(campos or {}).encode())
    with urllib.request.urlopen(req, timeout=60) as r:
        res = json.load(r)
    if not res.get("ok"):
        raise RuntimeError(res)
    return res.get("result")


def foto_para_mim(arquivo, legenda):
    """Manda uma arte (story) para o SEU Telegram, com o link na legenda."""
    return _api("sendPhoto", {"chat_id": os.environ["TELEGRAM_MEU_CHAT"], "caption": legenda[:1000]}, arquivo)


def mensagem_para_mim(texto):
    return _api("sendMessage", {"chat_id": os.environ["TELEGRAM_MEU_CHAT"], "text": texto[:4000], "disable_web_page_preview": "true"})


def atualizacoes(offset=None):
    """Mensagens novas mandadas ao robô (para os pedidos 'busca ...')."""
    campos = {"timeout": 0, "allowed_updates": json.dumps(["message"])}
    if offset:
        campos["offset"] = offset
    return _api("getUpdates", campos) or []
