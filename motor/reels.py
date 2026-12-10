"""Reels do dia no formato "Procurei X até R$ Y nas 4 lojas e achei isso" (~13 s, 1080x1920; curto = mais revisto).
python motor/reels.py         -> cria docs/reels/AAAA-MM-DD.mp4 e data/reels_post.json (antes do push)
python motor/reels.py --forcar
A publicação é feita por social.py, depois que o vídeo está público."""
import json, os, shutil, subprocess, sys, tempfile
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(__file__))
import artes, insta

BRT = timezone(timedelta(hours=-3))
POST = "data/reels_post.json"


def _ffmpeg():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg  # só para testar no computador (pip install imageio-ffmpeg)
    return imageio_ffmpeg.get_ffmpeg_exe()


def video(post, saida, variante=None):
    tmp = tempfile.mkdtemp(prefix="reels"); telas = []

    def q(nome, dur):
        telas.append((os.path.join(tmp, nome).replace("\\", "/"), dur))
        return telas[-1][0]

    artes.reels_gancho(post, q("0.jpg", 1.8))  # o preço "a partir de" já aparece aqui
    consulta = post["busca"]
    passos = [consulta[:k] for k in range(3, len(consulta) + 1, max(1, len(consulta) // 6))]
    if passos[-1] != consulta:
        passos.append(consulta)
    cenas, teclas = [(0.0, "intro")], []
    for k, parcial in enumerate(passos):
        teclas.append(sum(d for _, d in telas))
        if k == 0:
            cenas.append((teclas[0], "digitacao"))
        artes.reels_busca(post, parcial, q(f"b{k}.jpg", 0.18))
    cenas.append((sum(d for _, d in telas), "groove"))
    artes.reels_busca(post, consulta, q("b_res.jpg", 1.6), mostrar_resultados=True)
    for k, it in enumerate(post["itens"], 1):
        cenas.append((sum(d for _, d in telas), "groove"))
        artes.reels_item(post, it, k, q(f"i{k}.jpg", 2.3))
    cenas.append((sum(d for _, d in telas), "fim"))
    artes.reels_fim(q("fim.jpg", 2.4))
    lista = os.path.join(tmp, "lista.txt")
    with open(lista, "w") as f:
        for p, dur in telas:
            f.write(f"file '{p}'\nduration {dur}\n")
        f.write(f"file '{telas[-1][0]}'\n")
    os.makedirs(os.path.dirname(saida) or ".", exist_ok=True)
    total = sum(d for _, d in telas)
    if variante:  # jingle próprio do Vydescontos, no tamanho exato do vídeo
        import jingle
        audio = ["-i", jingle.salvar(jingle.gerar(variante, total, cenas, teclas), os.path.join(tmp, "jingle.wav"))]
    else:
        audio = ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
    subprocess.run([_ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lista, *audio,
                    "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                    "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-t", f"{total:.2f}", "-shortest", "-movflags", "+faststart", saida], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    return saida


def recentes(dias=14):
    """Ids e termos já usados no Instagram (para não repetir)."""
    if not os.path.exists("data/posts_ig.json"):
        import stories
        return stories.ids_recentes(dias), set()
    d = json.load(open("data/posts_ig.json", encoding="utf-8"))
    limite = (datetime.now(timezone.utc) - timedelta(days=dias)).isoformat()
    ids, termos = set(), set()
    for p in d.values():
        if p.get("data", "") >= limite:
            ids |= {o["id"] for o in p.get("ofertas", []) if o.get("id")}
            if p.get("termo"):
                termos.add(p["termo"])
    import stories
    return ids | stories.ids_recentes(dias), termos


def gerar(cfg, dia):
    itens = insta.carregar_catalogo()
    ids, termos = recentes(insta.estrategia(cfg).get("dias_sem_repetir", 14))
    post = insta.montar_reels(itens, cfg, dia, ids, termos)
    if not post:
        print("Reels: nenhuma busca com 3 achados hoje."); return None
    saida = f"docs/reels/{dia.isoformat()}.mp4"
    video(post, saida, insta.estrategia(cfg).get("jingle"))
    import vy  # Vy, a assistente virtual (IA), narra o Reels; sem HeyGen ou com erro, fica o vídeo normal
    com_vy = vy.aplicar(post, saida, cfg, dia)
    legenda = insta.legenda(cfg, post)
    if com_vy:
        legenda = legenda.replace("\n\n#", "\n\n🤖 Narração da Vy, a assistente virtual (IA) do Vydescontos.\n\n#", 1) \
            if "\n\n#" in legenda else legenda + "\n\n🤖 Narração da Vy, a assistente virtual (IA) do Vydescontos."
    reg = insta.registro(post); reg.update({"termo": post["termo"], "data_post": dia.isoformat(),
                                             "legenda": legenda, "video": saida, "vy": com_vy})
    json.dump(reg, open(POST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for f in os.listdir("docs/reels"):
        if f < f"{(dia - timedelta(days=3)).isoformat()}":
            os.remove(f"docs/reels/{f}")
    print("Reels gerado:", saida, "|", post["titulo"])
    return saida


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    cfg = json.load(open("config.json", encoding="utf-8")); hist = json.load(open("data/historico.json"))
    agora = datetime.now(BRT); dia = agora.date()
    forcar = "--forcar" in sys.argv
    hora = insta.estrategia(cfg)["horarios"]["reels"]
    if not forcar and (agora.hour < hora or hist.get("ultimo_reels") == dia.isoformat() or os.path.exists(f"docs/reels/{dia}.mp4")):
        sys.exit(0)
    gerar(cfg, dia)
