"""Radar "em alta": o que está vendendo mais AGORA, para a estratégia girar em torno disso.

Roda 1x por dia, junto com o catálogo (motor/catalogo.py). Três sinais, sem scraping:
1. Shopee "mais vendidos" oficial: API de afiliados, productOfferV2 com listType TOP_PERFORMING (sem palavra-chave).
2. Velocidade de vendas medida por nós: o catálogo guarda as vendas de cada produto por dia (data/vendas.json);
   quem mais vendeu nos últimos dias (diferença do contador) está em alta.
3. Lotes semanais de ML/Magalu/Amazon montados a partir das páginas "mais vendidos" das lojas (ver /lote-semanal).

Saída: data/alta.json
  {data, produtos:[{id, por_dia}], termos:[{termo, pontos}], novos_termos:[...]}
- produtos: viram selo "🔥 Em alta" no buscador e nas páginas por categoria (campo q=1 no catálogo).
- termos: sugestões do buscador e assunto do Instagram (motor/insta.py pode ler).
- novos_termos: produtos que estão bombando e o catálogo ainda não procura; entram na busca do catálogo
  no dia seguinte (até MAX_NOVOS), assim o site acompanha a tendência sozinho.
"""
import json, os, re, unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

BRT = timezone(timedelta(hours=-3))
SAIDA = "data/alta.json"
VENDAS = "data/vendas.json"
DIAS = 14
MAX_NOVOS = 20
LIGA = {"de", "da", "do", "das", "dos", "para", "com", "sem", "e", "em", "a", "o", "kit", "novo", "nova", "original",
        "promocao", "oferta", "premium", "unidades", "unidade", "pecas", "peca", "pcs", "cm", "ml", "kg", "g", "w", "v"}


def _norm(t):
    return unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()


def _palavras(t):
    return [w for w in re.findall(r"[a-z]+", _norm(t)) if len(w) > 2 and w not in LIGA]


LIGACAO = {"de", "da", "do"}


def termo_de(titulo):
    """As 2 primeiras palavras que dizem o que é o produto, do jeito que se fala:
    "Kit 2 Cortina De Luz…" -> "cortina de luz"; "Jogo De Lençol…" -> "jogo de lençol".
    Devolve (chave sem acento p/ agrupar, texto com acento p/ mostrar)."""
    out, chave = [], []
    for w in re.findall(r"[^\W\d_]+", (titulo or "").lower()):
        n = _norm(w)
        if n in LIGACAO and len(chave) == 1:
            out.append(w); continue
        if len(n) <= 2 or n in LIGA:
            if chave:
                break  # palavra solta no meio ("cortina 2 m luz"): para aqui
            continue
        out.append(w); chave.append(n)
        if len(chave) == 2:
            break
    while out and _norm(out[-1]) in LIGACAO:
        out.pop()
    return (" ".join(chave), " ".join(out)) if len(chave) == 2 else (None, None)


def top_shopee(paginas=2):
    """Lista oficial de mais vendidos da Shopee (programa de afiliados). Falhou = lista vazia."""
    import shopee
    itens = []
    for pg in range(1, paginas + 1):
        q = "{productOfferV2(listType:2,sortType:2,page:%d,limit:50){nodes{%s}}}" % (pg, shopee.CAMPOS)
        try:
            for n in shopee._chamar(q)["productOfferV2"]["nodes"]:
                itens.append({
                    "loja": "Shopee", "id": f"shopee-{n['itemId']}", "titulo": n["productName"],
                    "preco": float(n["priceMin"]), "desconto": int(float(n.get("priceDiscountRate") or 0)),
                    "comissao": float(n.get("commissionRate") or 0), "imagem": n["imageUrl"], "link": n["offerLink"],
                    "vendas": int(n.get("sales") or 0), "nota": float(n.get("ratingStar") or 0), "shop": n.get("shopName") or "",
                    "top": True,
                })
        except Exception as e:
            print("Em alta: lista de mais vendidos da Shopee falhou", e)
            break
    return itens


