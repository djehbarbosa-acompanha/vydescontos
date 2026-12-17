"""Vídeo de apresentação da Vy (para o perfil; o vídeo para WhatsApp sem a Vy é motor/apresentacao.py): a Vy explica o Vydescontos (para fixar no topo do perfil). NÃO publica.

python motor/vy.py apresentacao          -> docs/vy/apresentacao.mp4 + data/apresentacao_post.json (legenda)
python motor/vy.py apresentacao --falso  -> mesma montagem com um "avatar" de mentira (sem gastar crédito)

Montagem: Vy em tela cheia; enquanto ela explica a busca, entram as telas do buscador com uma busca real do
catálogo de hoje (com a data, porque o vídeo fica fixado) e ela vai para a bolha do canto; legendas grandes
(a maioria assiste sem som); selo de IA o tempo todo; aviso de afiliado escrito no fim e na legenda (não falado).
"""
import hashlib, json, os, re, shutil, subprocess, tempfile
from datetime import datetime, timedelta, timezone
from PIL import Image, ImageDraw

import artes, insta, reels, vy

BRT = timezone(timedelta(hours=-3))
SAIDA = "docs/vy/apresentacao.mp4"
FALA, FALA_SRT = "docs/vy/apresentacao_fala.mp4", "docs/vy/apresentacao_fala.srt"
POST = "data/apresentacao_post.json"
W, H = 1080, 1920

ROTEIRO = [
    "Oi! Eu sou a Vy, a assistente virtual do Vydescontos.",
    "Sabe quando você quer comprar alguma coisa e fica abrindo Shopee, Mercado Livre, Magalu e Amazon, uma por uma?",
    "No Vydescontos você digita o que procura e quanto quer pagar, tipo air fryer até 300, e eu busco nas quatro lojas de uma vez.",
    "Eu coloco na frente os produtos com nota alta e muita gente comprando,",
    "e guardo o histórico de preços: quando o preço de hoje é o menor dos últimos 30 dias, eu te mostro.",
    "É grátis e você compra direto na loja.",
    "Antes de comprar qualquer coisa, passa no Vydescontos. O link tá na bio!",
]
EXEMPLO = ("air fryer", 300)
AVISO = "Link de afiliado: posso receber comissão, sem custo a mais para você."


# ---------- legendas ----------
def _srt(caminho):
    """[(início, fim, texto)] de um .srt."""
    def seg(t):
        h, m, r = t.strip().replace(",", ".").split(":")
        return int(h) * 3600 + int(m) * 60 + float(r)
    out = []
    for bloco in re.split(r"\n\s*\n", open(caminho, encoding="utf-8-sig").read().strip()):
        ls = [l for l in bloco.splitlines() if l.strip()]
        tl = next((i for i, l in enumerate(ls) if "-->" in l), None)
        if tl is None:
            continue
        a, b = ls[tl].split("-->")
        out.append((seg(a), seg(b), " ".join(ls[tl + 1:]).strip()))
    return out


def _estimadas(dur, roteiro=None):
    """Sem .srt do HeyGen: divide o tempo pelas frases, proporcional ao tamanho (com o texto escrito, não o falado)."""
    pedacos = []
    for frase in roteiro or ROTEIRO:
        palavras = frase.split()
        while palavras:  # no máximo ~7 palavras por legenda
            pedacos.append(" ".join(palavras[:7])); palavras = palavras[7:]
    total = sum(len(p) + 6 for p in pedacos); t = 0.15; out = []
    for p in pedacos:
        d = (dur - 0.3) * (len(p) + 6) / total
        out.append((t, t + d, p)); t += d
    return out


def _escrito(txt):
    """A legenda mostra a escrita certa, mesmo que a voz tenha recebido "Vi"/"Videscontos"."""
    txt = re.sub(r"\bVidescontos\b", "Vydescontos", txt, flags=re.I)
    return re.sub(r"\bVi\b", "Vy", txt)


