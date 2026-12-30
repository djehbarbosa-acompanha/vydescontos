"""Motor de ofertas: busca, escolhe, gera artes, publica no Telegram, manda o resumo para você e atualiza o site.
Instagram e Pinterest são publicados depois, por social.py, quando as artes já estão públicas."""
import json, os, random, sys
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(__file__))
import shopee, mercadolivre, telegram, vitrine, cards, filtro

BRT = timezone(timedelta(hours=-3))
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(RAIZ)
cfg = json.load(open("config.json", encoding="utf-8"))
HIST = "data/historico.json"
hist = json.load(open(HIST)) if os.path.exists(HIST) else {"publicadas": {}, "vitrine": []}
agora = datetime.now(timezone.utc); hoje = datetime.now(BRT).date()
limite = agora - timedelta(days=cfg["dias_sem_repetir"])
recentes = {k for k, v in hist["publicadas"].items() if datetime.fromisoformat(v) > limite}
os.makedirs("docs/cards", exist_ok=True)
tem_shopee = bool(os.environ.get("SHOPEE_APP_ID"))

# 0. Campanha do período (Black Friday, Natal, 12.12...): reforça as palavras e a chamada
campanha = next((c for c in cfg.get("campanhas", []) if c["inicio"] <= hoje.isoformat() <= c["fim"]), None)
palavras = random.sample(cfg["palavras_chave"], min(4, len(cfg["palavras_chave"])))
ganho_pal = cfg.get("palavras_ganho", [])  # produtos de valor maior: metade das buscas de cada rodada
if ganho_pal and not campanha:
    palavras = random.sample(ganho_pal, min(2, len(ganho_pal))) + palavras[:2]
if campanha:
    palavras = random.sample(campanha["palavras"], min(2, len(campanha["palavras"]))) + palavras[:2]
    print("Campanha ativa:", campanha["nome"])

# 1. Coleta
candidatas = []
for p in palavras if tem_shopee else []:
    try:
        candidatas += shopee.buscar(p)
    except Exception as e:
        print("Erro Shopee", p, e)
candidatas += mercadolivre.carregar()
try:
    candidatas += mercadolivre.carregar_magalu(cfg.get("magalu", {}).get("loja", "magazinein_2469289"))
except Exception as e:
    print("Aviso: Magalu falhou", e)

# 2. Filtro e pontuação (desconto, comissão e popularidade)
boas = [o for o in candidatas if o["id"] not in recentes and (
    o["loja"] != "Shopee" or (o["desconto"] >= cfg["desconto_minimo"] and o["nota"] >= cfg["nota_minima"] and o["vendas"] >= cfg["vendas_minimas"]))]
boas = filtro.filtrar(boas, cfg.get("bloqueio_replicas"))
vistas = set(); unicas = []
for o in boas:
    if o["id"] not in vistas:
        vistas.add(o["id"]); unicas.append(o)
# desconto (até 60), comissão estimada em reais (até R$ 30) e popularidade
unicas.sort(key=lambda o: (min(o["desconto"], 60) + min(filtro.ganho(o), 30) * 2.5 + min(o["vendas"], 5000) / 250), reverse=True)
# Reserva vagas para o Mercado Livre (lotes do Gerador oficial em data/ml)
ml_reserva = [o for o in unicas if o["loja"] == "Mercado Livre"][: cfg.get("ml_por_rodada", 2)]
ml_reserva += [o for o in unicas if o["loja"] == "Magalu"][: cfg.get("magalu_por_rodada", 2)]
escolhidas = (ml_reserva + [o for o in unicas if o not in ml_reserva])[: cfg["ofertas_por_rodada"]]
# Destaques (canal do Telegram, resumo e Pinterest): poucas e de lojas diferentes, para não virar spam
def _destaques(lista, n):
    por_loja = {}
    for o in sorted(lista, key=lambda o: unicas.index(o)):
        por_loja.setdefault(o["loja"], []).append(o)
    saida = []
    while len(saida) < n and any(por_loja.values()):
        for fila in por_loja.values():
            if fila and len(saida) < n:
                saida.append(fila.pop(0))
    return saida
destaques = _destaques(escolhidas, cfg.get("destaques_por_rodada", 4))

# 3. Links rastreados por canal (subId) e artes
canais = ["telegram", "whatsapp", "instagram", "pinterest", "site"]
for o in escolhidas:
    o["links"] = {c: (shopee.link_rastreado(o["link"], c) if o["loja"] == "Shopee" and tem_shopee else o["link"]) for c in canais}
    o["data"] = hoje.isoformat()
    o["card"] = f"docs/cards/{o['id']}.jpg"
    try:
        cards.card(o, cfg["marca"], o["card"])
    except Exception as e:
        print("Erro arte", e); o["card"] = None
