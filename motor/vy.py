"""Vy, a assistente virtual (IA) do Vydescontos, narrando o Reels das 12h. Vídeo do avatar pelo HeyGen (API v3).

A Vy aparece numa bolha redonda no canto do Reels de sempre (reels.py) e fala o roteiro. Regras:
- Ela se apresenta como IA (texto na tela + legenda). Nunca diz que comprou ou usou o produto (sem depoimento).
- Só fala preço, nota e loja que estão no catálogo de hoje.
- Sem HEYGEN_API_KEY, com erro ou sem avatar criado: o Reels sai como antes, sem a Vy.

Uso (no GitHub Actions, workflow "Vy (HeyGen)", ou local com a chave exportada):
  python motor/vy.py criar     -> cria o avatar a partir do prompt (config → instagram_estrategia.vy.prompt),
                                  salva o id em data/vy.json e a foto em docs/vy/previa.jpg
  python motor/vy.py vozes     -> lista vozes femininas em português e grava a 1ª em data/vy.json
  python motor/vy.py looks     -> cria as roupas novas da Vy (mesmo rosto) listadas em ROUPAS; fotos em docs/vy/looks/
                                  O Reels de cada dia usa uma roupa diferente (rodízio); sem looks prontos, usa a roupa de sempre.
  python motor/vy.py teste     -> monta o Reels de hoje com a Vy em docs/vy/teste.mp4 (não publica)
  python motor/vy.py roteiro   -> só mostra o roteiro de hoje (sem chave)
"""
import json, os, re, shutil, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(__file__))

API = "https://api.heygen.com"
ESTADO = "data/vy.json"
BRT = timezone(timedelta(hours=-3))
PADRAO = {
    "ativo": True,
    "dias": [0, 1, 2, 3, 4, 5, 6],          # 0 = segunda
    "velocidade": 1.05,
    "volume_jingle": 0.22,
    "bolha": {"x": 790, "y": 24, "d": 260},  # canto de cima à direita (as telas do Reels usam a esquerda e o meio)
    "recorte": {"x": 0.19, "y": 0.20, "l": 0.62},  # rosto dentro do vídeo do avatar (frações da largura/altura)
    "espera_min": 15,
}


def conf(cfg):
    c = dict(PADRAO)
    c.update((cfg.get("instagram_estrategia") or {}).get("vy") or {})
    return c


def estado():
    try:
        return json.load(open(ESTADO, encoding="utf-8"))
    except Exception:
        return {}


def _salvar_estado(e):
    json.dump(e, open(ESTADO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


# ---------------- API ----------------
def _api(metodo, caminho, corpo=None, params=None):
    chave = os.environ.get("HEYGEN_API_KEY", "").strip()
    if not chave:
        raise RuntimeError("HEYGEN_API_KEY não configurada")
    url = API + caminho
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, method=metodo, headers={"X-Api-Key": chave, "Accept": "application/json",
                                                              "Content-Type": "application/json"},
                                 data=json.dumps(corpo).encode() if corpo is not None else None)
    for tentativa in range(4):
        try:
            r = json.loads(urllib.request.urlopen(req, timeout=60).read() or b"{}")
            return r.get("data", r) if isinstance(r, dict) else r
        except urllib.error.HTTPError as e:
            texto = e.read().decode("utf-8", "ignore")[:600]
            if e.code == 429 or e.code >= 500:
                time.sleep(int(e.headers.get("Retry-After") or 5 * (tentativa + 1)))
                continue
            raise RuntimeError(f"HeyGen {e.code} em {caminho}: {texto}")
    raise RuntimeError(f"HeyGen não respondeu em {caminho}")



def _baixar(url, destino):
    os.makedirs(os.path.dirname(destino) or ".", exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "vydescontos"}), timeout=180) as r, \
            open(destino, "wb") as f:
        shutil.copyfileobj(r, f)
    return destino


# ---------------- roteiro ----------------
def _reais(v):
    """Preço do jeito que se fala: 15,90 -> "15 reais e 90"; 30,00 -> "30 reais"."""
    r, c = int(v), int(round((v - int(v)) * 100))
    if c == 100:
        r, c = r + 1, 0
    return f"{r} reais" + (f" e {c}" if c else "")


