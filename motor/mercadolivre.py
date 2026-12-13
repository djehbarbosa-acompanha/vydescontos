"""Ofertas do Mercado Livre com links do Gerador oficial de afiliados.

Arquivos (separados por ponto e vírgula), um por lote:
  data/ml/AAAA-MM-DD.csv  ->  titulo;preco;desconto;imagem;link;nota;vendas
  data/mercadolivre.csv   ->  lista manual antiga (mesmo formato, nota/vendas opcionais)
Também lê os lotes do Magalu (carregar_magalu).
Lotes com mais de DIAS_LOTE dias são ignorados, porque o preço do ML muda rápido.
"""
import csv, glob, hashlib, os
from datetime import date, timedelta

DIAS_LOTE = 7


def _url(v, base):
    v = (v or "").strip()
    return v if not v or v.startswith("http") else base + v


def _ler(caminho, loja="Mercado Livre", pre="ml-", base="", base_img=""):
    ofertas = []
    with open(caminho, encoding="utf-8") as f:
        for l in csv.DictReader(f, delimiter=";"):
            if not l.get("link") or not l.get("titulo"):
                continue
            try:
                ofertas.append({
                    "loja": loja,
                    "id": pre + hashlib.md5(l["link"].strip().encode()).hexdigest()[:12],
                    "titulo": l["titulo"].strip(),
                    "preco": float(str(l["preco"]).replace(",", ".")),
                    "desconto": int(float(l.get("desconto") or 0)),
                    "comissao": 0.0, "imagem": _url(l.get("imagem"), base_img), "link": _url(l["link"], base),
                    "vendas": int(float(l.get("vendas") or 0)), "nota": float(l.get("nota") or 0),
                })
            except ValueError:
                continue
    return ofertas


def carregar(caminho="data/mercadolivre.csv", pasta="data/ml", **kw):
    ofertas = _ler(caminho, **kw) if os.path.exists(caminho) else []
    corte = (date.today() - timedelta(days=DIAS_LOTE)).isoformat()
    for arq in sorted(glob.glob(os.path.join(pasta, "*.csv")), reverse=True):
        if os.path.basename(arq)[:10] >= corte:
            ofertas += _ler(arq, **kw)
    vistos, unicas = set(), []
    for o in ofertas:
        if o["id"] not in vistos:
            vistos.add(o["id"]); unicas.append(o)
    return unicas


def carregar_magalu(loja_mv="magazinein_2469289"):
    """Lotes do Influenciador Magalu em data/magalu/AAAA-MM-DD.csv (mesmo formato).
    O link pode vir só com o caminho do produto (slug/p/sku/cat/sub/): o prefixo da loja é posto aqui."""
    return carregar(caminho="data/magalu.csv", pasta="data/magalu", loja="Magalu", pre="mg-",
                    base=f"https://www.magazinevoce.com.br/{loja_mv}/",
                    base_img="https://a-static.mlcdn.com.br/400x400/")


def carregar_escolhidos():
    """Produtos da Shopee escolhidos à mão pela Djeh (link de afiliada s.shopee.com.br que ela gerou),
    em data/escolhidos/AAAA-MM-DD.csv, mesmo formato dos lotes. Valem DIAS_LOTE dias, como os lotes (o preço muda)."""
    return carregar(caminho="data/escolhidos.csv", pasta="data/escolhidos", loja="Shopee", pre="esc-")
