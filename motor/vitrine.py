"""Gera a vitrine de ofertas (docs/index.html), publicada pelo GitHub Pages em vydescontos.com.br."""
import html, json, re, unicodedata
from datetime import datetime, timezone, timedelta

BRT = timezone(timedelta(hours=-3))
DIAS_NO_AR = 10
HORARIOS = [8, 12, 19]
LOGO = "data:image/jpeg;base64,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"

CATEGORIAS = [
    ("beleza", "Beleza e cuidados", "✦", ["maquiagem", "pincel", "pinceis", "batom", "gloss", "blush", "cilios", "serum", "skincare", "protetor solar",
                          "perfume", "creme", "hidratante", "cabelo", "escova secadora", "chapinha", "unha", "esmalte", "iluminador", "base ", "splash", "cleanser", "essence", "lifting", "facial", "massageador"]),
    ("tech", "Eletrônicos", "⌁", ["fone", "bluetooth", "smartwatch", "smart watch", "celular", "carregador", "cabo", "caixa de som",
                             "led", "usb", "eletronico", "mouse", "teclado", "camera", "rastreador", "gps", "bateria", "cr2032", "pilha"]),
    ("casa", "Casa e cozinha", "⌂", ["organizador", "cozinha", "utilidade", "luminaria", "garrafa", "air fryer", "fritadeira", "panela", "toalha", "cama",
                      "decoracao", "tapete", "pote", "repelente", "limpeza", "banheiro", "ferramenta", "alicate", "forma"]),
    ("moda", "Moda e acessórios", "◇", ["vestido", "conjunto", "camiseta", "blusa", "calca", "bolsa", "tenis", "sandalia", "chinelo", "saia",
                      "jaqueta", "short", "bone", "oculos", "relogio", "brinco", "colar", "pulseira", "semijoia"]),
    ("infantil", "Infantil", "◎", ["infantil", "crianca", "bebe", "brinquedo", "educativo", "menino", "menina", "escolar", "mochila"]),
    ("pet", "Pet", "◉", ["pet", "cachorro", "gato", "coleira", "racao", "arranhador"]),
    ("saude", "Saúde e fitness", "✚", ["creatina", "whey", "suplemento", "vitamina", "academia", "fitness", "yoga"]),
    ("presentes", "Presentes e festas", "❖", ["kit", "presente", "natal", "papai noel", "caixa presente", "festa"]),
]
OUTROS = ("outros", "Outros achados", "•")


def _norm(t):
    return unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()


def categoria(titulo):
    t = _norm(titulo)
    for chave, _, _, palavras in CATEGORIAS:
        if any(re.search(r"(?<![a-z])" + re.escape(p.strip()) + r"(?![a-z])", t) for p in palavras):
            return chave
    return "outros"


def _item(o, hoje):
    d = int(o.get("desconto") or 0)
    preco = float(o["preco"])
    antigo = round(preco / (1 - d / 100), 2) if 0 < d < 95 else None
    return {
        "id": o["id"], "t": o["titulo"][:110], "p": preco, "a": antigo, "d": d,
        "n": o.get("nota") or 0, "v": int(o.get("vendas") or 0), "l": o.get("loja") or "",
        "img": o.get("imagem") or "", "url": o.get("link_vitrine") or o["link"],
        "c": categoria(o["titulo"]), "dt": o.get("data") or hoje,
    }


