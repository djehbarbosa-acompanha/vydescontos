"""Gera a vitrine de ofertas (docs/index.html), publicada pelo GitHub Pages em vydescontos.com.br."""
import html, json, re, unicodedata
from datetime import datetime, timezone, timedelta

BRT = timezone(timedelta(hours=-3))
LOGO = "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAYEBAUEBAYFBQUGBgYHCQ4JCQgICRINDQoOFRIWFhUSFBQXGiEcFxgfGRQUHScdHyIjJSUlFhwpLCgkKyEkJST/2wBDAQYGBgkICREJCREkGBQYJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCT/wAARCACAAIADASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwDxaiiioPOCiiigAoorUsPDOp6hB9qWFbe0/wCfq6cQxfgzdfwzUynGKvJ2HGLk7RRl0Vuf2b4es/8Aj712a7cdU0+2JX/vuQgfpSfafCsfC6XrE/vJeIn6KhrP21/hi38rfnYv2Vt2l/XlcxKK2/tXhWThtL1iH3jvUf8ARkFL/Zvh28/49NcntHPRNQtcL/33GSP0o9tb4otfK/5XD2V9mn/XnYw6K1b/AMM6nYQG6MKXNn/z9WjiaL8SvT8cVlVpGcZK8XciUXF2kgoooqhBRRRQAUUUUAFWdO0271a7W0soTLK2TgHAUDqzE8ADuTRpunXOrXsVlaIGllPGThVA5LMewA5JrS1TVLeztX0bRpCbQkfabrGHvWH8ox2Xv1PNZTm78kN/y/r8S4xVuaWxKbnSfDvyWaQ6tqK9bqVc20J/6Zofvkf3m49BWRqGp3urT/aL+6luZezSNnaPQDoB7Cq1FOFJRd3q+4SqNq2y7BRRRWhAUUUUAWNP1K80q4FxY3U1tKP4o2xn2PYj2NbMdxpniZvKvIY9M1I9Lu3jPkSn/prGPuf7y8eorJ0jTn1fVLTT422vcyrEG/u5PJ/AZNeyWOp6R4UvG0a2sVtre3BDzhgZXIi8wuy4yQfu7s/e4ArzsbXVN+5G8rX000/X01O3CUnUXvO0f1/rqeNalpl3pF21pewmKVRnrkMD0ZSOCD6iqte7+JNEsvE/h3zNTjFnLFGZRIp3tanGSDjqAPvD6+leJanptxpN7JZ3SgSR45U5V1PIZT3UjkGrwONWIjZ6SW//AACcXhHRd1qmVaKKK7jkCiitTwzp8OoaxEt1/wAekCtc3P8A1yQbmH44A/GpnJRi5PoOMXJqKLlyf+Ed0RbNPl1HU4xJct3htzykXsW+83ttFc/VnU9Qm1bULi/uD+9uJDIw7LnoB7AYH4VWqaUHFXlu9yqkk3pstj1f4S6L8NfFr2Hh/WbDVv7fnEpM63JjgkIJZVXDZztHp1Br0/WvgR8O9F0e91N9I1e5S0hadooL5zI6qMnaCQCcZPXtXzJpGqXOh6rZ6pZNtubOZJ4j/tKc4/Hp+NfcuiavaeI9EstVtdr2t9AsyqeRtYcqfpyD9Kcro6KCjJWa1Ph7XpNKm1m8k0KG4h0tpM2sdw26RUwOGOTk5z3re+HY8ITahLaeKtL1bUZLp4obKPT5Nh8xmIIb5h1yuPxqD4k+FD4L8a6powUi3jl822J7wv8AMn5A4/4Ca6r4A6Dbz+JrvxRqWF0zw5bNdyO3TzMHb+IAdvqBVN6HPGL57Fz4weHPhv4KN1oOlWOq/wDCQLHFKkpuTJBFubJVsnrtB7dxXkdeq+F/COl/GjWb/U9R8XppuuahdzSppv2fzHMQAIIJYcBeMf7NdFrP7N2i+HtPk1HVvHLWVnEVEk8lgNqZOBnDnuaSdtC5U5S96K0PE9H1F9I1W01CNdzW0qybf72DyPxGa92gk0/xdb2t3Z3Sy2qne8aAbywHyhu42nnHqAe1eLeHdK0nVPESWGq63HpOnEyBtQePcqhQSpx/tYA/GvQPGHwk8PeCNGOof8J//pk9obqxtfs3lteDjABDZAOR1rixuCVdqSdpI6MJiJUk1a69RviC4s/AugX+nx3yXF/fxJAkSIE2KE2eYwBPzEZJJ+8cVxNmf+Ei0VtPf5tQ02NpbNu8sA5eL32/eX/gQrnySSSSST1J6mrGnX82l39vfW5xNbyCRfcjt9D0/GqpYT2cHZ3lvfz/AMuhnUxPPJXVo7WK9FaviexhsdXkNoMWd0i3Vt7RyDcB+Byv4VlV1wkpRUl1OaUeVuLCtzTP9E8Laxdjh7mSGxU/7JJkf9FUfjWHW3c/u/BenqP+W2oXDn/gKIo/maitryx7tfhr+hdLS77L/gfqYlFFFamYV9J/sx+Lft+gX3hmeTM2nP8AaLcE9YZDyB/uvn/vuvmyur+Fviw+C/HOmaq7lbUyfZ7r3hf5WP4cN/wGlJXRpSnyyTPYf2n/AAmLnSdP8UwJ89k32S6IH/LJzlGP0bI/4HXK+JR/wrr4H6X4fH7vVfFEn228H8SwDBCn8PLX8Wr6Q1fR7LxBplxpeoQrc2l0oSSMnhxkEc/UCvkX4zeLR4v8f6hcQuGsrM/YrXH3diEgkfVtx+mKmOuhvXSjeXc5jw5rt14Z16w1qzJ8+ynWZR/eweV+hGR+Nfat1BpnjvwnJDuEmm6xZ/K3+xIuQfqMg/UV8M19M/sz+L/7U8NXXhu4kzcaU/mQAnkwOen/AAF8j/gQpzXUjDy15X1PGfBfw/vNX+Jlt4SvoyGtrtlvfaOI5c/QgAD/AHhR8X/FY8X+PdSvIHBsrZvsdoB0EUeRkfVtx/EV758ToNO+H9p4l8dWp2axq1nFpkIx92U5Bce+0An/AK5j1r5PAwMU076k1I8i5RaKKKZibmof6Z4T0q66vaTzWTH/AGTiRP8A0Jqw627P954N1RD/AMsr22kH4rIp/pWJWNHTmj2f56/qaVdbPuv+B+gVt3X7zwXpzD/ljqFwh/4EkbD+RrErc03/AEvwrq9p1e1lhvlH+zzG/wCjLRW05Zdmvx0/UKWt13X/AAf0MOiiitjMKQjIwehpaKAPU7T9ovxXaeHY9FW005mjtPsi3jeZ52Au0P8AexuA9uoryscCloosOUnLcltbO5vphBaW81zKQSI4Yy7EDqcAE11nwj8R3Hhf4haRcwpJItxMLKeFBlpI5CFIx3IOD/wGoPhh4yg8A+MbXXrm1muooo5Y2jhYK/zrjIzxx6V3Ft8QPhV4b1eXxN4f8Ma1NrRZ5IIbuRVtoJGzlgNxx1PTOM8YpMuCWjuTftN+K/7Q8S2fhuCTMOlx+bOAeDPIOn4Jj/vo14vVvVtVu9c1S71S/l827u5WmlfplmOfwHYD0FVKaVkTOXNJsKKKKCTbs/3fg3VGP/LW9tYx+CyMaxK3L/8A0PwlpVseHu55r1h/sjEafyesOsaOvNLu/wAtP0NKull2X/B/UK1PDN/DYaxEbo/6HcK1rc/9cpBtJ/DIP4Vl0VpOKlFxfUiMnFqSLOpafNpWoXFjcDEtvIY298dx7EYP41WroLsf8JFoiX6fNqGmxrFdL3lgHCS+5X7re201T8K6fb6r4k02wulZoLicRyBWwSDnuKzjVtBylut/l/Who6d5pR2exl0V21r4d0bVltLuCzuLOMasmnzQtOXWdTn5kYgEEY5qO603wvB4hitZXtIbRBOHMV5K48xeEWUlcoM9dufrWX1yLdknf+vMv6tK17o42iu0Phizhu7+7urFPslppy3sVvZ3hlS6y20MJCNwXue/FUrG00e40vVNebTH8mz8mJLJblthZyQXL/e28dPXvVLFRauk+nbd9N/+AJ4eSdm+/fp12OYorvoPCOgtdXElx59taS6XDexhpCWtHkfZyf4lBIPPamweF9Ksdf0TRNR02SSa/t089xcsvlybnDEAdQdo4rP69T1sn/Sv+Bf1Ofdf1ocHRXVi00RdI1HXDpLtFbXKWaWn2t9oJBJkZ8bucAAdM1dfw54esdWureeSNWltreezgvrhokBkGWR5FGdw7ZxnNW8XFX0f9W8/MlYaT6r+r/5HD1Y0+xn1O+t7G2GZriQRp7Enr9B1/CpdbsX03V7uzkt/szRSFfJ8zzNncDd/Fx3rTsR/wjuivqT/AC3+oxtDZr3jhPDze2eVX/gRrWdT3E47vYzjT95qWy3Knie9hvNXdLQ5s7RFtLc+scYwD+Jy341lUUVcIqMVFdCJS5m5MKKKKoRa0zUrjSb6K8tWCyxnowyrA8FWHdSOCK1rq2EQXxH4caSGCJw0kSnMlhIex9UP8Lfgea5+rWm6nd6RdrdWcpjkAKnjKup6qwPDKe4NZVKd3zR3/PyZpCdtJbfkWLrxJrN7cW9xcalcyy2zb4WZv9W3qB0BqSTxbrs1zFcyapcNNEGVHO3IDY3DpyDgdatGz0rxEd+nvDpWoN1spnxBKf8Apk5+6f8AZb8DWPf6deaXcG3vraW2mH8Eq4J9x6j3FRBUpe7ypNdLL+rehcnUjrzNrvcsnxHrB1Eaj/aNwLtU8sShsEL/AHcdMe2MU5fE+speverqM4uHQRswxhkHRSuMYHpisyitPZQ/lX3GftJ92XZtb1K4e7kmvZ5HvUEdwWbJlUHIU+3A4FOfX9Ve9tr17+drq0UJBKSC0YHQD8zVCin7OHZC55dy7p+t6lpUksljeSwNN/rNuCH5zyDwealt/Eus2t1PdRajcCe5IMzsQxkI6E5B6dvSqtjp93qdwLaxtprmY/wRKWI+voPc1sCx0vw6d+pPFqd+v3bGF8wxn/prIPvf7q/iazqezTs43b6df69TSHO1dOyQ2ysllVvEPiF5ZbaRyyIzfvb+T0B/u/3m/Ac1l6pqdxq99JeXRUyPgBVGFRRwFUdlA4Ao1PVLvV7o3V5L5kmAqgDaqKOiqo4VR6CqtVTptPmlv+XkiZzTXLHb8wooorUzCiiigAooooAK1bHxPqVjbi0Mkd3Zj/l1vEE0Y+gPK/gRWVRUyhGStJXHGTi7xZuf2h4cvObrRbqyc9WsLnK/98SA/wA6T7H4Xk5TWNUh9pbBWx+KvWJRWfsbfDJr53/O5ftb7pP+vKxt/Y/C8fLazqk3tFYKv6s9L9v8N2f/AB7aNd3rjo1/c7V/74jA/wDQqw6KPY3+KTfzt+Vg9rbZJf153NW98T6leW5tEkjs7M/8utnGIYz9QOW/EmsqiitIwjBWirESk5O8mFFFFUIKKKKAP//Z"