def _nota(n):
    return str(round(float(n), 1)).replace(".", " vírgula ")


def roteiro(post):
    """~13-16 s falados. Só fatos do catálogo de hoje; nada de "eu comprei/usei"."""
    itens = sorted(post["itens"], key=lambda it: it["p"])
    barato = itens[0]
    loja = {"Mercado Livre": "no Mercado Livre", "Magalu": "na Magalu", "Shopee": "na Shopee"}.get(barato["l"], f"na {barato['l']}")
    partes = [f"Procurei {post['termo']} até {post['teto']} reais nas quatro lojas.",
              f"O mais barato com nota alta saiu {_reais(barato['p'])}, {loja}"
              + (f", nota {_nota(barato['n'])}." if barato.get("n") else "."),
              f"Separei mais {len(itens) - 1} opções boas aqui." if len(itens) > 1 else "",
              "Eu sou a Vy, assistente virtual do Vydescontos.",
              "Busca o seu no link da bio!"]
    return falado(" ".join(p for p in partes if p))


def falado(texto):
    """Como a voz deve pronunciar (a tela continua escrita "Vydescontos" e "Vy"): "Videscontos" e "Vi"."""
    texto = re.sub(r"\bVydescontos\b", "Videscontos", texto, flags=re.I)
    return re.sub(r"\bVy\b", "Vi", texto)


# ---------------- setup: avatar e voz ----------------
PROMPT = ("Photorealistic vertical 9:16 half-body portrait of a fully synthetic Brazilian woman, about 28 years old, "
          "friendly and approachable, warm natural smile, shoulder-length wavy dark brown hair, light brown skin, "
          "casual modern outfit: plain white t-shirt under a teal overshirt, small silver earrings, looking straight "
          "at the camera, soft natural daylight, clean light-gray background, smartphone selfie style framing with "
          "the face in the upper third. Not resembling any real person or celebrity.")


NOME = "Vy - Vydescontos"

# Guarda-roupa da Vy: cada item vira um "look" no HeyGen, gerado a partir do rosto da Vy de sempre (avatar_id).
# Mesmo enquadramento do avatar base (selfie, rosto no terço de cima) para a bolha do Reels continuar certa.
_QUADRO = ("Same woman, same face, same red wavy hair. Vertical 9:16 selfie-video framing, half body, face in the upper third, "
           "looking straight at the camera, bright friendly smile, sharp focus. ")
ROUPAS = [
    ("natal", "Wearing a cozy red knit Christmas sweater with a subtle white snowflake pattern, small gold earrings; "
              "living room with a softly blurred decorated Christmas tree and warm lights behind her."),
    ("jeans", "Wearing a light-wash denim jacket over a plain white t-shirt, thin gold necklace; "
              "bright modern apartment with plants, natural daylight, softly blurred."),
    ("blazer", "Wearing an elegant lilac blazer over a simple black top, small pearl earrings; "
               "clean home office with a laptop and shelves softly blurred, natural light."),
    ("verao", "Wearing a light yellow linen shirt with rolled sleeves over a white tank top, hair loose; "
              "sunny balcony with plants and a blurred city view, summer daylight."),
    ("moletom", "Wearing a comfy oversized pastel pink hoodie, hair in a loose high ponytail; "
                "cozy bedroom with soft blurred fairy lights, relaxed weekend vibe."),
    ("listrada", "Wearing a navy and white striped long-sleeve top, small silver hoop earrings; "
                 "bright kitchen with shelves and plants softly blurred, morning light."),
    ("verde", "Wearing an emerald green satin blouse, gold hoop earrings; "
              "stylish living room with a ring light reflection in the eyes, warm evening light, softly blurred."),
]


def _achar(obj, chaves):
    """Primeiro valor de uma das chaves, procurando em qualquer nível do JSON (a resposta do HeyGen varia)."""
    if isinstance(obj, dict):
        for k in chaves:
            if obj.get(k):
                return obj[k]
        for v in obj.values():
            r = _achar(v, chaves)
            if r:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = _achar(v, chaves)
            if r:
                return r
    return None


