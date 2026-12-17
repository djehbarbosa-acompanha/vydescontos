"""Refaz só o catálogo do buscador (lotes novos, Shopee) + páginas do Google + aviso IndexNow, sem postar nada.
Uso: workflow "Catálogo agora" (manual), quando um lote novo precisa entrar no site no mesmo dia."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import catalogo, paginas, shopee, vyra

cfg = json.load(open("config.json", encoding="utf-8"))
hist = json.load(open("data/historico.json", encoding="utf-8")) if os.path.exists("data/historico.json") else {"vitrine": []}
loja_casa = []
lp = cfg.get("loja_propria") or {}
if lp.get("shop_id"):
    api_casa = []
    if os.environ.get("SHOPEE_APP_ID"):
        try:
            api_casa = shopee.buscar_loja(lp["shop_id"], lp.get("nome", "Loja"))
        except Exception as e:
            print("Aviso: loja própria (API) falhou", e)
    loja_casa = vyra.juntar(api_casa, vyra.carregar(lp["shop_id"], lp.get("nome", "Loja")))
catalogo.atualizar(cfg, hist.get("vitrine", []) + loja_casa)
paginas.gerar(cfg)
d = json.load(open("docs/catalogo.json", encoding="utf-8"))
from collections import Counter
print("Catálogo:", len(d["itens"]), "itens", dict(Counter(x["l"] for x in d["itens"])))