def gerar(ofertas, cfg, caminho="docs/index.html", loja=None):
    agora = datetime.now(BRT)
    hoje = agora.date().isoformat()
    corte = (agora.date() - timedelta(days=DIAS_NO_AR)).isoformat()
    ofertas = [o for o in ofertas if (o.get("data") or hoje) >= corte][:120]
    itens = [_item(o, hoje) for o in ofertas]
    cats = [{"k": k, "n": n, "i": i} for k, n, i, _ in CATEGORIAS] + [{"k": OUTROS[0], "n": OUTROS[1], "i": OUTROS[2]}]
    prox = next((h for h in HORARIOS if h > agora.hour), HORARIOS[0])
    prox_txt = f"hoje às {prox}h" if prox > agora.hour else f"amanhã às {prox}h"
    maior = max([i["d"] for i in itens] or [0])
    novas = sum(1 for i in itens if i["dt"] == hoje)
    marca = html.escape(cfg["marca"])
    insta = html.escape(cfg.get("instagram_url", "https://www.instagram.com/vydescontos/"))
    tele = cfg.get("telegram_url", "")
    botao_tele = f'<a class="btn ghost" href="{html.escape(tele)}" target="_blank" rel="noopener">Canal no Telegram</a>' if tele else ""
    lp = cfg.get("loja_propria") or {}
    casa = []
    for o in (loja or []):
        it = _item(o, hoje); it["c"] = "nossaloja"; it["casa"] = 1; casa.append(it)
    if casa:
        cats = [{"k": "nossaloja", "n": lp.get("titulo", "Nossa loja"), "i": "✧"}] + cats
    dados = json.dumps({"itens": itens + casa, "cats": cats, "hoje": hoje, "nota_casa": lp.get("nota", "")}, ensure_ascii=False).replace("</", "<\\/")
    aviso = html.escape(cfg["aviso_afiliado"])
    pagina = PAGINA
    for k, v in {
        "__MARCA__": marca, "__LOGO__": LOGO, "__INSTA__": insta, "__TELE__": botao_tele,
        "__TOTAL__": str(len(itens)), "__MAIOR__": str(maior), "__NOVAS__": str(novas),
        "__ATUAL__": agora.strftime("%d/%m às %H:%M"), "__PROX__": prox_txt, "__DIAS__": str(DIAS_NO_AR),
        "__HORAS__": ", ".join(f"{h}h" for h in HORARIOS[:-1]) + f" e {HORARIOS[-1]}h",
        "__AVISO__": aviso, "__ANO__": str(agora.year), "__DADOS__": dados, "__VER__": agora.strftime("%Y%m%d%H"),
    }.items():
        pagina = pagina.replace(k, v)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(pagina)
    try:
        import og
        og.gerar(ofertas, caminho.replace("index.html", "og.jpg"))
    except Exception as e:
        print("Erro capa og", e)


