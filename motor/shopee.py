"""Busca ofertas na API oficial de Afiliados da Shopee (Brasil)."""
import hashlib, json, os, re, time, urllib.request

ENDPOINT = "https://open-api.affiliate.shopee.com.br/graphql"
CAMPOS = "itemId productName priceMin priceMax priceDiscountRate commissionRate imageUrl offerLink shopName sales ratingStar"

def _chamar(query):
    app_id = os.environ["SHOPEE_APP_ID"].strip(); secret = os.environ["SHOPEE_SECRET"].strip()
    payload = json.dumps({"query": query}, separators=(",", ":"), ensure_ascii=False)
    ts = str(int(time.time()))
    assinatura = hashlib.sha256((app_id + ts + payload + secret).encode("utf-8")).hexdigest()
    req = urllib.request.Request(ENDPOINT, data=payload.encode("utf-8"), method="POST", headers={
        "Content-Type": "application/json",
        "Authorization": f"SHA256 Credential={app_id}, Timestamp={ts}, Signature={assinatura}",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        dados = json.load(r)
    if dados.get("errors"):
        raise RuntimeError(dados["errors"])
    return dados["data"]

def buscar(palavra, limite=30):
    """sortType 2 = mais vendidos."""
    q = "{productOfferV2(keyword:%s,sortType:2,page:1,limit:%d){nodes{%s}}}" % (json.dumps(palavra, ensure_ascii=False), limite, CAMPOS)
    for t in range(1, 4):  # a Shopee devolve "System Error 10000" à toa: tenta de novo
        try:
            return _ofertas(_chamar(q))
        except RuntimeError as e:
            if t == 3 or "10000" not in str(e):
                raise
            time.sleep(1.5 * t)


def buscar_categoria(cat_id, pagina=1, limite=50, tentativas=3):
    """Mais vendidos de uma categoria inteira da Shopee (productCatId; o número está no link: ...-cat.11059973).
    Tenta de novo no "System Error 10000", que a Shopee devolve à toa."""
    q = "{productOfferV2(productCatId:%d,sortType:2,page:%d,limit:%d){nodes{%s}}}" % (int(cat_id), pagina, limite, CAMPOS)
    for t in range(1, tentativas + 1):
        try:
            return _ofertas(_chamar(q))
        except RuntimeError as e:
            if t == tentativas or "10000" not in str(e):
                raise
            time.sleep(1.0 * t)


def categorias_de(palavra, limite=50):
    """Números de categoria (globais) que a API usa, tirados dos produtos de uma busca: {nivel1: quantos}."""
    q = "{productOfferV2(keyword:%s,sortType:2,page:1,limit:%d){nodes{itemId productCatIds}}}" % (json.dumps(palavra, ensure_ascii=False), limite)
    cont = {}
    for n in _chamar(q)["productOfferV2"]["nodes"]:
        ids = n.get("productCatIds") or []
        if ids:
            cont[ids[0]] = cont.get(ids[0], 0) + 1
    return cont


def _ofertas(d):
    ofertas = []
    for n in d["productOfferV2"]["nodes"]:
        ofertas.append({
            "loja": "Shopee",
            "id": f"shopee-{n['itemId']}",
            "titulo": n["productName"],
            "preco": float(n["priceMin"]),
            "desconto": int(float(n.get("priceDiscountRate") or 0)),
            "comissao": float(n.get("commissionRate") or 0),
            "imagem": n["imageUrl"],
            "link": n["offerLink"],
            "vendas": int(n.get("sales") or 0),
            "nota": float(n.get("ratingStar") or 0),
            "shop": n.get("shopName") or "",
        })
    return ofertas

def buscar_loja(shop_id, nome="Loja", maximo=200):
    """Todos os produtos de uma loja (ex.: a loja própria), com link direto para o produto."""
    campos = CAMPOS + " productLink"
    itens, pagina = [], 1
    while len(itens) < maximo:
        q = "{productOfferV2(shopId:%d,sortType:2,page:%d,limit:50){nodes{%s} pageInfo{hasNextPage}}}" % (int(shop_id), pagina, campos)
        d = _chamar(q)["productOfferV2"]
        for n in d["nodes"]:
            itens.append({
                "loja": nome, "id": f"casa-{n['itemId']}", "titulo": n["productName"],
                "preco": float(n["priceMin"]), "desconto": int(float(n.get("priceDiscountRate") or 0)),
                "imagem": n["imageUrl"],
                "link": n.get("productLink") or f"https://shopee.com.br/product/{int(shop_id)}/{n['itemId']}",
                "vendas": int(n.get("sales") or 0), "nota": float(n.get("ratingStar") or 0),
            })
        if not (d.get("pageInfo") or {}).get("hasNextPage"):
            break
        pagina += 1
    return itens

def link_rastreado(url, canal, *extras):
    """Gera link curto com subIds (canal + ex.: o post do Instagram), para medir de onde vêm as vendas.
    A Shopee só aceita letras e números no subId."""
    subs = [re.sub(r"[^A-Za-z0-9]", "", s)[:50] for s in (canal,) + extras if s]
    try:
        q = 'mutation{generateShortLink(input:{originUrl:%s,subIds:[%s]}){shortLink}}' % (json.dumps(url), ",".join(json.dumps(s) for s in subs))
        return _chamar(q)["generateShortLink"]["shortLink"] or url
    except Exception as e:
        print("Aviso: link rastreado falhou", canal, e)
        return url