CATEGORIAS = [
    ("beleza", "Beleza", ["maquiagem", "pincel", "pinceis", "batom", "gloss", "blush", "cilios", "serum", "skincare", "protetor solar",
                          "perfume", "creme", "hidratante", "cabelo", "escova secadora", "chapinha", "unha", "esmalte", "iluminador", "base ", "splash", "cleanser", "essence", "lifting", "facial", "massageador"]),
    ("casa", "Casa", ["organizador", "cozinha", "utilidade", "luminaria", "garrafa", "air fryer", "panela", "toalha", "cama",
                      "decoracao", "tapete", "pote", "repelente", "limpeza", "banheiro", "ferramenta", "alicate"]),
    ("tech", "Eletrônicos", ["fone", "bluetooth", "smartwatch", "smart watch", "celular", "carregador", "cabo", "caixa de som",
                             "led", "usb", "eletronico", "mouse", "teclado", "camera", "rastreador", "gps", "bateria", "cr2032", "pilha"]),
    ("moda", "Moda", ["vestido", "conjunto", "camiseta", "blusa", "calca", "bolsa", "tenis", "sandalia", "chinelo", "saia",
                      "jaqueta", "short", "bone", "oculos", "relogio", "brinco", "colar", "pulseira", "semijoia"]),
    ("infantil", "Infantil", ["infantil", "crianca", "bebe", "brinquedo", "educativo", "menino", "menina", "escolar", "mochila"]),
    ("pet", "Pet", ["pet", "cachorro", "gato", "coleira", "racao", "arranhador"]),
    ("presentes", "Presentes", ["kit", "presente", "natal", "papai noel", "caixa presente"]),
]