PAGINA = r'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__MARCA__ · Ofertas monitoradas em tempo real</title>
<meta name="description" content="Vydescontos monitora milhares de produtos todos os dias e mostra só as ofertas com desconto real, boa avaliação e muitas vendas.">
<meta property="og:title" content="Vydescontos · Só oferta com desconto real"><meta property="og:description" content="Até -__MAIOR__% hoje. Ofertas da Shopee e do Mercado Livre filtradas por nota, vendas e preço, atualizadas 3x ao dia."><meta property="og:site_name" content="Vydescontos"><meta property="og:type" content="website"><meta property="og:locale" content="pt_BR">
<meta property="og:image" content="https://vydescontos.com.br/og.jpg?v=__VER__"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image"><meta property="og:url" content="https://vydescontos.com.br/">
<meta name="theme-color" content="#070b10"><link rel="icon" href="__LOGO__">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap" rel="stylesheet">
<style>
:root{--bg:#070b10;--s1:#0d131b;--s2:#121a24;--bd:#1c2733;--bd2:#2a3847;--tx:#e8eef4;--mu:#8a98a8;--c1:#22d3ee;--c2:#a3e635;--hot:#ff5c39;--gold:#f5c451}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--tx);font-family:Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;-webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration:none}button{font:inherit;color:inherit;cursor:pointer}
.mono{font-family:"JetBrains Mono",ui-monospace,monospace}
.wrap{max-width:1240px;margin:0 auto;padding:0 20px}
/* topo */
.top{position:sticky;top:0;z-index:30;background:rgba(7,11,16,.78);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);border-bottom:1px solid var(--bd)}
.top .wrap{display:flex;align-items:center;gap:14px;height:62px}
.brand{display:flex;align-items:center;gap:10px;font-weight:800;font-size:19px;letter-spacing:-.3px}
.brand img{width:32px;height:32px;border-radius:9px}
.brand span{background:linear-gradient(90deg,var(--c1),var(--c2));-webkit-background-clip:text;background-clip:text;color:transparent}
.live{display:flex;align-items:center;gap:8px;font-size:12px;color:var(--mu);margin-left:8px}
.dot{width:8px;height:8px;border-radius:50%;background:var(--c2);box-shadow:0 0 0 0 rgba(163,230,53,.6);animation:p 2s infinite}
@keyframes p{70%{box-shadow:0 0 0 8px rgba(163,230,53,0)}100%{box-shadow:0 0 0 0 rgba(163,230,53,0)}}
.top nav{margin-left:auto;display:flex;gap:6px}
.top nav a,.top nav button{font-size:13px;color:var(--mu);padding:8px 12px;border-radius:9px;border:1px solid transparent;background:none}
.top nav a:hover,.top nav button:hover{color:var(--tx);background:var(--s1)}
.top nav .sv{border-color:var(--bd2);color:var(--tx)}
.sv b{display:inline-block;min-width:18px;padding:0 5px;margin-left:4px;border-radius:9px;background:var(--c2);color:#0b1200;font-size:11px}
.casa-sec{border:1px solid rgba(245,196,81,.35);border-radius:18px;padding:16px;background:linear-gradient(180deg,rgba(245,196,81,.06),transparent)}.casa{color:var(--gold);font-size:12px;margin-left:auto}
/* hero */
.hero{position:relative;overflow:hidden;border-bottom:1px solid var(--bd)}
.hero:before{content:"";position:absolute;inset:0;background-image:linear-gradient(var(--bd) 1px,transparent 1px),linear-gradient(90deg,var(--bd) 1px,transparent 1px);background-size:44px 44px;mask-image:radial-gradient(ellipse 70% 80% at 50% 0%,#000 30%,transparent 75%);-webkit-mask-image:radial-gradient(ellipse 70% 80% at 50% 0%,#000 30%,transparent 75%);opacity:.55}
.hero:after{content:"";position:absolute;width:640px;height:640px;left:50%;top:-360px;transform:translateX(-50%);background:radial-gradient(circle,rgba(34,211,238,.22),rgba(163,230,53,.08) 45%,transparent 70%)}
.hero .wrap{position:relative;z-index:1;padding:64px 20px 56px;text-align:center}
.tag{display:inline-flex;align-items:center;gap:8px;font-size:12px;color:var(--c1);border:1px solid rgba(34,211,238,.35);background:rgba(34,211,238,.07);padding:6px 12px;border-radius:30px}
h1{font-size:clamp(32px,5.6vw,58px);line-height:1.04;letter-spacing:-1.6px;margin:18px auto 0;max-width:860px;font-weight:800}
h1 em{font-style:normal;background:linear-gradient(90deg,var(--c1),var(--c2));-webkit-background-clip:text;background-clip:text;color:transparent}
.sub{color:var(--mu);font-size:17px;max-width:620px;margin:16px auto 0;line-height:1.55}
.ctas{display:flex;gap:10px;justify-content:center;flex-wrap:wrap;margin-top:26px}
.btn{display:inline-flex;align-items:center;gap:8px;padding:13px 20px;border-radius:12px;font-weight:700;font-size:14px;border:1px solid transparent}
.btn.pri{background:linear-gradient(90deg,var(--c1),var(--c2));color:#06121a}
.btn.ghost{border-color:var(--bd2);background:var(--s1)}
.btn.ghost:hover{border-color:var(--c1)}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:1px;background:var(--bd);border:1px solid var(--bd);border-radius:16px;overflow:hidden;max-width:860px;margin:40px auto 0}
.kpi{background:var(--s1);padding:18px 12px}
.kpi b{display:block;font-size:26px;font-weight:700}.kpi small{color:var(--mu);font-size:12px}
.kpi:nth-child(2) b{color:var(--c2)}
/* regra */
.regra{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:34px 0 8px}
.r{background:var(--s1);border:1px solid var(--bd);border-radius:16px;padding:18px;display:flex;gap:14px}
.r i{flex:none;width:38px;height:38px;border-radius:10px;display:grid;place-items:center;font-style:normal;font-size:18px;background:rgba(34,211,238,.1);color:var(--c1);border:1px solid rgba(34,211,238,.25)}
.r b{font-size:14px}.r p{margin:4px 0 0;color:var(--mu);font-size:13px;line-height:1.5}
.r.alerta i{background:rgba(245,196,81,.1);color:var(--gold);border-color:rgba(245,196,81,.3)}
/* barra de filtros */
.bar{position:sticky;top:62px;z-index:20;background:rgba(7,11,16,.92);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);padding:14px 0 12px;margin-top:22px;border-bottom:1px solid var(--bd)}
.row{display:flex;gap:10px;align-items:center}
.search{flex:1;display:flex;align-items:center;gap:10px;background:var(--s1);border:1px solid var(--bd2);border-radius:12px;padding:0 14px}
.search:focus-within{border-color:var(--c1);box-shadow:0 0 0 3px rgba(34,211,238,.15)}
.search input{flex:1;background:none;border:0;outline:0;color:var(--tx);font-size:15px;padding:13px 0}
.search svg{opacity:.6}
select{background:var(--s1);border:1px solid var(--bd2);color:var(--tx);border-radius:12px;padding:12px;font-size:14px}
.chips{display:flex;gap:8px;overflow-x:auto;margin-top:12px;scrollbar-width:none}.chips::-webkit-scrollbar{display:none}
.chip{white-space:nowrap;background:var(--s1);border:1px solid var(--bd);border-radius:30px;padding:8px 14px;font-size:13px;color:var(--mu)}
.chip:hover{color:var(--tx);border-color:var(--bd2)}
.chip.on{color:#06121a;background:var(--tx);border-color:var(--tx);font-weight:600}
.chip .ct{opacity:.6;margin-left:4px;font-size:11px}
.chips.preco .chip.on{background:var(--c2);border-color:var(--c2)}
/* seções */
section.cat{padding-top:34px;scroll-margin-top:200px}
.sh{display:flex;align-items:baseline;gap:12px;margin-bottom:14px}
.sh h2{margin:0;font-size:21px;letter-spacing:-.4px}
.sh .ico{color:var(--c1);margin-right:4px}
.sh small{color:var(--mu);font-size:13px}
.sh button{margin-left:auto;background:none;border:0;color:var(--c1);font-size:13px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(205px,1fr));gap:14px}
.card{position:relative;background:var(--s1);border:1px solid var(--bd);border-radius:16px;overflow:hidden;display:flex;flex-direction:column;transition:border-color .15s,transform .15s}
.card:hover{border-color:var(--bd2);transform:translateY(-2px)}
.ph{position:relative;aspect-ratio:1;background:#fff}
.ph img{width:100%;height:100%;object-fit:cover;display:block}
.off{position:absolute;left:10px;top:10px;background:var(--hot);color:#fff;font-weight:800;font-size:13px;padding:4px 8px;border-radius:8px}
.new{position:absolute;left:10px;bottom:10px;background:rgba(7,11,16,.85);color:var(--c2);font-size:11px;font-weight:700;padding:4px 8px;border-radius:7px;border:1px solid rgba(163,230,53,.35)}
.fav{position:absolute;right:10px;top:10px;width:34px;height:34px;border-radius:50%;border:0;background:rgba(7,11,16,.75);color:#fff;font-size:17px;display:grid;place-items:center}
.fav.on{background:var(--hot)}
.bd{padding:12px 13px 14px;display:flex;flex-direction:column;gap:6px;flex:1}
.meta{display:flex;justify-content:space-between;font-size:11px;color:var(--mu)}
.meta .st{color:var(--gold)}
.tt{font-size:13.5px;line-height:1.38;margin:0;color:#cfd8e2;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;min-height:37px}
.pr{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap}
.pr b{font-size:21px;letter-spacing:-.5px}.pr s{color:var(--mu);font-size:12px}
.eco{font-size:11px;color:var(--c2)}
.ft{display:flex;flex-wrap:wrap;gap:2px 8px;justify-content:space-between;font-size:11px;color:var(--mu);margin-top:auto;padding-top:6px;border-top:1px dashed var(--bd)}
.go{margin-top:8px;display:flex;justify-content:center;align-items:center;gap:6px;background:var(--s2);border:1px solid var(--bd2);border-radius:10px;padding:10px;font-size:13px;font-weight:700}
.card:hover .go{background:linear-gradient(90deg,var(--c1),var(--c2));color:#06121a;border-color:transparent}
.card.velho{opacity:.82}
.vazio{text-align:center;color:var(--mu);padding:60px 0;display:none}
.notice{background:rgba(245,196,81,.07);border:1px solid rgba(245,196,81,.3);color:#f3dfa6;padding:12px 14px;border-radius:12px;font-size:13px;margin-bottom:14px}
/* como funciona + rodapé */
.how{margin:70px 0 0;padding:40px 0;border-top:1px solid var(--bd)}
.how h2{font-size:26px;letter-spacing:-.6px;margin:0 0 6px}
.how>p{color:var(--mu);margin:0 0 22px}
.steps{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}
.step{background:var(--s1);border:1px solid var(--bd);border-radius:16px;padding:18px}
.step .n{font-size:12px;color:var(--c1)}
.step b{display:block;margin-top:8px}.step p{color:var(--mu);font-size:13px;line-height:1.5;margin:6px 0 0}
footer{border-top:1px solid var(--bd);margin-top:40px;padding:28px 0 40px;color:var(--mu);font-size:12px;line-height:1.7}
footer .wrap{display:flex;gap:20px;justify-content:space-between;flex-wrap:wrap}
.toast{position:fixed;left:50%;bottom:24px;transform:translateX(-50%) translateY(120px);background:var(--tx);color:#06121a;font-weight:600;font-size:14px;padding:12px 18px;border-radius:12px;transition:transform .25s;z-index:50}
.toast.on{transform:translateX(-50%) translateY(0)}
@media(max-width:900px){.regra{grid-template-columns:1fr}.steps{grid-template-columns:1fr 1fr}.live{display:none}}
@media(max-width:560px){.wrap{padding:0 14px}.top nav a{display:none}.kpis{grid-template-columns:1fr 1fr}.grid{grid-template-columns:1fr 1fr;gap:10px}.bd{padding:10px}.pr b{font-size:18px}.steps{grid-template-columns:1fr}.hero .wrap{padding:44px 14px 40px}.row select{max-width:130px}.bar{top:62px}}
</style></head><body>
<header class="top"><div class="wrap">
<a class="brand" href="#"><img src="__LOGO__" alt="">Vy<span>descontos</span></a>
<div class="live"><span class="dot"></span><span>Atualizado __ATUAL__ · próxima atualização __PROX__</span></div>
<nav><a href="#ofertas">Ofertas</a><a href="#como">Como funciona</a><button class="sv" id="btnSalvos">♡ Salvos<b id="nSalvos">0</b></button></nav>
</div></header>

<section class="hero"><div class="wrap">
<span class="tag"><span class="dot"></span> Monitoramento automático de preços</span>
<h1>Só oferta com <em>desconto real</em>.<br>Filtrada por dados, não por achismo.</h1>
<p class="sub">Nosso sistema analisa milhares de produtos por dia na Shopee e no Mercado Livre e mostra só o que tem desconto de verdade, boa avaliação e muitas vendas.</p>
<div class="ctas"><a class="btn pri" href="#ofertas">Ver ofertas de hoje →</a><a class="btn ghost" href="__INSTA__" target="_blank" rel="noopener">Seguir @vydescontos</a>__TELE__</div>
<div class="kpis mono">
<div class="kpi"><b>__TOTAL__</b><small>ofertas no ar</small></div>
<div class="kpi"><b>-__MAIOR__%</b><small>maior desconto</small></div>
<div class="kpi"><b>__NOVAS__</b><small>novas hoje</small></div>
<div class="kpi"><b>3x</b><small>atualizações por dia</small></div>
</div></div></section>

<main class="wrap" id="ofertas">
<div class="regra">
<div class="r"><i>↻</i><div><b>Atualiza 3x por dia</b><p>Novas ofertas entram às __HORAS__. As mais recentes aparecem primeiro, com o selo "Novo hoje".</p></div></div>
<div class="r alerta"><i>⏱</i><div><b>Preço e estoque mudam rápido</b><p>Cada oferta fica no site por até __DIAS__ dias, mas a loja pode encerrar a promoção antes. O preço que vale é o da loja.</p></div></div>
<div class="r"><i>♡</i><div><b>Gostou? Salve para depois</b><p>Toque no coração e a oferta fica guardada em "Salvos" neste aparelho, mesmo que saia da vitrine.</p></div></div>
</div>

<div class="bar"><div class="row">
<label class="search"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><input id="q" type="search" placeholder="Buscar: fone, perfume, air fryer..." autocomplete="off"></label>
<select id="ord"><option value="rel">Mais relevantes</option><option value="off">Maior desconto</option><option value="vend">Mais vendidos</option><option value="menor">Menor preço</option><option value="novo">Mais recentes</option></select>
</div>
<div class="chips" id="cats"></div>
<div class="chips preco" id="precos"></div>
</div>

<div id="lista"></div>
<p class="vazio" id="vazio">Nenhuma oferta encontrada com esses filtros.</p>

<section class="how" id="como"><h2>Como o Vydescontos funciona</h2><p>Transparência total: veja como escolhemos cada oferta.</p>
<div class="steps">
<div class="step"><span class="n mono">01 / COLETA</span><b>Busca automática</b><p>Três vezes por dia o sistema consulta milhares de produtos nas lojas parceiras.</p></div>
<div class="step"><span class="n mono">02 / FILTRO</span><b>Critérios mínimos</b><p>Só passa o que tem desconto de pelo menos 20%, nota 4,6 ou mais e pelo menos 100 vendas.</p></div>
<div class="step"><span class="n mono">03 / SEGURANÇA</span><b>Sem réplicas</b><p>Bloqueamos anúncios de réplicas e de marcas vendidas por lojas não oficiais.</p></div>
<div class="step"><span class="n mono">04 / COMPRA</span><b>Direto na loja</b><p>Você compra no site da loja, com a garantia e a política de troca de sempre.</p></div>
</div></section>
</main>

<footer><div class="wrap"><div><b style="color:var(--tx)">Vydescontos</b> © __ANO__ · Ofertas monitoradas automaticamente.</div>
<div style="max-width:640px">__AVISO__ Preços, cupons e estoque são definidos pelas lojas e podem mudar a qualquer momento.</div></div></footer>
<div class="toast" id="toast"></div>

<script>
const D=__DADOS__;
const fmt=v=>'R$ '+v.toFixed(2).replace('.',',').replace(/\B(?=(\d{3})+(?!\d))/g,'.');
const norm=s=>(s||'').normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase();
const vend=n=>n>=1000?('+'+(n/1000).toFixed(1).replace('.0','').replace('.',',')+' mil vendidos'):(n?'+'+n+' vendidos':'');
const dia=s=>s.slice(8,10)+'/'+s.slice(5,7);
const FX=[{k:'todos',n:'Qualquer preço'},{k:'20',n:'Até R$ 20',f:p=>p<=20},{k:'50',n:'R$ 20 a 50',f:p=>p>20&&p<=50},{k:'100',n:'R$ 50 a 100',f:p=>p>50&&p<=100},{k:'mais',n:'Acima de R$ 100',f:p=>p>100}];
let st={cat:'todos',preco:'todos',q:'',ord:'rel',salvos:false};
let sav={};try{sav=JSON.parse(localStorage.getItem('vy_salvos')||'{}')}catch(e){}
const guardar=()=>{try{localStorage.setItem('vy_salvos',JSON.stringify(sav))}catch(e){}document.getElementById('nSalvos').textContent=Object.keys(sav).length;};
const toast=t=>{const e=document.getElementById('toast');e.textContent=t;e.classList.add('on');clearTimeout(toast.h);toast.h=setTimeout(()=>e.classList.remove('on'),1800);};
const rel=i=>i.d*2+Math.min(i.v,5000)/250+(i.dt===D.hoje?30:0)+i.n*4;
function card(i,velho){
  const a=document.createElement('a');a.className='card'+(velho?' velho':'');a.href=i.url;a.target='_blank';a.rel='nofollow sponsored noopener';
  const eco=i.a?'<span class="eco">economia de '+fmt(i.a-i.p)+'</span>':'';
  a.innerHTML='<div class="ph"><img loading="lazy" alt="" src="'+i.img+'" onerror="this.style.opacity=0">'+(i.d?'<span class="off">-'+i.d+'%</span>':'')+(i.dt===D.hoje&&!i.casa?'<span class="new">● Novo hoje</span>':'')+'<button class="fav'+(sav[i.id]?' on':'')+'" aria-label="Salvar">'+(sav[i.id]?'♥':'♡')+'</button></div>'+
  '<div class="bd"><div class="meta"><span>'+i.l+'</span>'+(i.n?'<span class="st">★ '+i.n.toFixed(1)+'</span>':'')+'</div><p class="tt"></p>'+
  '<div class="pr"><b>'+fmt(i.p)+'</b>'+(i.a?'<s>'+fmt(i.a)+'</s>':'')+'</div>'+eco+
  '<div class="ft"><span>'+vend(i.v)+'</span><span>'+(velho?'salvo em '+dia(i.dt):'desde '+dia(i.dt))+'</span></div><span class="go">Ver na loja →</span></div>';
  a.querySelector('.tt').textContent=i.t;
  a.querySelector('.fav').onclick=e=>{e.preventDefault();e.stopPropagation();
    if(sav[i.id]){delete sav[i.id];toast('Removido dos salvos')}else{sav[i.id]=Object.assign({},i,{dt:i.dt});toast('Salvo! Veja em ♡ Salvos')}
    guardar();render();};
  return a;
}
function filtrar(lista){
  const t=norm(st.q.trim()),fp=FX.find(x=>x.k===st.preco).f;
  let r=lista.filter(i=>(st.cat==='todos'||i.c===st.cat)&&(!fp||fp(i.p))&&(!t||norm(i.t).includes(t)));
  const o=st.ord;r.sort((a,b)=>o==='off'?b.d-a.d:o==='vend'?b.v-a.v:o==='menor'?a.p-b.p:o==='novo'?b.dt.localeCompare(a.dt):rel(b)-rel(a));
  return r;
}
function secao(titulo,ico,lista,extra){
  const s=document.createElement('section');s.className='cat';
  s.innerHTML='<div class="sh"><h2><span class="ico">'+ico+'</span>'+titulo+'</h2><small>'+lista.length+' oferta'+(lista.length>1?'s':'')+'</small>'+(extra||'')+'</div>';
  const g=document.createElement('div');g.className='grid';lista.forEach(i=>g.appendChild(card(i,i._velho)));s.appendChild(g);return s;
}
function render(){
  const L=document.getElementById('lista');L.innerHTML='';let tot=0;
  if(st.salvos){
    const ids=new Set(D.itens.map(i=>i.id));
    const lista=filtrar(Object.values(sav).map(i=>ids.has(i.id)?D.itens.find(x=>x.id===i.id):Object.assign({},i,{_velho:true})));
    const s=secao('Meus salvos','♥',lista,'<button id="voltar">← voltar para todas</button>');
    if(lista.some(i=>i._velho)){const n=document.createElement('div');n.className='notice';n.textContent='As ofertas mais apagadas já saíram da vitrine: a promoção pode ter acabado. Toque para conferir o preço atual na loja.';s.insertBefore(n,s.children[1]);}
    if(lista.length){L.appendChild(s);s.querySelector('#voltar').onclick=()=>{st.salvos=false;render();};}
    tot=lista.length;
  }else{
    const lista=filtrar(D.itens.slice());tot=lista.length;
    const agrupar=st.cat==='todos'&&!st.q.trim()&&st.ord==='rel';
    if(!agrupar){if(lista.length)L.appendChild(secao(st.cat==='todos'?'Resultados':D.cats.find(c=>c.k===st.cat).n,'⌕',lista));}
    else{
      const novos=lista.filter(i=>i.dt===D.hoje&&!i.casa);if(novos.length)L.appendChild(secao('Novos hoje','●',novos.slice(0,10)));
      D.cats.forEach(c=>{const g=lista.filter(i=>i.c===c.k);if(g.length){const s=secao(c.n,c.i,g,c.k==='nossaloja'&&D.nota_casa?'<span class="casa"></span>':'');if(c.k==='nossaloja'){s.classList.add('casa-sec');const x=s.querySelector('.casa');if(x)x.textContent=D.nota_casa;}s.id='cat-'+c.k;L.appendChild(s);}});
    }
  }
  document.getElementById('vazio').style.display=tot?'none':'block';
  document.getElementById('vazio').textContent=st.salvos&&!tot?'Você ainda não salvou nenhuma oferta. Toque no ♡ de um produto para guardar.':'Nenhuma oferta encontrada com esses filtros.';
  chips();
}
function chips(){
  const cont=k=>k==='todos'?D.itens.length:D.itens.filter(i=>i.c===k).length;
  const C=document.getElementById('cats');C.innerHTML='';
  [{k:'todos',n:'Todas',i:''}].concat(D.cats).forEach(c=>{const n=cont(c.k);if(!n)return;const b=document.createElement('button');b.className='chip'+(st.cat===c.k&&!st.salvos?' on':'');b.innerHTML=(c.i?c.i+' ':'')+c.n+'<span class="ct">'+n+'</span>';b.onclick=()=>{st.cat=c.k;st.salvos=false;render();document.getElementById('ofertas').scrollIntoView({behavior:'smooth'});};C.appendChild(b);});
  const P=document.getElementById('precos');P.innerHTML='';
  FX.forEach(f=>{const b=document.createElement('button');b.className='chip'+(st.preco===f.k?' on':'');b.textContent=f.n;b.onclick=()=>{st.preco=f.k;render();};P.appendChild(b);});
}
document.getElementById('q').oninput=e=>{st.q=e.target.value;st.salvos=false;render();};
document.getElementById('ord').onchange=e=>{st.ord=e.target.value;render();};
document.getElementById('btnSalvos').onclick=()=>{st.salvos=true;render();document.getElementById('ofertas').scrollIntoView({behavior:'smooth'});};
guardar();render();
</script></body></html>'''
