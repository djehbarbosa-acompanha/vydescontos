"""Métricas do Instagram @vydescontos: alcance, visualizações, salvamentos e envios de cada post.
Busca na API 1x por dia (à noite, junto com os stories das 21h) e guarda em data/ig_metricas.json.
Toda segunda manda um resumo da semana para o Telegram da Djeh.
python motor/metricas.py            -> atualiza (só 1x por dia, a partir das 20h)
python motor/metricas.py --forcar   -> atualiza agora
python motor/metricas.py relatorio  -> mostra (e manda no Telegram) o resumo dos últimos 7 dias"""
import json, os, sys
from datetime import date, datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(__file__))

BRT = timezone(timedelta(hours=-3))
ARQ = "data/ig_metricas.json"
# métricas por tipo de mídia (nomes da API v21+; "views" substituiu "plays"/"impressions")
METRICAS = {
    "reels": ["reach", "views", "saved", "shares", "likes", "comments", "total_interactions", "ig_reels_avg_watch_time"],
    "feed": ["reach", "views", "saved", "shares", "likes", "comments", "total_interactions"],
    "story": ["reach", "views", "replies", "shares", "total_interactions", "navigation"],
}
NOMES = {"reach": "alcance", "views": "visualizações", "saved": "salvamentos", "shares": "envios", "likes": "curtidas",
         "comments": "comentários", "replies": "respostas", "ig_reels_avg_watch_time": "tempo médio (s)"}


def _estado():
    return json.load(open(ARQ, encoding="utf-8")) if os.path.exists(ARQ) else {"conta": {}, "posts": {}}