def _norm(t):
    return unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()

def categoria(titulo):
    t = _norm(titulo)
    for chave, _, palavras in CATEGORIAS:
        if any(re.search(r"(?<![a-z])" + re.escape(p.strip()) + r"(?![a-z])", t) for p in palavras):
            return chave
    return "outros"

def _brl(v):
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

def _vendas(n):
    if n >= 1000:
        return f"+{n/1000:.1f}".replace(".0", "").replace(".", ",") + " mil vendidos"
    return f"+{n} vendidos" if n else ""

def _card(o, hoje):
    d = int(o.get("desconto") or 0)
    preco = float(o["preco"])
    antigo = preco / (1 - d / 100) if 0 < d < 95 else None
    cat = categoria(o["titulo"])
    novo = '<span class="novo">Novo hoje</span>' if o.get("data") == hoje else ""
    selo = f'<span class="off">-{d}%</span>' if d else ""
    nota = f'<span class="nota">★ {o["nota"]:.1f}</span>' if o.get("nota") else ""
    vend = _vendas(int(o.get("vendas") or 0))
    vend = f'<span class="vend">🔥 {vend}</span>' if vend else ""
    de = f'<s>{_brl(antigo)}</s>' if antigo else ""
    link = html.escape(o.get("link_vitrine") or o["link"])
    tit = html.escape(o["titulo"][:95])
    return (f'<a class="card" href="{link}" target="_blank" rel="nofollow sponsored noopener" '
            f'data-cat="{cat}" data-off="{d}" data-preco="{preco:.2f}" data-vend="{int(o.get("vendas") or 0)}" data-t="{html.escape(_norm(o["titulo"]))}">'
            f'<div class="img"><img loading="lazy" src="{html.escape(o["imagem"])}" alt="" onerror="this.style.opacity=0">{selo}{novo}</div>'
            f'<div class="info"><div class="meta"><span class="loja">{html.escape(o["loja"])}</span>{nota}</div>'
            f'<p class="tit">{tit}</p><div class="precos">{de}<b>{_brl(preco)}</b></div>{vend}'
            f'<span class="btn">Pegar oferta</span></div></a>')

