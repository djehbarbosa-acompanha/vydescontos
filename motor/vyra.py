"""Peças da loja própria (Vyra Semijoias) que a API de afiliados da Shopee não devolve.

A API (shopee.buscar_loja) só mostra produtos inscritos no Programa de Afiliados. Enquanto a Vyra não
estiver inscrita, a lista completa vem daqui:
  data/vyra.csv  ->  item_id;titulo;preco;imagem;desconto   (desconto opcional; ponto e vírgula)
item_id é o número no fim do link do produto: shopee.com.br/...-i.393802109.<item_id>
Link sempre direto, sem afiliada (regra do projeto)."""
import csv, os

ARQ = "data/vyra.csv"


def carregar(shop_id, nome="Vyra Semijoias", caminho=ARQ):
    if not os.path.exists(caminho):
        return []
    itens = []
    with open(caminho, encoding="utf-8") as f:
        for l in csv.DictReader(f, delimiter=";"):
            iid = (l.get("item_id") or "").strip()
            if not iid.isdigit() or not (l.get("titulo") or "").strip():
                continue
            try:
                preco = float(str(l.get("preco") or "0").replace(",", "."))
            except ValueError:
                continue
            if preco <= 0:
                continue
            itens.append({
                "loja": nome, "id": f"casa-{iid}", "titulo": l["titulo"].strip(), "preco": preco,
                "desconto": int(float(l.get("desconto") or 0)), "imagem": (l.get("imagem") or "").strip(),
                "link": f"https://shopee.com.br/product/{int(shop_id)}/{iid}", "vendas": 0, "nota": 0,
            })
    return itens


def juntar(api, lista):
    """API primeiro (preço mais novo); a lista completa as peças que a API não trouxe."""
    vistos = {o["id"] for o in api}
    return api + [o for o in lista if o["id"] not in vistos]
