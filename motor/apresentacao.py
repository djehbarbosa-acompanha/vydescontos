"""Vídeo de apresentação do Vydescontos (vertical, ~23 s, com o jingle próprio) para mandar no WhatsApp
e pedir para seguirem o @vydescontos. Usa produtos reais do catálogo do dia.
python motor/apresentacao.py [saida.mp4]"""
import json, os, shutil, subprocess, sys, tempfile
from datetime import datetime, timedelta, timezone
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
import artes, ig_post, insta, jingle, reels
from artes import W, HS, X, TX, MU, C1, C2, f, fundo, topo, pe, bloco, texto_grad, pilula, visto

BRT = timezone(timedelta(hours=-3))


def tela_marca(arq):
    im = fundo(HS); d = ImageDraw.Draw(im)
    logo = Image.open("docs/marca/logo-vy.png").convert("RGBA").resize((420, 420))
    im.paste(logo, ((W - 420) // 2, 560), logo)
    fb = f("x", 96); w = d.textlength("VYDESCONTOS", font=fb)
    texto_grad(im, ((W - w) / 2, 1140), "VYDESCONTOS", fb, anchor="ls")
    d.text((W / 2, 1230), "Achados de verdade, todo dia", font=f("r", 46), fill=MU, anchor="mm")
    pe(im); im.save(arq, quality=92)


def tela_gancho(arq):
    im = fundo(HS); d = ImageDraw.Draw(im); topo(im)
    y = bloco(d, "Antes de comprar online…", (X, 640), f("x", 112), TX, W - 2 * X, 1.05)
    texto_grad(im, (X, y + 110), "compara aqui.", f("x", 120), anchor="ls")
    bloco(d, "Shopee, Mercado Livre, Magalu e Amazon numa busca só.", (X, y + 220), f("r", 46), MU, W - 2 * X, 1.35)
    pe(im); im.save(arq, quality=92)


def tela_filtro(arq):
    im = fundo(HS); d = ImageDraw.Draw(im); topo(im)
    y = bloco(d, "Eu só mostro o que passa no filtro:", (X, 420), f("x", 84), TX, W - 2 * X, 1.08) + 60
    for txt in ["Nota 4,6 ou mais", "Mais de 100 vendas", "Desconto de verdade", "Sem réplica nem marca falsa"]:
        d.rounded_rectangle([X, y, W - X, y + 130], 28, fill=artes.S1, outline=artes.BD2, width=2)
        visto(im, X + 40, y + 37, 56)
        d.text((X + 130, y + 65), txt, font=f("b", 50), fill=TX, anchor="lm"); y += 160
    pe(im); im.save(arq, quality=92)


def tela_achado(it, k, n, arq):
    im = fundo(HS); d = ImageDraw.Draw(im); topo(im)
    d.text((X, 250), f"ACHADOS DE HOJE · {k} DE {n}", font=f("m", 40), fill=C1, anchor="ls")
    artes.painel_foto(im, it, (X, 310, W - X, 1150))
    y = bloco(d, it["t"], (X, 1210), f("b", 50), TX, W - 2 * X, 1.18, 2)
    meta = " · ".join(p for p in [f"nota {str(it.get('n')).replace('.', ',')}" if it.get("n") else "",
                                    artes.vendas_txt(it.get("v")), it["l"]] if p)
    d.text((X, y + 60), meta, font=f("r", 40), fill=MU, anchor="ls")
    pe(im); im.save(arq, quality=92)


def tela_insta(arq):
    im = fundo(HS); d = ImageDraw.Draw(im); topo(im)
    y = bloco(d, "No Instagram, todo dia:", (X, 480), f("x", 92), TX, W - 2 * X, 1.06) + 60
    for txt in ["Buscas prontas em vídeo", "Achados até R$ 150", "Dicas para não cair em desconto falso"]:
        im.paste(artes._grad(18, 18), (X + 4, y + 22))
        y = bloco(d, txt, (X + 50, y), f("b", 54), TX, W - 2 * X - 50, 1.2) + 46
    pe(im); im.save(arq, quality=92)


def tela_siga(arq):
    im = fundo(HS); d = ImageDraw.Draw(im); topo(im)
    logo = Image.open("docs/marca/logo-vy.png").convert("RGBA").resize((300, 300))
    im.paste(logo, ((W - 300) // 2, 420), logo)
    d.text((W / 2, 880), "Siga", font=f("x", 110), fill=TX, anchor="mm")
    fb = f("x", 118); w = d.textlength("@vydescontos", font=fb)
    texto_grad(im, ((W - w) / 2, 1060), "@vydescontos", fb, anchor="ls")
    for k, l in enumerate(["e compare qualquer coisa em", "vydescontos.com.br"]):
        d.text((W / 2, 1180 + k * 66), l, font=f("b" if k else "r", 50), fill=TX if k else MU, anchor="mm")
    d.text((W / 2, HS - 260), "Contém links de afiliado: posso ganhar comissão, sem custo a mais para você.",
           font=f("r", 26), fill=MU, anchor="mm")
    pe(im); im.save(arq, quality=92)


def gerar(saida, variante="alegre"):
    cfg = json.load(open("config.json", encoding="utf-8"))
    itens = insta.carregar_catalogo()
    consulta, res, achados = ig_post.exemplo_busca(itens)
    post = {"itens": res[:4], "achados": achados, "busca": consulta}
    e = insta.estrategia(cfg)
    hoje = [it for it in itens if insta.elegivel(it, e)]
    vistos, destaques = set(), []
    for it in sorted(hoje, key=insta.pontos, reverse=True):  # 3 achados de tipos diferentes
        if it.get("c") not in vistos and it["i"] not in {r["i"] for r in res}:
            vistos.add(it.get("c")); destaques.append(it)
        if len(destaques) == 3:
            break
    tmp = tempfile.mkdtemp(prefix="apresentacao"); telas, cenas, teclas = [], [], []

    def q(nome, dur, tipo=None):
        t = sum(x for _, x in telas)
        if tipo:
            cenas.append((t, tipo))
        telas.append((os.path.join(tmp, nome).replace("\\", "/"), dur))
        return telas[-1][0]

    tela_marca(q("0.jpg", 2.4, "intro"))
    tela_gancho(q("1.jpg", 2.8, "groove"))
    passos = [consulta[:k] for k in range(3, len(consulta) + 1, max(1, len(consulta) // 6))]
    if passos[-1] != consulta:
        passos.append(consulta)
    for k, parcial in enumerate(passos):
        teclas.append(sum(x for _, x in telas))
        artes.reels_busca(post, parcial, q(f"b{k}.jpg", 0.18, "digitacao" if k == 0 else None))
    arq = q("b_res.jpg", 2.6, "groove")
    artes.reels_busca(post, consulta, arq, mostrar_resultados=True)
    im = Image.open(arq); d = ImageDraw.Draw(im)
    d.text((W / 2, 1560), f"Exemplo real de {datetime.now(BRT):%d/%m}. Preços mudam.", font=f("r", 30), fill=MU, anchor="mm")
    im.save(arq, quality=92)
    tela_filtro(q("2.jpg", 3.0, "groove"))
    for k, it in enumerate(destaques, 1):
        tela_achado(it, k, len(destaques), q(f"a{k}.jpg", 1.7, "groove"))
    tela_insta(q("3.jpg", 2.8, "groove"))
    tela_siga(q("4.jpg", 3.6, "fim"))
    total = sum(x for _, x in telas)
    lista = os.path.join(tmp, "lista.txt")
    with open(lista, "w") as fl:
        for p, dur in telas:
            fl.write(f"file '{p}'\nduration {dur}\n")
        fl.write(f"file '{telas[-1][0]}'\n")
    wav = jingle.salvar(jingle.gerar(variante, total, cenas, teclas), os.path.join(tmp, "j.wav"))
    os.makedirs(os.path.dirname(saida) or ".", exist_ok=True)
    subprocess.run([reels._ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lista, "-i", wav,
                    "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "21",
                    "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-t", f"{total:.2f}", "-movflags", "+faststart", saida], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print("Vídeo de apresentação:", saida, f"{total:.1f} s")
    return saida


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    gerar(sys.argv[1] if len(sys.argv) > 1 else "previa_ig/apresentacao.mp4")