def gerar(ofertas, cfg, caminho="docs/index.html"):
    ofertas = ofertas[:60]
    agora = datetime.now(BRT)
    hoje = agora.date().isoformat()
    cards = "".join(_card(o, hoje) for o in ofertas)
    usadas = {categoria(o["titulo"]) for o in ofertas}
    chips = '<button class="chip on" data-f="todos">Todos</button>' + "".join(
        f'<button class="chip" data-f="{k}">{n}</button>' for k, n, _ in CATEGORIAS if k in usadas)
    maior = max([int(o.get("desconto") or 0) for o in ofertas] or [0])
    de_hoje = sum(1 for o in ofertas if o.get("data") == hoje)
    marca = html.escape(cfg["marca"]); slogan = html.escape(cfg["slogan"])
    insta = cfg.get("instagram_url", "https://www.instagram.com/vydescontos/")
    tele = cfg.get("telegram_url", "")
    botao_tele = f'<a class="cta sec" href="{html.escape(tele)}" target="_blank" rel="noopener">Canal no Telegram</a>' if tele else ""
    pagina = f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{marca} – {slogan}</title>
<meta name="description" content="Achadinhos com desconto de verdade, escolhidos todo dia: beleza, casa, moda, eletrônicos e presentes.">
<meta property="og:title" content="{marca} – achados do dia"><meta property="og:description" content="{slogan}">
<meta property="og:image" content="https://vydescontos.com.br/cards/capa.jpg"><meta property="og:url" content="https://vydescontos.com.br/">
<meta name="theme-color" content="#16301f"><link rel="icon" href="{LOGO}">
<style>
:root{{--verde:#16301f;--verde2:#1f3b2d;--ouro:#d4ad52;--ouro2:#f3dd9b;--fundo:#f7f4ee;--txt:#1d1d1b;--cinza:#6b6b66;--rosa:#e4572e}}
*{{box-sizing:border-box}}html{{scroll-behavior:smooth}}
body{{margin:0;font-family:"Inter",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;background:var(--fundo);color:var(--txt)}}
a{{color:inherit}}
.topo{{position:sticky;top:0;z-index:10;background:var(--verde);color:#fff;box-shadow:0 2px 12px #0003}}
.topo .in{{max-width:1180px;margin:auto;display:flex;align-items:center;gap:12px;padding:10px 16px}}
.topo img{{width:38px;height:38px;border-radius:50%;border:2px solid var(--ouro)}}
.topo b{{font-size:20px;letter-spacing:.3px}}.topo b span{{color:var(--ouro)}}
.topo .ig{{margin-left:auto;font-size:13px;text-decoration:none;border:1px solid var(--ouro);color:var(--ouro2);padding:6px 12px;border-radius:20px}}
.hero{{background:radial-gradient(circle at 80% 20%,#2c5a3e 0,var(--verde2) 45%,var(--verde) 100%);color:#fff;padding:46px 16px 64px;text-align:center}}
.hero h1{{margin:0 auto;max-width:720px;font-size:clamp(28px,5vw,46px);line-height:1.1}}
.hero h1 em{{font-style:normal;color:var(--ouro)}}
.hero p{{max-width:560px;margin:14px auto 0;opacity:.85;font-size:16px}}
.stats{{display:flex;gap:10px;justify-content:center;flex-wrap:wrap;margin:22px 0}}
.stat{{background:#ffffff14;border:1px solid #ffffff26;border-radius:14px;padding:10px 16px;min-width:120px}}
.stat b{{display:block;font-size:22px;color:var(--ouro)}}.stat small{{opacity:.8}}
.ctas{{display:flex;gap:10px;justify-content:center;flex-wrap:wrap}}
.cta{{background:var(--ouro);color:var(--verde);text-decoration:none;font-weight:700;padding:12px 22px;border-radius:30px}}
.cta.sec{{background:transparent;color:#fff;border:1px solid #fff8}}
.wrap{{max-width:1180px;margin:-34px auto 0;padding:0 16px 30px;position:relative}}
.barra{{background:#fff;border-radius:16px;box-shadow:0 6px 24px #0001;padding:14px;display:flex;flex-direction:column;gap:12px}}
.linha{{display:flex;gap:10px;flex-wrap:wrap;align-items:center}}
.busca{{flex:1;min-width:200px;border:1px solid #ddd;border-radius:12px;padding:12px 14px;font-size:15px}}
select{{border:1px solid #ddd;border-radius:12px;padding:11px;font-size:14px;background:#fff}}
.chips{{display:flex;gap:8px;overflow-x:auto;padding-bottom:2px}}
.chip{{border:1px solid #ddd;background:#fff;border-radius:20px;padding:7px 14px;font-size:14px;white-space:nowrap;cursor:pointer}}
.chip.on{{background:var(--verde);border-color:var(--verde);color:#fff}}
h2{{font-size:20px;margin:26px 4px 12px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:14px}}
@media(max-width:520px){{.grid{{grid-template-columns:1fr 1fr;gap:10px}}.stats{{flex-wrap:nowrap}}.stat{{min-width:0;flex:1;padding:8px 6px}}.stat b{{font-size:17px}}.stat small{{font-size:11px}}.hero{{padding:32px 14px 56px}}}}
.card{{background:#fff;border-radius:16px;overflow:hidden;text-decoration:none;box-shadow:0 1px 6px #0000000f;display:flex;flex-direction:column;transition:transform .15s,box-shadow .15s}}
.card:hover{{transform:translateY(-3px);box-shadow:0 10px 24px #0002}}
.img{{position:relative;aspect-ratio:1;background:#eee}}.img img{{width:100%;height:100%;object-fit:cover;display:block}}
.off{{position:absolute;top:8px;left:8px;background:var(--rosa);color:#fff;font-weight:800;font-size:13px;padding:4px 8px;border-radius:8px}}
.novo{{position:absolute;top:8px;right:8px;background:var(--ouro);color:var(--verde);font-weight:700;font-size:11px;padding:4px 7px;border-radius:8px}}
.info{{padding:10px 11px 12px;display:flex;flex-direction:column;gap:5px;flex:1}}
.meta{{display:flex;justify-content:space-between;font-size:11px}}.loja{{color:#ee4d2d;font-weight:700}}.nota{{color:#b8860b;font-weight:700}}
.tit{{font-size:13px;margin:0;line-height:1.35;flex:1;color:#333;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}}
.precos s{{color:var(--cinza);font-size:12px;margin-right:6px}}.precos b{{font-size:19px}}
.vend{{font-size:11px;color:var(--cinza)}}
.btn{{background:var(--verde);color:#fff;text-align:center;border-radius:10px;padding:9px;font-size:13px;font-weight:700;margin-top:4px}}
.card:hover .btn{{background:var(--ouro);color:var(--verde)}}
.vazio{{display:none;text-align:center;color:var(--cinza);padding:30px}}
.como{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin-top:30px}}
.passo{{background:#fff;border-radius:16px;padding:16px;box-shadow:0 1px 6px #0000000f}}.passo b{{color:var(--verde);font-size:15px}}.passo p{{margin:6px 0 0;font-size:14px;color:#444}}
footer{{background:var(--verde);color:#ffffffc0;text-align:center;font-size:12px;padding:26px 16px;line-height:1.6}}footer b{{color:var(--ouro)}}
</style></head><body>
<div class="topo"><div class="in"><img src="{LOGO}" alt="Vydescontos"><b>Vy<span>descontos</span></b>
<a class="ig" href="{html.escape(insta)}" target="_blank" rel="noopener">@vydescontos</a></div></div>
<section class="hero"><h1>Achadinhos com <em>desconto de verdade</em>, todo dia</h1>
<p>A gente garimpa as melhores ofertas da Shopee e do Mercado Livre: só produto bem avaliado, com muitas vendas e preço que vale a pena.</p>
<div class="stats"><div class="stat"><b>{len(ofertas)}</b><small>ofertas no ar</small></div>
<div class="stat"><b>até -{maior}%</b><small>de desconto</small></div>
<div class="stat"><b>{de_hoje}</b><small>novas hoje</small></div></div>
<div class="ctas"><a class="cta" href="#ofertas">Ver as ofertas</a>
<a class="cta sec" href="{html.escape(insta)}" target="_blank" rel="noopener">Seguir no Instagram</a>{botao_tele}</div></section>
<main class="wrap" id="ofertas"><div class="barra">
<div class="linha"><input class="busca" id="q" type="search" placeholder="Buscar: perfume, fone, kit maquiagem...">
<select id="ord"><option value="off">Maior desconto</option><option value="vend">Mais vendidos</option><option value="menor">Menor preço</option></select></div>
<div class="chips" id="chips">{chips}</div></div>
<h2>Ofertas selecionadas</h2><div class="grid" id="grid">{cards}</div>
<p class="vazio" id="vazio">Nenhuma oferta encontrada. Tente outra palavra.</p>
<div class="como"><div class="passo"><b>1. A gente garimpa</b><p>Todo dia o Vydescontos filtra milhares de produtos por desconto, nota e número de vendas.</p></div>
<div class="passo"><b>2. Você escolhe</b><p>Toque em "Pegar oferta" e compre direto na loja oficial do marketplace, com a mesma garantia de sempre.</p></div>
<div class="passo"><b>3. Corre que acaba</b><p>Promoção relâmpago muda rápido. Siga o @vydescontos para não perder as próximas.</p></div></div>
</main>
<footer><b>Vydescontos</b> · {slogan}<br>Atualizado em {agora.strftime("%d/%m/%Y às %H:%M")}.<br>
{html.escape(cfg["aviso_afiliado"])} Preços, cupons e estoque podem mudar a qualquer momento e são de responsabilidade das lojas.</footer>
<script>
const g=document.getElementById('grid'),q=document.getElementById('q'),ord=document.getElementById('ord'),vz=document.getElementById('vazio');let f='todos';
const norm=s=>s.normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase();
function aplicar(){{const t=norm(q.value.trim());let n=0;[...g.children].forEach(c=>{{const ok=(f==='todos'||c.dataset.cat===f)&&(!t||c.dataset.t.includes(t));c.style.display=ok?'':'none';if(ok)n++;}});vz.style.display=n?'none':'block';}}
function ordenar(){{const k=ord.value;[...g.children].sort((a,b)=>k==='menor'?a.dataset.preco-b.dataset.preco:k==='vend'?b.dataset.vend-a.dataset.vend:b.dataset.off-a.dataset.off).forEach(c=>g.appendChild(c));}}
document.getElementById('chips').onclick=e=>{{if(!e.target.dataset.f)return;f=e.target.dataset.f;document.querySelectorAll('.chip').forEach(c=>c.classList.toggle('on',c===e.target));aplicar();}};
q.oninput=aplicar;ord.onchange=ordenar;ordenar();
</script></body></html>'''
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(pagina)