def _png_legenda(txt, caminho):
    im = Image.new("RGBA", (W, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    fonte = artes.f("x", 58)
    linhas = artes.quebra(d, txt, fonte, W - 220)[:3]
    alt = 74 * len(linhas) + 40
    larg = max(d.textlength(l, font=fonte) for l in linhas) + 70
    x0 = (W - larg) / 2
    d.rounded_rectangle([x0, 0, x0 + larg, alt], 30, fill=(7, 11, 16, 215))
    for k, l in enumerate(linhas):
        d.text((W / 2, 20 + 37 + 74 * k), l, font=fonte, fill=(255, 255, 255, 255), anchor="mm")
    im.crop((0, 0, W, alt)).save(caminho)


def _png_texto(txt, caminho, tam=30, cor=(232, 238, 244, 255)):
    im = Image.new("RGBA", (W, 120), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    fonte = artes.caber(txt, "b", tam, W - 140)
    l = d.textlength(txt, font=fonte)
    d.rounded_rectangle([(W - l) / 2 - 22, 10, (W + l) / 2 + 22, 66], 26, fill=(7, 11, 16, 220))
    d.text((W / 2, 38), txt, font=fonte, fill=cor, anchor="mm")
    im.crop((0, 0, W, 76)).save(caminho)


# ---------- telas do buscador ----------
def _exemplo(exemplo=None):
    termo, teto = exemplo or EXEMPLO
    itens = insta.carregar_catalogo()
    todos = [it for it in insta.buscar(itens, termo, teto) if it.get("p")]
    bons = [it for it in todos if insta.principal(it, termo, True) and it["l"] != "Amazon" and (it.get("n") or 0) >= 4.6]
    if len(bons) < 3:  # sem air fryer suficiente hoje: usa um termo que tenha
        termo, teto = "fone bluetooth", 100
        todos = [it for it in insta.buscar(itens, termo, teto) if it.get("p")]
        bons = [it for it in todos if insta.principal(it, termo, True) and it["l"] != "Amazon" and (it.get("n") or 0) >= 4.6]
    return {"tipo": "reels", "termo": termo, "teto": teto, "itens": bons[:3], "achados": len(todos),
            "busca": f"{termo} até {teto}", "tema": {}}


def _telas(post, dur, pasta):
    """Vídeo das telas do site com `dur` segundos: digitação e resultados."""
    telas = []
    consulta = post["busca"]
    passos = [consulta[:k] for k in range(3, len(consulta) + 1, max(1, len(consulta) // 6))]
    if passos[-1] != consulta:
        passos.append(consulta)
    for k, parcial in enumerate(passos):
        artes.reels_busca(post, parcial, os.path.join(pasta, f"b{k}.jpg")); telas.append((f"b{k}.jpg", 0.16))
    artes.reels_busca(post, consulta, os.path.join(pasta, "res.jpg"), mostrar_resultados=True)
    # só os resultados até a Vy voltar (a tela de achado dos Reels tem "Comenta LINK", que não vale aqui)
    telas += [("res.jpg", max(1.0, dur - sum(d for _, d in telas)))]
    lista = os.path.join(pasta, "telas.txt")
    with open(lista, "w") as f:
        for n, d in telas:
            f.write(f"file '{os.path.join(pasta, n).replace(os.sep, '/')}'\nduration {d:.3f}\n")
        f.write(f"file '{os.path.join(pasta, telas[-1][0]).replace(os.sep, '/')}'\n")
    saida = os.path.join(pasta, "telas.mp4")
    subprocess.run([reels._ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lista,
                    "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
                    "-t", f"{dur:.2f}", saida], check=True)
    return saida, len(passos) * 0.16


# ---------- montagem ----------
def montar(avatar, cues, post, saida, cfg, rodape=AVISO, manchete=None):
    """rodape: texto escrito nos 2 s finais (embaixo do link). manchete: frase grande no topo nos 3 primeiros segundos."""
    ff = reels._ffmpeg(); c = vy.conf(cfg); b, rc = c["bolha"], c["recorte"]
    tmp = tempfile.mkdtemp(prefix="apres")
    dur = vy._ffprobe_dur(ff, avatar)
    total = dur + 1.6
    acha = lambda pal, padrao: next((a for a, _, t in cues if pal in t.lower()), padrao)
    t1 = acha("digita", dur * 0.3)                     # começa a explicar a busca -> telas do site
    t2 = max(t1 + 4, acha("grátis", dur * 0.8) - 0.1)   # "É grátis…" -> volta a Vy em tela cheia
    telas, t_dig = _telas(post, t2 - t1, tmp)

    vy._decoracao(cfg, tmp)  # mascara.png + deco.png (anel + selo ao lado da bolha)
    _png_texto("Vy · assistente virtual (IA)", os.path.join(tmp, "selo.png"))
    hoje = datetime.now(BRT).strftime("%d/%m/%Y")
    _png_texto(f"Busca real no Vydescontos · preços de {hoje}", os.path.join(tmp, "data.png"), 26, (138, 152, 168, 255))
    _png_texto(rodape, os.path.join(tmp, "aviso.png"), 30, (207, 216, 226, 255))
    if manchete:
        _png_legenda(manchete, os.path.join(tmp, "manchete.png"))
    _png_texto("vydescontos.com.br/buscar", os.path.join(tmp, "link.png"), 44, (34, 211, 238, 255))
    for k, (_, _, txt) in enumerate(cues):
        _png_legenda(_escrito(txt), os.path.join(tmp, f"leg{k}.png"))

    import jingle
    cenas = [(0.0, "intro"), (t1, "digitacao"), (t1 + t_dig, "groove"), (t2, "groove"), (dur, "fim")]
    teclas = [t1 + 0.16 * k for k in range(int(t_dig / 0.16))]
    musica = jingle.salvar(jingle.gerar(c.get("jingle_apresentacao") or "alegre", total, cenas, teclas),
                           os.path.join(tmp, "musica.wav"))

    entradas = ["-i", avatar, "-i", telas, "-loop", "1", "-i", os.path.join(tmp, "mascara.png"),
                "-loop", "1", "-i", os.path.join(tmp, "deco.png"), "-i", musica]
    pngs = ["selo", "data", "aviso", "link"] + (["manchete"] if manchete else []) + [f"leg{k}" for k in range(len(cues))]
    for n in pngs:
        entradas += ["-loop", "1", "-i", os.path.join(tmp, f"{n}.png")]
    idx = {n: 5 + k for k, n in enumerate(pngs)}
    d = b["d"]
    entre = f"between(t,{t1:.2f},{t2:.2f})"
    fc = [f"[0:v]fps=30,scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
          f"tpad=stop_mode=clone:stop_duration={total:.2f},split[cheia][rosto]",
          f"[rosto]crop=iw*{rc['l']}:iw*{rc['l']}:iw*{rc['x']}:ih*{rc['y']},scale={d}:{d},format=rgba[bub]",
          "[2:v]format=gray[m]", "[bub][m]alphamerge[bolha]",
          f"[1:v]setpts=PTS+{t1:.2f}/TB[site]",
          f"[cheia][site]overlay=0:0:enable='{entre}'[v1]",
          f"[v1][bolha]overlay={b['x']}:{b['y']}:enable='{entre}'[v2]",
          f"[v2][3:v]overlay=0:0:enable='{entre}'[v3]",
          f"[v3][{idx['selo']}:v]overlay=0:70:enable='not({entre})'[v4]",
          f"[v4][{idx['data']}:v]overlay=0:{H - 300}:enable='{entre}'[v5]",
          f"[v5][{idx['link']}:v]overlay=0:{H - 470}:enable='gte(t,{dur - 2.2:.2f})'[v6]",
          f"[v6][{idx['aviso']}:v]overlay=0:{H - 390}:enable='gte(t,{dur - 2.2:.2f})'[v7]"]
    ult = "v7"
    if manchete:
        fc.append(f"[{ult}][{idx['manchete']}:v]overlay=0:230:enable='lt(t,3.2)'[vm]"); ult = "vm"
    for k, (a, z, _) in enumerate(cues):
        y = 1180 if a >= t1 - 0.05 and a < t2 else 1240
        fc.append(f"[{ult}][{idx[f'leg{k}']}:v]overlay=0:{y}:enable='between(t,{a:.2f},{z:.2f})'[l{k}]"); ult = f"l{k}"
    fc.append(f"[{ult}]format=yuv420p[v]")
    fc.append("[0:a]apad[voz]")
    fc.append(f"[4:a]volume={c.get('volume_jingle_apresentacao', 0.14)}[mus]")
    fc.append("[voz][mus]amix=inputs=2:duration=longest:normalize=0[a]")
    subprocess.run([ff, "-y", "-loglevel", "error", *entradas, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]",
                    "-t", f"{total:.2f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-r", "30",
                    "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-movflags", "+faststart", saida], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    return saida


def legenda_post(cfg):
    e = insta.estrategia(cfg)
    return "\n".join([
        "Antes de comprar qualquer coisa online, faz isso 👇",
        "Digita o que você procura e quanto quer pagar no Vydescontos: a busca compara Shopee, Mercado Livre, Magalu e Amazon "
        "de uma vez, com os mais bem avaliados na frente e o histórico de preços.",
        "", "📌 Salva pra usar na próxima compra",
        "📤 Manda pra quem vive comprando online",
        "🔎 O link está na bio: vydescontos.com.br/buscar",
        "", "🤖 A Vy é a assistente virtual (IA) do Vydescontos.",
        e.get("aviso") or AVISO,
        "", "#vydescontos #achadinhos #comparardepreços #comprasonline #economia"])


def gerar(cfg, falso=False, nova=False, roteiro=None, saida=SAIDA, fala=FALA, fala_srt=FALA_SRT, post_arq=POST,
          legenda=None, rodape=AVISO, manchete=None, tipo="apresentacao", exemplo=None, look=None):
    """Também gera a VSL (motor/vy_vsl.py), com outro roteiro, outros arquivos e outro rodapé."""
    roteiro = roteiro or ROTEIRO
    os.makedirs("docs/vy", exist_ok=True)
    post = _exemplo(exemplo)
    avatar = ((vy.estado().get("looks") or {}).get(look) or {}).get("id") if look else None  # roupa (data/vy.json → looks)
    print("Apresentação: exemplo de busca ->", post["busca"], f"({post['achados']} resultados)")
    tmp = tempfile.mkdtemp(prefix="apav")
    av, srt = fala, fala_srt  # a gravação da Vy fica guardada: ajuste visual depois não gasta crédito
    texto = vy.falado(" ".join(roteiro))
    print("Apresentação: roteiro falado ->", texto)
    assinatura = hashlib.sha1((texto + json.dumps(avatar or vy.estado().get("avatar_id")) + json.dumps(vy.estado().get("voice_id"))).encode()).hexdigest()[:12]
    try:
        antes = json.load(open(post_arq, encoding="utf-8")).get("fala")
    except Exception:
        antes = None
    if falso:
        dfalso = round(len(texto.split()) / 2.6)  # ~ritmo da voz da Vy
        av, srt = os.path.join(tmp, "avatar.mp4"), os.path.join(tmp, "legenda.srt")
        subprocess.run([reels._ffmpeg(), "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc2=s=720x1280:d={dfalso}",
                        "-f", "lavfi", "-i", f"sine=f=300:d={dfalso}", "-c:v", "libx264", "-c:a", "aac", "-shortest", av], check=True)
    elif antes == assinatura and os.path.exists(av) and not nova:
        print("Apresentação: reaproveitando a gravação da Vy (sem gastar crédito)")
    else:
        if os.path.exists(srt):
            os.remove(srt)
        vy.falar(texto, cfg, av, resolucao="1080p", legenda=srt, avatar=avatar)
    dur = vy._ffprobe_dur(reels._ffmpeg(), av)
    cues = []
    if os.path.exists(srt):
        try:
            cues = _srt(srt)
        except Exception as ex:
            print("Apresentação: legenda do HeyGen ilegível", ex)
    if not cues:
        print("Apresentação: legendas com tempo estimado")
        cues = _estimadas(dur, roteiro)
    montar(av, cues, post, saida, cfg, rodape, manchete)
    json.dump({"tipo": tipo, "video": saida, "fala": None if falso else assinatura, "legenda": (legenda or legenda_post)(cfg),
               "gerado": datetime.now(BRT).isoformat(timespec="minutes"), "publicado": False},
              open(post_arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"{tipo} pronto (não publicado):", saida)


def publicar(post_arq=POST):
    """Publica o vídeo já gerado como Reels (só quando a Djeh pede: ação "publicar_apresentacao" do workflow).
    Fixar no topo do perfil é pelo app (a API não fixa)."""
    import ig, social
    reg = json.load(open(post_arq, encoding="utf-8"))
    if reg.get("publicado"):
        print("Apresentação já publicada:", reg.get("link") or reg.get("media_id")); return
    c = ig.post(f"{ig.conta()}/media", media_type="REELS", video_url=social.url_publica(reg["video"]),
                share_to_feed="true", caption=reg["legenda"])["id"]
    social._aguardar(c)
    mid = ig.post(f"{ig.conta()}/media_publish", creation_id=c)["id"]
    try:
        link = ig.get(mid, fields="permalink").get("permalink")
    except Exception:
        link = None
    reg.update(publicado=True, media_id=mid, link=link, publicado_em=datetime.now(BRT).isoformat(timespec="minutes"))
    json.dump(reg, open(post_arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("Publicado:", mid, link or "")
