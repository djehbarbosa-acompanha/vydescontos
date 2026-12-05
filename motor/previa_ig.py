"""Prévia do Instagram SEM publicar: gera o post de feed (carrossel ou educativo), o Reels, os stories,
as legendas e o texto do direct numa pasta (padrão previa_ig/, fora do git).
python motor/previa_ig.py [--dia AAAA-MM-DD] [--feed-dia AAAA-MM-DD ...] [--saida pasta] [--sem-video]"""
import argparse, json, os, sys
from datetime import date, datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(__file__))
import artes, ig_post, insta, reels, stories

BRT = timezone(timedelta(hours=-3))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dia"); ap.add_argument("--feed-dia", nargs="*", default=[])
    ap.add_argument("--saida", default="previa_ig"); ap.add_argument("--sem-video", action="store_true")
    a = ap.parse_args()
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    cfg = json.load(open("config.json", encoding="utf-8"))
    hoje = date.fromisoformat(a.dia) if a.dia else datetime.now(BRT).date()
    S = a.saida; os.makedirs(S, exist_ok=True); textos = []
    itens = insta.carregar_catalogo()

    for d in [hoje] + [date.fromisoformat(x) for x in a.feed_dia]:
        reg = ig_post.preparar(cfg, d, f"{S}/feed-{d.isoformat()}")
        if reg:
            textos += [f"===== FEED 19h · {insta.DIAS[d.weekday()]} {d:%d/%m} · {reg['tipo']} ({reg['tema']}) — legenda =====",
                       reg["legenda"], ""]
            if reg["ofertas"]:
                textos += ["===== Direct de quem comentar LINK =====", insta.mensagem_direct(reg, cfg), ""]

    ids, termos = reels.recentes()
    rl = insta.montar_reels(itens, cfg, hoje, ids, termos)
    if rl:
        if not a.sem_video:
            reels.video(rl, f"{S}/reels.mp4", insta.estrategia(cfg).get("jingle"))
        reg = insta.registro(rl)
        textos += ["===== REELS 12h — legenda =====", insta.legenda(cfg, rl), "",
                   "===== Direct de quem comentar LINK no Reels =====", insta.mensagem_direct(reg, cfg), ""]
        ids |= {it["i"] for it in rl["itens"]}

    plano = stories.planejar(cfg, hoje, itens, ids, rl and rl["termo"])
    textos.append("===== STORIES (arte + link para a figurinha) =====")
    for s in plano:
        auto = stories.automatico(cfg, s["hora"])
        arq = stories.arte(s, cfg, hoje, itens, f"{S}/stories", auto=auto)
        textos.append(f"{s['hora']}h · {s['tipo']}: {os.path.basename(arq)} · " +
                      ("publicado sozinho pela API" if auto else f"vai para o Telegram\n   {stories.legenda(s)}"))
    pedido = "air fryer até 300"
    arq, txt = stories.resposta(pedido, itens, f"{S}/stories")
    textos.append(f"resposta da enquete ('busca {pedido}' no Telegram): {arq and os.path.basename(arq)}\n   {txt}")
    for pedido in ["air fryer", "fone bluetooth até 100"]:
        textos += ["", f'===== Direct: alguém mandou "COMPARA {pedido}" =====', insta.resposta_compara(itens, pedido, cfg)]
    e = insta.estrategia(cfg)
    textos += ["", "===== BIO =====", e["bio"], e["link_bio"]]
    open(f"{S}/textos.txt", "w", encoding="utf-8").write("\n".join(textos) + "\n")
    print("Prévia em", os.path.abspath(S))


if __name__ == "__main__":
    main()
