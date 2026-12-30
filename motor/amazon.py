"""Ofertas da Amazon com o ID de associado (config.json -> amazon.tag).

Lotes em data/amazon/AAAA-MM-DD.csv (ponto e vírgula): titulo;asin;imagem;nota;vendas
Sem a Creators API (exige 10 vendas qualificadas em 30 dias), o site NÃO mostra preço nem
desconto da Amazon, conforme o Contrato Operacional: aparece "Ver preço na loja".
Esses itens vão só para a vitrine do site (não entram nas artes, Instagram ou Telegram).
"""
import csv, glob, os
from datetime import date, timedelta

DIAS_LOTE = 45  # sem preço no site, então o lote não envelhece como os outros


def carregar(cfg, pasta="data/amazon"):
    tag = ((cfg or {}).get("amazon") or {}).get("tag")
    if not tag:
        return []
    corte = (date.today() - timedelta(days=DIAS_LOTE)).isoformat()
    out, vistos = [], set()
    for arq in sorted(glob.glob(os.path.join(pasta, "*.csv")), reverse=True):
        if os.path.basename(arq)[:10] < corte:
            continue
        with open(arq, encoding="utf-8") as f:
            for l in csv.DictReader(f, delimiter=";"):
                asin = (l.get("asin") or "").strip()
                if not asin or asin in vistos or not l.get("titulo"):
                    continue
                vistos.add(asin)
                out.append({
                    "loja": "Amazon", "id": "amz-" + asin, "titulo": l["titulo"].strip(),
                    "preco": 0.0, "desconto": 0, "comissao": 0.0,
                    "imagem": (l.get("imagem") or "").strip(),
                    "link": f"https://www.amazon.com.br/dp/{asin}?tag={tag}",
                    "vendas": int(float(l.get("vendas") or 0)), "nota": float(l.get("nota") or 0),
                    "data": os.path.basename(arq)[:10],
                })
    return out