def registrar_vendas(por_id, hoje):
    """Guarda o contador de vendas de cada produto por dia (14 dias) e devolve o histórico."""
    try:
        hist = json.load(open(VENDAS, encoding="utf-8"))
    except Exception:
        hist = {}
    corte = (datetime.fromisoformat(hoje) - timedelta(days=DIAS)).date().isoformat()
    for pid, o in por_id.items():
        v = int(o.get("vendas") or 0)
        if v <= 0:
            continue
        serie = [x for x in hist.get(pid, []) if x[0] >= corte and x[0] != hoje]
        serie.append([hoje, v])
        hist[pid] = serie
    hist = {k: s for k, s in hist.items() if s and s[-1][0] >= corte}
    json.dump(hist, open(VENDAS, "w", encoding="utf-8"), separators=(",", ":"))
    return hist


def velocidade(serie, dias=7):
    """Vendas por dia nos últimos `dias` (diferença do contador). Precisa de 2 leituras com 1+ dia de intervalo."""
    if len(serie) < 2:
        return 0.0
    ult_d, ult_v = serie[-1]
    base = [x for x in serie[:-1] if (datetime.fromisoformat(ult_d) - datetime.fromisoformat(x[0])).days <= dias]
    if not base:
        return 0.0
    d0, v0 = base[0]
    dd = (datetime.fromisoformat(ult_d) - datetime.fromisoformat(d0)).days
    return max(0.0, (ult_v - v0) / dd) if dd > 0 else 0.0


def calcular(por_id, hist, termos_conhecidos, hoje, bloqueio=None):
    """Monta data/alta.json a partir do catálogo do dia (por_id) e do histórico de vendas."""
    rapidos = []
    for pid, serie in hist.items():
        o = por_id.get(pid)
        if not o or float(o.get("nota") or 0) < 4.5:
            continue
        vel = velocidade(serie)
        if vel > 0:
            rapidos.append((pid, vel))
    rapidos.sort(key=lambda x: -x[1])
    tops = [pid for pid, o in por_id.items() if o.get("top")]
    # em alta = os 60 que mais aceleraram + os mais vendidos oficiais da Shopee
    ids = [pid for pid, _ in rapidos[:60]]
    ids += [pid for pid in tops if pid not in ids][: max(0, 80 - len(ids))]
    vel_por = dict(rapidos)

    # termos em alta: as 2 primeiras palavras do título dizem o que é o produto ("fone bluetooth", "air fryer")
    pontos, jeito = Counter(), defaultdict(Counter)
    for pid in ids:
        chave, texto = termo_de(por_id[pid].get("titulo"))
        if chave:
            pontos[chave] += 1 + min(vel_por.get(pid, 0) / 50, 5)
            jeito[chave][texto] += 1
    conhecidos = {_norm(t) for t in termos_conhecidos}
    termos, primeiras = [], set()
    for t, p in pontos.most_common(40):  # um por assunto ("nivea creme" e "nivea locao" contam como um)
        if p >= 2 and t.split()[0] not in primeiras:
            primeiras.add(t.split()[0])
            termos.append({"termo": jeito[t].most_common(1)[0][0], "pontos": round(p, 1)})  # com acento e "de"
    import filtro
    novos = [t["termo"] for t in termos if _norm(t["termo"]) not in conhecidos
             and not any(_norm(t["termo"]) in c or c in _norm(t["termo"]) for c in conhecidos)
             and filtro.filtrar([{"titulo": t["termo"], "loja": "x"}], bloqueio)]
    saida = {"data": hoje, "produtos": [{"id": pid, "por_dia": round(vel_por.get(pid, 0), 1)} for pid in ids],
             "termos": termos[:15], "novos_termos": novos[:MAX_NOVOS],
             "fontes": {"shopee_top": len(tops), "acelerando": len(rapidos)}}
    json.dump(saida, open(SAIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"Em alta: {len(ids)} produtos ({len(tops)} da lista oficial da Shopee, {len(rapidos)} acelerando); "
          f"termos: {', '.join(t['termo'] for t in termos[:6])}; novos na busca: {len(novos[:MAX_NOVOS])}")
    return saida


def termos_extras():
    """Termos em alta que o catálogo deve procurar hoje (descobertos ontem)."""
    try:
        return json.load(open(SAIDA, encoding="utf-8")).get("novos_termos", [])
    except Exception:
        return []


def ids_em_alta():
    try:
        return {p["id"] for p in json.load(open(SAIDA, encoding="utf-8")).get("produtos", [])}
    except Exception:
        return set()