def _look_existente(nome=NOME):
    """A Vy já criada antes (para não pagar de novo)."""
    try:
        r = _api("GET", "/v3/avatars/looks", params={"ownership": "private", "limit": 50})
    except Exception as ex:
        print("Vy: não consegui listar os avatares", ex)
        return None
    itens = r if isinstance(r, list) else (r.get("looks") or r.get("items") or r.get("avatar_looks") or [])
    for it in itens:
        if isinstance(it, dict) and it.get("name") == nome and it.get("id"):
            return it["id"]
    return None


def criar(cfg):
    c = conf(cfg)
    nome = c.get("nome") or NOME
    look = estado().get("avatar_id") or _look_existente(nome)
    if look:
        print("Vy: usando o avatar que já existe", look)
    else:
        r = _api("POST", "/v3/avatars", {"type": "prompt", "name": nome, "prompt": c.get("prompt") or PROMPT,
                                         "aspect_ratio": "9:16"})
        print("Avatar pedido:", json.dumps(r, ensure_ascii=False)[:600])
        look = (r.get("look_id") or (r.get("avatar_item") or {}).get("id") or (r.get("look") or {}).get("id")
                or r.get("id") or _achar(r, ["look_id", "id"]))
        if not look:
            raise RuntimeError("HeyGen não devolveu o id do avatar")
    for _ in range(60):
        info = _api("GET", f"/v3/avatars/looks/{look}")
        st = _achar(info, ["status"])
        if st not in ("processing", "pending", None):
            break
        time.sleep(10)
    print("Avatar:", st, json.dumps(info, ensure_ascii=False)[:800])
    if st != "completed":
        raise RuntimeError(f"avatar terminou como {st}")
    e = estado(); e.update({"avatar_id": look, "criado": datetime.now(BRT).isoformat(timespec="minutes"),
                            "engines": _achar(info, ["supported_api_engines"])})
    foto = _achar(info, ["preview_image_url", "image_url", "preview_url"])
    if foto:
        _baixar(foto, "docs/vy/previa.jpg"); e["previa"] = "docs/vy/previa.jpg"
    _salvar_estado(e)
    print("Vy criada. Foto em docs/vy/previa.jpg; id salvo em", ESTADO)


def vozes(cfg):
    achadas, token = [], None
    for _ in range(6):
        p = {"type": "public", "language": "pt", "gender": "female", "limit": 50}
        if token:
            p["token"] = token
        r = _api("GET", "/v3/models/audio/voices", params=p)
        lista = r if isinstance(r, list) else (r.get("voices") or r.get("items") or r.get("data") or [])
        achadas += lista
        token = r.get("next_token") if isinstance(r, dict) and r.get("has_more") else None
        if not token:
            break
    br = [v for v in achadas if "BR" in str(v.get("locale", "")).upper() or "brazil" in json.dumps(v).lower()] or achadas
    for v in br[:30]:
        print(f"{v.get('voice_id')} | {v.get('name')} | {v.get('locale')} | {v.get('tags')} | {v.get('preview_audio_url')}")
    if not br:
        raise RuntimeError("nenhuma voz em português encontrada")
    e = estado()
    if not e.get("voice_id"):
        e["voice_id"] = br[0]["voice_id"]; e["voz_nome"] = br[0].get("name")
        _salvar_estado(e)
        print("Voz escolhida:", br[0].get("name"), "(troque o voice_id em data/vy.json se preferir outra)")


