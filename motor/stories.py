"""Stories do @vydescontos. A API do Instagram publica story, mas não coloca figurinha de link nem enquete. Então:
- horários de config "stories_automaticos" (9h e 13h): a arte diz "compare no link da bio" e é publicada sozinha pela API;
- os outros (21h): a arte + o link vão para o SEU Telegram e você posta com a figurinha de link.
python motor/stories.py            -> prepara os stories do horário (automáticos: artes em docs/stories/, antes do push)
python motor/stories.py publicar   -> publica os automáticos pendentes (DEPOIS do push: a imagem precisa estar pública)
python motor/stories.py pedidos    -> lê "busca air fryer até 300" no Telegram e devolve a arte com o link
O plano do dia fica em data/stories.json (assim os horários não repetem produto)."""
import json, os, re, shutil, subprocess, sys, tempfile, time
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
    if s["tipo"] == "pedido":
        return "Story de pedido: sem figurinha (as pessoas mandam COMPARA + produto no direct)."
    return f"Figurinha de LINK:\n{s['link']}"


def automatico(cfg, hora):
    return hora in insta.estrategia(cfg).get("stories_automaticos", [])


def arte(s, cfg, dia, itens, pasta, auto=False):
    """auto=True: story publicado pela API, sem figurinha de link (a arte manda para o link da bio)."""
    import artes, ig_post
    os.makedirs(pasta, exist_ok=True)
    arq = os.path.join(pasta, f"{s['hora']}h-{s['slug'][-1]}-{s['tipo']}.jpg")
    if s["tipo"] == "oferta":
        artes.story_oferta(s, insta.tema_do_dia(cfg, dia, apoio=True).get("nome", ""), arq, auto)
    elif s["tipo"] == "enquete":
        artes.story_enquete(arq)
    elif s["tipo"] == "pedido":
        artes.story_pedido(arq)
    else:
        artes.chamada_buscador(arq, *ig_post.exemplo_busca(itens), vertical=True,
                               seta=artes.SETA_BIO if auto else "Toque no link ↓")
    return arq


entender = insta.entender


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


def _telegram_ok():
    return bool(os.environ.get("TELEGRAM_TOKEN") and os.environ.get("TELEGRAM_MEU_CHAT"))


def enviar_horario(cfg, agora):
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
        print("Stories das", slot, "h já enviados."); _salvar(st); return
    do_slot = [s for s in st["plano"] if s["hora"] == slot]
    if automatico(cfg, slot) and os.environ.get("IG_TOKEN"):
        # publicação pela API: a arte vai para docs/stories (pública depois do push) e "publicar" posta
        pasta = f"docs/stories/{dia}"
        st["pendentes"] = [{"arq": arte(s, cfg, agora.date(), itens, pasta, auto=True).replace("\\", "/"),
                            "slot": slot, "slug": s["slug"], "legenda": legenda(s)} for s in do_slot]
        if os.path.isdir("docs/stories"):
            for d in os.listdir("docs/stories"):
                if d < (agora.date() - timedelta(days=2)).isoformat():
                    shutil.rmtree(f"docs/stories/{d}", ignore_errors=True)
        print(f"Stories das {slot}h prontos para publicar sozinhos: {len(do_slot)}")
    elif _telegram_ok():
        import telegram
        pasta = tempfile.mkdtemp(prefix="stories")
        for k, s in enumerate(do_slot, 1):
            arq = arte(s, cfg, agora.date(), itens, pasta)
            telegram.foto_para_mim(arq, f"📲 Story das {slot}h ({k}/{len(do_slot)})\n\n{legenda(s)}")
        print(f"Stories das {slot}h enviados no Telegram: {len(do_slot)}")
    else:
        # aparece como aviso amarelo na execução do GitHub
        print(f"::warning::Stories das {slot}h NÃO enviados: falta o Secret TELEGRAM_MEU_CHAT (ou TELEGRAM_TOKEN).")
        _salvar(st); return
    st["enviados"].append(slot); _salvar(st)


def _esperar_publica(url, tentativas=18):
    import urllib.request
    for _ in range(tentativas):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=20) as r:
                if r.status == 200:
                    return True
        except Exception:
            pass
        time.sleep(10)
    return False


def publicar():
    """Publica pela API os stories automáticos preparados por enviar_horario (roda depois do push)."""
    st = _estado(); pend = st.get("pendentes") or []
    if not pend or not os.environ.get("IG_TOKEN"):
        return
    import ig, social
    falhas = []
    for p in pend:
        url = social.url_publica(p["arq"])
        try:
            if not _esperar_publica(url):
                raise RuntimeError("a arte não ficou pública a tempo")
            c = ig.post(f"{ig.conta()}/media", media_type="STORIES", image_url=url)["id"]
            social._aguardar(c)
            mid = ig.post(f"{ig.conta()}/media_publish", creation_id=c)["id"]
            st.setdefault("publicados", {})[p["slug"]] = mid
            print("Story publicado:", p["slug"], mid)
        except Exception as e:
            print("::warning::Story não publicado:", p["slug"], str(e)[:300])
            falhas.append(p)
    st["publicados"] = dict(sorted(st.get("publicados", {}).items())[-60:])
    st["pendentes"] = []; _salvar(st)
    if falhas and _telegram_ok():  # plano B: a Djeh posta à mão
        import telegram
        for p in falhas:
            if os.path.exists(p["arq"]):
                telegram.foto_para_mim(p["arq"], f"⚠️ Não consegui publicar sozinho o story das {p['slot']}h. Posta você?\n\n{p['legenda']}")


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
    elif "publicar" in sys.argv:
        publicar()
    else:
        enviar_horario(json.load(open("config.json", encoding="utf-8")), datetime.now(BRT))
