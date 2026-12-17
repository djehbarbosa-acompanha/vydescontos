"""Teste rápido: confere se a credencial da Shopee funciona, sem publicar nada."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import shopee

if os.environ.get("IG_TOKEN"):
    import ig
    tok = os.environ["IG_TOKEN"].strip()
    print("Token do Instagram:", "login do Instagram (IG...)" if tok.startswith("IG") else "login do Facebook (EAA...)",
          "| IG_USER_ID definido:", bool(os.environ.get("IG_USER_ID")))
    try:
        print("Instagram OK:", ig.get(ig.conta(), fields="id,username"))
    except Exception as e:
        print("Instagram recusou o token:", e)
else:
    print("IG_TOKEN não configurado.")

if os.environ.get("LOMADEE_API_KEY"):
    import json, urllib.request, urllib.parse
    for termo in ["air fryer", "tenis"]:
        try:
            req = urllib.request.Request("https://api.lomadee.com.br/affiliate/products?" + urllib.parse.urlencode({"search": termo, "limit": 5}),
                                         headers={"x-api-key": os.environ["LOMADEE_API_KEY"].strip(), "accept": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                d = json.load(r)
            print(f"Lomadee OK ({termo}): {d.get('count')} produtos")
            for p in d.get("data", [])[:5]:
                op = (p.get("options") or [{}])[0]; pr = (op.get("pricing") or [{}])[0]
                print("-", p.get("name", "")[:60], "| R$", (pr.get("price") or 0) / 100, "| de", (pr.get("listPrice") or 0) / 100, "|", (p.get("url") or "")[:60])
        except Exception as e:
            print("Lomadee erro:", termo, e)
else:
    print("LOMADEE_API_KEY não configurado.")

if not os.environ.get("SHOPEE_APP_ID") or not os.environ.get("SHOPEE_SECRET"):
    sys.exit("Faltam os Secrets SHOPEE_APP_ID e/ou SHOPEE_SECRET no GitHub.")
try:
    ofertas = shopee.buscar("garrafa térmica", limite=5)
except Exception as e:
    sys.exit(f"A Shopee recusou a conexão: {e}\nConfira se o App ID e o App Secret foram copiados sem espaços.")
print(f"Conexão OK: {len(ofertas)} ofertas recebidas.")
for o in ofertas:
    print(f"- {o['titulo'][:70]} | R$ {o['preco']:.2f} | {o['desconto']}% OFF | comissão {o['comissao']*100:.1f}%")
try:  # mais vendidos por categoria (catálogo): números globais tirados dos produtos
    cs = shopee.categorias_de("fone bluetooth"); cs.update(shopee.categorias_de("brinquedo infantil"))
    print("Categorias globais achadas:", cs)
    for cat in list(cs)[:2]:
        cats = shopee.buscar_categoria(cat, 1, limite=5)
        print(f"Categoria {cat}: {len(cats)} ofertas -", " / ".join(o["titulo"][:40] for o in cats[:3]))
except Exception as e:
    print("Aviso: busca por categoria falhou:", e)
if os.environ.get("TELEGRAM_TOKEN"):
    print("Telegram configurado.")
else:
    print("Telegram ainda não configurado (o motor só vai atualizar o site).")