# ---------------- vídeo ----------------
def looks(cfg):
    """Cria no HeyGen as roupas de ROUPAS que ainda não existem, sempre a partir do rosto da Vy base."""
    e = estado()
    base = e.get("avatar_id")
    if not base:
        sys.exit("Crie a Vy primeiro (python motor/vy.py criar).")
    feitos = e.setdefault("looks", {})
    os.makedirs("docs/vy/looks", exist_ok=True)
    pedidos = {}
    for nome, roupa in ROUPAS:
        atual = feitos.get(nome) or {}
        if atual.get("status") == "completed":
            continue
        if atual.get("status") == "processing" and atual.get("id"):  # já pedido antes: só acompanha
            pedidos[nome] = atual["id"]
            continue
        try:
            r = _api("POST", "/v3/avatars", {"type": "prompt", "name": f"Vy - {nome}", "prompt": _QUADRO + roupa,
                                             "avatar_id": base, "aspect_ratio": "9:16"})
        except RuntimeError as erro:
            if "402" in str(erro) or "insufficient_credit" in str(erro):
                print("Vy: sem créditos no HeyGen; as outras roupas ficam para depois")
                break
            raise
        look = (r.get("avatar_item") or {}).get("id") or _achar(r, ["look_id", "id"])
        print("Vy: look pedido", nome, look)
        if look:
            pedidos[nome] = look
            feitos[nome] = {"id": look, "status": "processing"}
            _salvar_estado(e)
        time.sleep(2)
    fim = time.time() + 20 * 60
    while pedidos and time.time() < fim:
        time.sleep(15)
        for nome, look in list(pedidos.items()):
            info = _api("GET", f"/v3/avatars/looks/{look}")
            st = _achar(info, ["status"])
            if st in ("processing", "pending", None):
                continue
            item = {"id": look, "status": st, "engines": _achar(info, ["supported_api_engines"])}
            foto = _achar(info, ["preview_image_url", "image_url"])
            if st == "completed" and foto:
                _baixar(foto, f"docs/vy/looks/{nome}.jpg"); item["previa"] = f"docs/vy/looks/{nome}.jpg"
            feitos[nome] = item
            print("Vy: look", nome, st, _achar(info, ["message"]) or "")
            del pedidos[nome]
            _salvar_estado(e)
    for nome, look in pedidos.items():
        feitos[nome] = {"id": look, "status": "processing"}
    _salvar_estado(e)
    print("Looks prontos:", [n for n, v in feitos.items() if v.get("status") == "completed"])


def avatar_do_dia(cfg, dia=None):
    """Roupa do dia: rodízio entre a Vy de sempre e os looks prontos (no Natal, a roupa de Natal)."""
    e, c = estado(), conf(cfg)
    dia = dia or datetime.now(BRT).date()
    prontos = {n: v["id"] for n, v in (e.get("looks") or {}).items() if v.get("status") == "completed" and v.get("id")}
    if not c.get("trocar_roupa", True) or not prontos:
        return e["avatar_id"]
    if "natal" in prontos and dia.month == 12 and dia.day in (24, 25):
        return prontos["natal"]
    ordem = [e["avatar_id"]] + [prontos[n] for n, _ in ROUPAS if n in prontos and n != "natal"]
    if "natal" in prontos and dia.month == 12:
        ordem.append(prontos["natal"])
    return ordem[dia.toordinal() % len(ordem)]


def falar(texto, cfg, destino, resolucao="720p", legenda=None, avatar=None):
    """Pede o vídeo do avatar falando o texto e baixa o mp4. Devolve o caminho.
    legenda="caminho.srt": também baixa as legendas com o tempo de cada frase (se o HeyGen mandar).
    avatar: look a usar (padrão: a Vy de sempre)."""
    c, e = conf(cfg), estado()
    corpo = {"type": "avatar", "avatar_id": avatar or e["avatar_id"], "voice_id": e["voice_id"], "script": texto,
             "title": f"Vy {datetime.now(BRT):%Y-%m-%d}", "aspect_ratio": "9:16", "resolution": resolucao,
             "voice_settings": {"speed": c["velocidade"]}}  # sem "locale": a voz já é pt-BR e o HeyGen recusa sotaque pt-BR
    if legenda:
        corpo["caption"] = {"file_format": "srt"}
    r = _api("POST", "/v3/videos", corpo)
    vid = r.get("video_id") or _achar(r, ["video_id"]) or r.get("id")
    print("Vy: vídeo pedido", vid)
    fim = time.time() + c["espera_min"] * 60
    while time.time() < fim:
        time.sleep(15)
        s = _api("GET", f"/v3/videos/{vid}")
        st = _achar(s, ["status"])
        if st == "completed":
            if legenda and _achar(s, ["subtitle_url"]):
                try:
                    _baixar(_achar(s, ["subtitle_url"]), legenda)
                except Exception as ex:
                    print("Vy: sem legenda do HeyGen", ex)
            return _baixar(_achar(s, ["video_url"]), destino)
        if st in ("failed", "cancelled"):
            raise RuntimeError(f"HeyGen {s.get('status')}: {s.get('failure_code')} {s.get('failure_message')}")
    raise RuntimeError("HeyGen demorou demais")


