"""Stories do @vydescontos. A API do Instagram não coloca figurinha de link nem enquete,
então o motor gera a arte e manda para o SEU Telegram com o link pronto; você posta pelo celular.
python motor/stories.py            -> manda os stories do horário (9h, 13h, 21h: config "stories")
python motor/stories.py pedidos    -> lê "busca air fryer até 300" no Telegram e devolve a arte com o link
O plano do dia fica em data/stories.json (assim os horários não repetem produto)."""
import json, os, re, subprocess, sys, tempfile
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(__file__))
import insta

BRT = timezone(timedelta(hours=-3))
ARQ = "data/stories.json"


def _estado():
    return json.load(open(ARQ, encoding="utf-8")) if os.path.exists(ARQ) else {}


def _salvar(st):
    json.dump(st, open(ARQ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def _limpo(it):
    return {k: v for k, v in it.items() if not k.startswith("_")}


def ids_recentes(dias=14):
    limite = (datetime.now(BRT).date() - timedelta(days=dias)).isoformat()
    return {i for d, ids in _estado().get("historico", {}).items() if d >= limite for i in ids}


def planejar(cfg, dia, itens, evitar_ids=(), termo_reels=None):
    plano = insta.montar_stories(itens, cfg, dia, set(evitar_ids) | ids_recentes(), termo_reels)
    for s in plano:
        if s.get("item"):
            s["item"] = _limpo(s["item"])
    return plano


def legenda(s):
    if s["tipo"] == "enquete":
        return "Story de enquete: use a figurinha de PERGUNTAS (\"O que você quer que eu procure?\"). Sem link."
    return f"Figurinha de LINK:\n{s['link']}"


def arte(s, cfg, dia, itens, pasta):
    import artes, ig_post
    os.makedirs(pasta, exist_ok=True)
    arq = os.path.join(pasta, f"{s['hora']}h-{s['slug'][-1]}-{s['tipo']}.jpg")
    if s["tipo"] == "oferta":
        artes.story_oferta(s, insta.tema_do_dia(cfg, dia, apoio=True).get("nome", ""), arq)
    elif s["tipo"] == "enquete":
        artes.story_enquete(arq)
    else:
        artes.chamada_buscador(arq, *ig_post.exemplo_busca(itens), vertical=True)
    return arq


def entender(pedido):
    """'air fryer até 300' -> ('air fryer', 300)"""
    m = re.search(r"^(.*?)\s*(?:at[eé]|abaixo de|menos de|max(?:imo)?)\s*(?:r\$\s*)?([\d.,]+)", pedido, re.I)
    if not m:
        return pedido.strip(), None
    return m.group(1).strip(), float(m.group(2).replace(".", "").replace(",", "."))


def resposta(pedido, itens, pasta):
    """A resposta da enquete vira story com o link da busca. Devolve (arte ou None, texto)."""
    import artes
    termo, teto = entender(pedido)
    link = insta.link_site(pedido, "story", "resposta" + datetime.now(BRT).strftime("%Y%m%d%H%M"))
    res = [it for it in insta.buscar(itens, termo, teto) if insta.principal(it, termo)] or insta.buscar(itens, termo, teto)
    res = [it for it in res if it.get("p")]
    if not res:
        return None, f"Não achei “{pedido}” no catálogo de hoje. Mesmo assim o link abre a busca ao vivo:\n{link}"
    os.makedirs(pasta, exist_ok=True)
    arq = os.path.join(pasta, "resposta-" + re.sub(r"[^a-z0-9]+", "-", insta.norm(pedido)).strip("-")[:40] + ".jpg")
    titulo = f"{termo} até R$ {teto:.0f}" if teto else termo
    artes.story_resposta(titulo, res[:4], len(insta.buscar(itens, termo, teto)), arq)
    return arq, f"Figurinha de LINK:\n{link}"


def _slot(cfg, hora):
    slots = sorted(insta.estrategia(cfg)["stories"])
    passados = [s for s in slots if int(s) <= hora]
    return passados[-1] if passados else None


def enviar_horario(cfg, agora):
    import telegram
    dia = agora.date().isoformat(); st = _estado()
    slot = _slot(cfg, agora.hour)
    if not slot:
        return
    itens = insta.carregar_catalogo()
    if st.get("data") != dia:
        ids = set()
        for arq in ("data/reels_post.json", "data/carrossel_post.json"):
            if os.path.exists(arq):
                p = json.load(open(arq, encoding="utf-8"))
                if p.get("data_post") == dia:
                    ids |= {o["id"] for o in p.get("ofertas", [])}
        termo = None
        if os.path.exists("data/reels_post.json"):
            termo = json.load(open("data/reels_post.json", encoding="utf-8")).get("termo")
        st.update({"data": dia, "plano": planejar(cfg, agora.date(), itens, ids, termo), "enviados": []})
        hist = st.setdefault("historico", {})
        hist[dia] = [s["item"]["i"] for s in st["plano"] if s.get("item")]
        st["historico"] = dict(sorted(hist.items())[-20:])
    if slot in st["enviados"]:
        print("Stories das", slot, "h já enviados."); return
    pasta = tempfile.mkdtemp(prefix="stories")
    do_slot = [s for s in st["plano"] if s["hora"] == slot]
    for k, s in enumerate(do_slot, 1):
        arq = arte(s, cfg, agora.date(), itens, pasta)
        telegram.foto_para_mim(arq, f"📲 Story das {slot}h ({k}/{len(do_slot)})\n\n{legenda(s)}")
    st["enviados"].append(slot); _salvar(st)
    print(f"Stories das {slot}h enviados: {len(do_slot)}")


def _instalar_fontes():
    if sys.platform.startswith("linux") and not os.path.exists("/usr/share/fonts/opentype/inter"):
        subprocess.run("sudo apt-get install -y -qq fonts-inter fonts-jetbrains-mono >/dev/null 2>&1 || "
                       "(sudo apt-get update -qq && sudo apt-get install -y -qq fonts-inter fonts-jetbrains-mono) >/dev/null 2>&1",
                       shell=True)


def pedidos():
    """Mensagens 'busca X até Y' mandadas ao robô do Telegram viram story com o link da busca."""
    import telegram
    meu = str(os.environ.get("TELEGRAM_MEU_CHAT", ""))
    if not (os.environ.get("TELEGRAM_TOKEN") and meu):
        return
    st = _estado()
    try:
        ups = telegram.atualizacoes(st.get("offset"))
    except Exception as e:
        print("Telegram: não deu para ler mensagens", e); return
    novos = []
    for u in ups:
        st["offset"] = u["update_id"] + 1
        msg = u.get("message") or {}
        txt = (msg.get("text") or "").strip()
        if str(msg.get("chat", {}).get("id")) == meu and re.match(r"^/?busca\b", txt, re.I):
            novos.append(re.sub(r"^/?busca\s*", "", txt, flags=re.I).strip())
    if novos:
        _instalar_fontes()
        itens = insta.carregar_catalogo(); pasta = tempfile.mkdtemp(prefix="pedido")
        for pedido in novos:
            if not pedido:
                telegram.mensagem_para_mim("Escreva assim: busca air fryer até 300"); continue
            arq, txt = resposta(pedido, itens, pasta)
            if arq:
                telegram.foto_para_mim(arq, f"📲 Story “{pedido}”\n\n{txt}")
            else:
                telegram.mensagem_para_mim(txt)
            print("Pedido respondido:", pedido)
    if ups:
        _salvar(st)


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if "pedidos" in sys.argv:
        pedidos()
    else:
        cfg = json.load(open("config.json", encoding="utf-8"))
        if os.environ.get("TELEGRAM_TOKEN") and os.environ.get("TELEGRAM_MEU_CHAT"):
            enviar_horario(cfg, datetime.now(BRT))
        else:
            print("Sem TELEGRAM_TOKEN/TELEGRAM_MEU_CHAT: nada a enviar.")