chamada = campanha["chamada"] if campanha else cfg["instagram_chamada"]
cards.capa(chamada, hoje.strftime("%d/%m"), cfg["marca"], "docs/cards/capa.jpg")

# 4. Telegram (canal: só os destaques) e resumo para você
for o in escolhidas:
    hist["publicadas"][o["id"]] = agora.isoformat()
    print("Selecionada:", o["loja"], o["titulo"][:60])
for o in destaques:
    try:
        if os.environ.get("TELEGRAM_TOKEN") and os.environ.get("TELEGRAM_CANAL"):
            telegram.publicar(o, cfg["aviso_afiliado"])
    except Exception as e:
        print("Erro Telegram", e)
try:
    telegram.resumo_para_mim(destaques, campanha["nome"] if campanha else None)
except Exception as e:
    print("Erro resumo", e)

# 5. Vitrine, histórico, rodada e limpeza de artes antigas
for o in escolhidas:
    o["link_vitrine"] = o["links"]["site"]
# Validade: oferta velha sai da vitrine (o preço pode ter mudado). Shopee 3 dias; lotes ML/Magalu/Amazon 7 dias.
validade = cfg.get("validade_dias", {"Shopee": 3, "padrao": 7})
def _valida(v):
    dias = validade.get(v["loja"], validade.get("padrao", 7))
    ref = v.get("data_lote") or v.get("data")  # lote: conta do dia em que o preço foi conferido
    return bool(ref) and (hoje - datetime.fromisoformat(ref).date()).days < dias
ids_novas = {e["id"] for e in escolhidas}
antigas = [v for v in filtro.filtrar(hist["vitrine"], cfg.get("bloqueio_replicas")) if v["id"] not in ids_novas]
vencidas = [v for v in antigas if not _valida(v)]
hist["vitrine"] = (escolhidas + [v for v in antigas if _valida(v)])[: cfg.get("vitrine_max", 150)]
print(f"Vitrine: {len(escolhidas)} novas, {len(vencidas)} vencidas saíram")
hist["publicadas"] = {k: v for k, v in hist["publicadas"].items() if datetime.fromisoformat(v) > agora - timedelta(days=30)}
json.dump(hist, open(HIST, "w"), ensure_ascii=False, indent=1)
json.dump({"ofertas": [o for o in destaques if o.get("card")]}, open("data/rodada.json", "w"), ensure_ascii=False, indent=1)
manter = {v.get("card") for v in hist["vitrine"]} | {"docs/cards/capa.jpg"}
for f in os.listdir("docs/cards"):
    if f"docs/cards/{f}" not in manter:
        os.remove(f"docs/cards/{f}")
# Amazon (sem preço até liberar a Creators API): entra só na vitrine do site
try:
    import amazon
    ids_vitrine = {v["id"] for v in hist["vitrine"]}
    novos_amz = [a for a in amazon.carregar(cfg) if a["id"] not in ids_vitrine]
    for a in novos_amz:
        a["link_vitrine"] = a["link"]; a["data"] = hoje.isoformat()
    hist["vitrine"] = (hist["vitrine"] + novos_amz)[: cfg.get("vitrine_max", 150) + 20]
    print(f"Amazon: {len(novos_amz)} novas na vitrine")
except Exception as e:
    print("Aviso: Amazon falhou", e)
# Loja própria (Vyra): API de afiliados + lista data/vyra.csv (a API só traz peças inscritas no Programa de Afiliados)
loja_casa = []
lp = cfg.get("loja_propria") or {}
if lp.get("shop_id"):
    import vyra
    api_casa = []
    if os.environ.get("SHOPEE_APP_ID"):
        try:
            api_casa = shopee.buscar_loja(lp["shop_id"], lp.get("nome", "Loja"))
        except Exception as e:
            print("Aviso: loja própria (API) falhou", e)
    lista_casa = vyra.carregar(lp["shop_id"], lp.get("nome", "Loja"))
    loja_casa = vyra.juntar(api_casa, lista_casa)
    print(f"Loja própria: {len(loja_casa)} produtos ({len(api_casa)} pela API, {len(lista_casa)} na lista)")
# Buscador: catálogo amplo + histórico próprio de preços (1x por dia, a partir das 6h)
try:
    import catalogo
    if catalogo.precisa_atualizar() or os.environ.get("FORCAR_CATALOGO"):
        catalogo.atualizar(cfg, hist["vitrine"] + loja_casa)
        import paginas  # páginas por categoria (Google) + sitemap, com o catálogo novo
        paginas.gerar(cfg)
except Exception as e:
    print("Aviso: catálogo falhou", e)
vitrine.gerar(hist["vitrine"], cfg, loja=loja_casa)
print(f"{len(escolhidas)} ofertas na rodada; vitrine com {len(hist['vitrine'])} itens.")