def _ffprobe_dur(ff, arq):
    out = subprocess.run([ff, "-i", arq], capture_output=True, text=True).stderr
    for linha in out.splitlines():
        if "Duration:" in linha:
            h, m, s = linha.split("Duration:")[1].split(",")[0].strip().split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


def _decoracao(cfg, pasta):
    """Máscara redonda + anel ciano→verde + selo "Vy · assistente virtual (IA)"."""
    from PIL import Image, ImageDraw
    import artes
    b = conf(cfg)["bolha"]; x, y, d = b["x"], b["y"], b["d"]
    esc = 4
    m = Image.new("L", (d * esc, d * esc), 0)
    ImageDraw.Draw(m).ellipse([0, 0, d * esc - 1, d * esc - 1], fill=255)
    m.resize((d, d), Image.LANCZOS).save(os.path.join(pasta, "mascara.png"))
    deco = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    anel = Image.new("RGBA", (d + 24, d + 24), (0, 0, 0, 0))
    grad = Image.new("RGBA", anel.size)
    for i in range(anel.size[0]):
        t = i / max(1, anel.size[0] - 1)
        cor = tuple(int(a + (bb - a) * t) for a, bb in zip((34, 211, 238), (163, 230, 53))) + (255,)
        ImageDraw.Draw(grad).line([(i, 0), (i, anel.size[1])], fill=cor)
    aro = Image.new("L", anel.size, 0)
    ImageDraw.Draw(aro).ellipse([0, 0, anel.size[0] - 1, anel.size[1] - 1], fill=255)
    ImageDraw.Draw(aro).ellipse([9, 9, anel.size[0] - 10, anel.size[1] - 10], fill=0)
    anel.paste(grad, (0, 0), aro)
    deco.alpha_composite(anel, (x - 12, y - 12))
    dr = ImageDraw.Draw(deco)
    fonte = artes.f("b", 30)
    texto = "Vy · assistente virtual (IA)"
    l = dr.textlength(texto, font=fonte)
    x0, yc = x - 22 - l - 36, y + d // 2  # selo à esquerda da bolha, na altura do meio
    dr.rounded_rectangle([x0, yc - 24, x0 + l + 36, yc + 24], 24, fill=(7, 11, 16, 225))
    dr.text((x0 + 18, yc + 11), texto, font=fonte, fill=(232, 238, 244, 255), anchor="ls")
    deco.save(os.path.join(pasta, "deco.png"))


def montar(base, avatar, saida, cfg):
    """Reels de sempre + Vy na bolha + voz por cima do jingle (mais baixo)."""
    import reels
    ff = reels._ffmpeg(); c = conf(cfg); b, rc = c["bolha"], c["recorte"]
    tmp = tempfile.mkdtemp(prefix="vy")
    _decoracao(cfg, tmp)
    t_base, t_voz = _ffprobe_dur(ff, base), _ffprobe_dur(ff, avatar)
    atraso = 0.3
    total = max(t_base, t_voz + atraso + 0.4)
    d = b["d"]
    filtro = (f"[0:v]tpad=stop_mode=clone:stop_duration={total:.2f}[b];"
              f"[1:v]crop=iw*{rc['l']}:iw*{rc['l']}:iw*{rc['x']}:ih*{rc['y']},scale={d}:{d},fps=30,format=rgba,"
              f"tpad=stop_mode=clone:stop_duration={total:.2f},setpts=PTS+{atraso}/TB[av];"
              f"[2:v]format=gray[m];[av][m]alphamerge[avc];"
              f"[b][avc]overlay={b['x']}:{b['y']}:shortest=0[t];[t][3:v]overlay=0:0,format=yuv420p[v];"
              f"[0:a]volume={c['volume_jingle']},apad[ja];"
              f"[1:a]adelay={int(atraso * 1000)}|{int(atraso * 1000)},volume=1.6,apad[va];"
              f"[ja][va]amix=inputs=2:duration=longest:normalize=0[a]")
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", base, "-i", avatar,
                    "-loop", "1", "-i", os.path.join(tmp, "mascara.png"), "-loop", "1", "-i", os.path.join(tmp, "deco.png"),
                    "-filter_complex", filtro, "-map", "[v]", "-map", "[a]", "-t", f"{total:.2f}",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-r", "30",
                    "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-movflags", "+faststart", saida], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    return saida