def _salvar(st):
    json.dump(st, open(ARQ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def _ler(ig, mid, metricas):
    """Pede tudo de uma vez; se a API recusar uma métrica, pede uma por uma e pula a que não existe."""
    def pedir(ms):
        dados = ig.get(f"{mid}/insights", metric=",".join(ms)).get("data", [])
        out = {}
        for d in dados:
            v = d.get("values", [{}])[0].get("value") if d.get("values") else d.get("total_value", {}).get("value")
            if isinstance(v, dict):  # navigation vem por ação
                v = sum(x for x in v.values() if isinstance(x, (int, float)))
            if v is not None:
                out[d["name"]] = round(v / 1000, 1) if d["name"] == "ig_reels_avg_watch_time" else v  # ms -> s
        return out
    try:
        return pedir(metricas)
    except Exception as e:
        if "permission" in str(e).lower() or "(#10)" in str(e) or "(#200)" in str(e):
            raise
        out = {}
        for m in metricas:
            try:
                out.update(pedir([m]))
            except Exception:
                pass
        return out


def _tipo(reg):
    return "reels" if reg.get("tipo") == "reels" else "feed"


def atualizar(agora):
    import ig
    st = _estado(); hoje = agora.date().isoformat()
    try:
        conta = ig.get(ig.conta(), fields="followers_count,media_count")
        st["conta"][hoje] = {"seguidores": conta.get("followers_count"), "posts": conta.get("media_count")}
        st["conta"] = dict(sorted(st["conta"].items())[-120:])
    except Exception as e:
        print("::warning::Métricas: não deu para ler a conta:", str(e)[:200])
    posts = json.load(open("data/posts_ig.json", encoding="utf-8")) if os.path.exists("data/posts_ig.json") else {}
    limite = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
    erros = 0
    for mid, reg in posts.items():
        if reg.get("data", "") < limite:
            continue
        try:
            m = _ler(ig, mid, METRICAS[_tipo(reg)])
        except Exception as e:
            erros += 1; print("::warning::Métricas do post", mid, str(e)[:200])
            if erros >= 3:
                break
            continue
        st["posts"][mid] = {"tipo": reg.get("tipo"), "slug": reg.get("slug"), "data": reg.get("data", "")[:10],
                            "tema": reg.get("tema"), "termo": reg.get("termo"), "nome": reg.get("nome"), "m": m, "em": hoje}
    # stories: a API só dá os números nas primeiras 24 h, por isso a leitura é à noite
    sts = json.load(open("data/stories.json", encoding="utf-8")).get("publicados", {}) if os.path.exists("data/stories.json") else {}
    ontem = (agora.date() - timedelta(days=1)).strftime("%Y%m%d")
    for slug, mid in sts.items():
        if slug[2:10] < ontem:
            continue
        try:
            m = _ler(ig, mid, METRICAS["story"])
        except Exception as e:
            print("::warning::Métricas do story", slug, str(e)[:200]); continue
        if m:
            st["posts"][mid] = {"tipo": "story", "slug": slug, "data": f"{slug[2:6]}-{slug[6:8]}-{slug[8:10]}", "m": m, "em": hoje}
    corte = (agora.date() - timedelta(days=90)).isoformat()
    st["posts"] = {k: v for k, v in st["posts"].items() if v.get("data", "") >= corte}
    st["atualizado"] = hoje; _salvar(st)
    print(f"Métricas atualizadas: {sum(1 for p in st['posts'].values() if p.get('em') == hoje)} posts/stories")
    return st


def relatorio(st, fim, dias=7):
    ini = (fim - timedelta(days=dias - 1)).isoformat()
    sem = [p for p in st["posts"].values() if p.get("data", "") >= ini]
    linhas = [f"📊 Instagram @vydescontos · {fim - timedelta(days=dias - 1):%d/%m} a {fim:%d/%m}", ""]
    seg = [v["seguidores"] for k, v in sorted(st.get("conta", {}).items()) if k >= ini and v.get("seguidores") is not None]
    if seg:
        linhas.append(f"👥 Seguidores: {seg[-1]}" + (f" ({seg[-1] - seg[0]:+d} na semana)" if len(seg) > 1 else ""))
    for tipo, nome in [("reels", "Reels"), ("feed", "Feed (carrossel/educativo)"), ("story", "Stories")]:
        ps = [p for p in sem if (p["tipo"] == tipo if tipo != "feed" else p["tipo"] not in ("reels", "story"))]
        if not ps:
            continue
        soma = lambda k: sum(p["m"].get(k, 0) or 0 for p in ps)
        partes = [f"{soma('reach')} de alcance", f"{soma('views')} visualizações"]
        if tipo != "story":
            partes += [f"{soma('saved')} salvamentos", f"{soma('shares')} envios"]
        linhas.append(f"• {nome} ({len(ps)}): " + ", ".join(partes))
    top = sorted((p for p in sem if p["tipo"] != "story"), key=lambda p: (p["m"].get("views") or 0, p["m"].get("reach") or 0), reverse=True)
    if top:
        linhas += ["", "🏆 Mais vistos:"]
        for p in top[:3]:
            desc = p.get("termo") or p.get("nome") or p.get("tema") or p["tipo"]
            extra = f", {str(p['m']['ig_reels_avg_watch_time']).replace('.', ',')} s assistidos em média" if p["m"].get("ig_reels_avg_watch_time") else ""
            linhas.append(f"{p['data'][8:10]}/{p['data'][5:7]} {p['tipo']} “{desc}”: {p['m'].get('views', 0)} visualizações, "
                          f"{p['m'].get('reach', 0)} alcance, {p['m'].get('saved', 0)} salv., {p['m'].get('shares', 0)} envios{extra}")
    if not sem:
        linhas.append("Sem números desta semana ainda (a API pode estar sem a permissão de métricas).")
    return "\n".join(linhas)


def _telegram(txt):
    if os.environ.get("TELEGRAM_TOKEN") and os.environ.get("TELEGRAM_MEU_CHAT"):
        import telegram
        telegram.mensagem_para_mim(txt); return True
    return False


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    agora = datetime.now(BRT); st = _estado()
    if "relatorio" in sys.argv:
        txt = relatorio(st, agora.date()); print(txt); _telegram(txt); sys.exit(0)
    if not os.environ.get("IG_TOKEN"):
        print("Sem IG_TOKEN: nada a medir."); sys.exit(0)
    if "--forcar" not in sys.argv and (agora.hour < 20 or st.get("atualizado") == agora.date().isoformat()):
        sys.exit(0)
    st = atualizar(agora)
    # segunda à noite: resumo da semana anterior (segunda a domingo) no Telegram
    if agora.weekday() == 0 and st.get("relatorio_enviado") != agora.date().isoformat():
        txt = relatorio(st, agora.date() - timedelta(days=1)); print(txt)
        if _telegram(txt):
            st["relatorio_enviado"] = agora.date().isoformat(); _salvar(st)