def pronta(cfg, dia=None):
    c, e = conf(cfg), estado()
    dia = dia or datetime.now(BRT).date()
    return bool(c["ativo"] and dia.weekday() in c["dias"] and os.environ.get("HEYGEN_API_KEY")
                and e.get("avatar_id") and e.get("voice_id"))


def aplicar(post, video_base, cfg, dia=None):
    """Chamado por reels.py: troca o vídeo pelo da Vy. Qualquer falha = fica o Reels normal. Devolve True se aplicou."""
    if not pronta(cfg, dia):
        return False
    tmp = tempfile.mkdtemp(prefix="vyav")
    try:
        texto = roteiro(post)
        print("Vy: roteiro ->", texto)
        try:
            look = avatar_do_dia(cfg, dia)
        except Exception:
            look = None
        print("Vy: roupa do dia ->", look)
        try:
            av = falar(texto, cfg, os.path.join(tmp, "avatar.mp4"), avatar=look)
        except Exception as ex:
            if not look or look == estado().get("avatar_id"):
                raise
            print("Vy: o look do dia falhou, uso a roupa de sempre ->", ex)
            av = falar(texto, cfg, os.path.join(tmp, "avatar.mp4"))
        final = os.path.join(tmp, "final.mp4")
        montar(video_base, av, final, cfg)
        shutil.move(final, video_base)
        print("Vy: Reels com a Vy pronto")
        return True
    except Exception as ex:
        print("Vy: ficou o Reels sem a Vy ->", ex)
        return False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _post_de_hoje(cfg, dia):
    import insta, reels
    ids, termos = reels.recentes(insta.estrategia(cfg).get("dias_sem_repetir", 14))
    return insta.montar_reels(insta.carregar_catalogo(), cfg, dia, ids, termos)


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    cfg = json.load(open("config.json", encoding="utf-8"))
    acao = (sys.argv[1:] or ["roteiro"])[0]
    dia = datetime.now(BRT).date()
    if acao == "criar":
        criar(cfg)
    elif acao == "vozes":
        vozes(cfg)
    elif acao == "looks":
        looks(cfg)
    elif acao == "vsl":
        import vy_vsl
        vy_vsl.gerar(cfg, falso="--falso" in sys.argv, nova="--nova" in sys.argv)
    elif acao == "publicar_vsl":
        import vy_vsl
        vy_vsl.publicar()
    elif acao == "buscador":
        import vy_buscador
        vy_buscador.gerar(cfg, falso="--falso" in sys.argv, nova="--nova" in sys.argv)
    elif acao == "publicar_buscador":
        import vy_buscador
        vy_buscador.publicar()
    elif acao == "publicar_apresentacao":
        import vy_apresentacao
        vy_apresentacao.publicar()
    elif acao == "apresentacao":
        import vy_apresentacao
        vy_apresentacao.gerar(cfg, falso="--falso" in sys.argv, nova="--nova" in sys.argv)
    elif acao in ("roteiro", "teste"):
        post = _post_de_hoje(cfg, dia)
        if not post:
            sys.exit("Sem Reels possível hoje.")
        print("Roteiro:", roteiro(post))
        if acao == "teste":
            import insta, reels
            os.makedirs("docs/vy", exist_ok=True)
            base = "docs/vy/teste.mp4"
            reels.video(post, base, insta.estrategia(cfg).get("jingle"))
            if "--falso" in sys.argv:  # testa a montagem sem gastar crédito: "avatar" de mentira com tom de voz
                ff = reels._ffmpeg(); av = "docs/vy/falso_avatar.mp4"
                subprocess.run([ff, "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=s=720x1280:d=14",
                                "-f", "lavfi", "-i", "sine=f=330:d=14", "-c:v", "libx264", "-c:a", "aac", "-shortest", av], check=True)
                montar(base, av, "docs/vy/teste_vy.mp4", cfg); os.remove(av)
                print("Montagem de teste em docs/vy/teste_vy.mp4")
            elif aplicar(post, base, cfg, dia):
                print("Teste com a Vy em", base)
            else:
                sys.exit("A Vy não foi aplicada (veja a mensagem acima).")
    else:
        sys.exit(__doc__)
