// Vydescontos · busca ao vivo (Cloudflare Worker)
//
// GET /buscar?q=kit+teclado+e+mouse
//   -> {q, gerado, fontes:{Shopee:"ok"|"parcial"|"erro"|"sem chave", Lomadee:...}, itens:[...]}
// Os itens seguem o formato do docs/catalogo.json (i,l,t,p,d,n,v,img,u,c,a?),
// então o busca.html junta tudo com o catálogo e o histórico de preços.
//
// As chaves ficam como Secrets do Worker (quem cadastra é a Djeh):
//   SHOPEE_APP_ID, SHOPEE_SECRET, LOMADEE_API_KEY
// Nada de chave aqui no código.

const SHOPEE_URL = "https://open-api.affiliate.shopee.com.br/graphql";
const LOMADEE_URL = "https://api.lomadee.com.br/affiliate/products";
const LOMADEE_CANAL = "vydescontos";
const LOJA_PROPRIA = 393802109; // Vyra Semijoias: link direto, sem afiliada

const ORIGENS = [
  "https://vydescontos.com.br",
  "https://www.vydescontos.com.br",
  "http://localhost:8000",
  "http://127.0.0.1:8000",
];

const CACHE_SEG = 30 * 60; // mesma busca em 30 min sai do cache (poupa a API)
const POR_LOJA = 40;
const POR_LOJA_SHOPEE = 50; // igual ao catálogo

// Mesmo critério do catálogo (config.json: busca_nota_minima / busca_vendas_minimas)
const NOTA_MIN = 4.5;
const VENDAS_MIN = 50;
const NOTA_MIN_NICHO = 4.3, VENDAS_MIN_NICHO = 3, POUCOS = 30;

// Cópia de config.json -> bloqueio_replicas (manter igual) + bebida alcoólica
const BLOQ = {
  termos: ["réplica", "replica", "1:1", "primeira linha", "linha premium", "inspirado", "inspirada", "inspired", "inspiração", "inspiracao",
    "contratipo", "similar ao", "similar a", "tipo original", "igual original", "estilo original", "first copy",
    "copia", "cópia", "fake",
    // sem bebida alcoólica
    "cerveja", "vinho", "vodka", "whisky", "whiskey", "gin", "cachaça", "tequila", "rum", "licor", "espumante",
    "champagne", "chopp", "saquê", "sake", "aperol", "bebida alcoólica", "destilado"],
  marcas: ["Nike", "Adidas", "Puma", "New Balance", "Vans", "Converse", "Mizuno", "Asics", "Oakley", "Ray-Ban", "Rayban",
    "Lacoste", "Tommy Hilfiger", "Ralph Lauren", "Calvin Klein", "Hugo Boss", "Armani", "Versace", "Gucci", "Prada",
    "Louis Vuitton", "Chanel", "Dior", "Michael Kors", "Carolina Herrera", "Paco Rabanne", "Rabanne", "Lancôme",
    "Lancome", "Givenchy", "Jean Paul Gaultier", "Azzaro", "Rolex", "Pandora", "Vivara", "AirPods", "iPhone",
    "Apple Watch", "JBL", "Stanley", "Lululemon", "Crocs", "Havaianas", "Victoria's Secret", "Good Girl", "212 VIP",
    "La Vie Est Belle", "Sauvage", "Invictus", "One Million", "1 Million", "Black XS", "Bleu de Chanel", "AirTag",
    "Samsung Galaxy Watch", "MacBook", "iPad"],
};

// Mesmas categorias de motor/vitrine.py (resumidas)
const CATEGORIAS = [
  ["beleza", ["maquiagem", "pincel", "pinceis", "batom", "gloss", "blush", "cilios", "serum", "skincare", "protetor solar",
    "perfume", "creme", "hidratante", "cabelo", "escova secadora", "chapinha", "unha", "esmalte", "iluminador", "splash",
    "cleanser", "essence", "lifting", "facial", "massageador"]],
  ["tech", ["fone", "bluetooth", "smartwatch", "smart watch", "celular", "carregador", "cabo", "caixa de som", "led", "usb",
    "eletronico", "mouse", "teclado", "camera", "rastreador", "gps", "bateria", "pilha"]],
  ["casa", ["organizador", "cozinha", "utilidade", "luminaria", "garrafa", "air fryer", "fritadeira", "panela", "toalha",
    "cama", "decoracao", "tapete", "pote", "repelente", "limpeza", "banheiro", "ferramenta", "alicate", "forma"]],
  ["moda", ["vestido", "conjunto", "camiseta", "blusa", "calca", "bolsa", "tenis", "sandalia", "chinelo", "saia", "jaqueta",
    "short", "bone", "oculos", "relogio", "brinco", "colar", "pulseira", "semijoia"]],
];

export const norm = (t) => (t || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/\s+/g, " ");
const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const tem = (texto, termo) => new RegExp("(?<![a-z0-9])" + esc(norm(termo)) + "(?![a-z0-9])").test(texto);

export function bloqueado(titulo, loja) {
  const t = norm(titulo), l = norm(loja);
  if (BLOQ.termos.some((x) => tem(t, x))) return true;
  const oficial = ["oficial", "official"].some((p) => tem(l, p));
  for (const marca of BLOQ.marcas) {
    const m = norm(marca);
    if (!tem(t, m) || oficial || tem(l, m)) continue;
    if (new RegExp("(para|compativel com|compativel|p/)\\s+(o |a )?" + esc(m)).test(t)) continue;
    return true;
  }
  return false;
}

export function categoria(titulo) {
  const t = norm(titulo);
  for (const [k, ps] of CATEGORIAS) if (ps.some((p) => tem(t, p))) return k;
  return "outros";
}

function item(o) {
  const it = { i: o.i, l: o.l, t: (o.t || "").slice(0, 120), p: Math.round(o.p * 100) / 100, d: o.d || 0,
    n: Math.round((o.n || 0) * 10) / 10, v: o.v || 0, img: o.img || "", u: o.u, c: categoria(o.t), ao: 1 };
  if (o.a && o.a > it.p) {
    it.a = Math.round(o.a * 100) / 100;
    it.d = Math.round((1 - it.p / it.a) * 100);
  } else if (it.p > 0 && it.d > 0 && it.d < 95) {
    it.a = Math.round((it.p / (1 - it.d / 100)) * 100) / 100;
  }
  if (o.s) it.s = o.s.slice(0, 60);
  return it;
}

// ---------- Shopee ----------
async function sha256hex(txt) {
  const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(txt));
  return [...new Uint8Array(b)].map((x) => x.toString(16).padStart(2, "0")).join("");
}

export async function assinaturaShopee(appId, ts, payload, secret) {
  return sha256hex(appId + ts + payload + secret);
}

// Link de afiliada para a BUSCA da Shopee (quando a pessoa não achou o produto no site):
// a API gera um s.shopee.com.br que leva à busca com o rastreio de afiliada (cookie de 7 dias).
export function urlBuscaShopee(q) {
  return `https://shopee.com.br/search?keyword=${encodeURIComponent(q)}`;
}
export async function linkAfiliadoShopee(destino, env, subIds = ["site", "busca"]) {
  const appId = (env.SHOPEE_APP_ID || "").trim(), secret = (env.SHOPEE_SECRET || "").trim();
  if (!appId || !secret) return null;
  const query = `mutation{generateShortLink(input:{originUrl:${JSON.stringify(destino)},subIds:${JSON.stringify(subIds)}}){shortLink}}`;
  const payload = JSON.stringify({ query });
  for (let tentativa = 1; tentativa <= 3; tentativa++) {
    const ts = String(Math.floor(Date.now() / 1000));
    const sig = await assinaturaShopee(appId, ts, payload, secret);
    try {
      const r = await fetch(SHOPEE_URL, { method: "POST", body: payload,
        headers: { "Content-Type": "application/json", Authorization: `SHA256 Credential=${appId}, Timestamp=${ts}, Signature=${sig}` } });
      const d = JSON.parse(await r.text());
      const link = d && d.data && d.data.generateShortLink && d.data.generateShortLink.shortLink;
      if (link) return link;
    } catch { /* tenta de novo */ }
    await new Promise((ok) => setTimeout(ok, 300 * tentativa));
  }
  return null;
}

async function irShopee(url, env) {
  const q = (url.searchParams.get("q") || "").trim().replace(/\s+/g, " ").slice(0, 80);
  const destino = q ? urlBuscaShopee(q) : "https://shopee.com.br/";
  const chave = new Request(`https://cache.vydescontos/ir/shopee?q=${encodeURIComponent(norm(q))}`);
  const cache = typeof caches !== "undefined" ? caches.default : null;
  let link = null;
  if (cache) { const hit = await cache.match(chave); if (hit) link = await hit.text(); }
  if (!link) {
    link = await linkAfiliadoShopee(destino, env);
    if (link && cache) await cache.put(chave, new Response(link, { headers: { "Cache-Control": "max-age=604800" } }));
  }
  // sem a API (falha rara): leva à busca mesmo assim, para a pessoa não ficar sem resposta
  return new Response(null, { status: 302, headers: { Location: link || destino, "Cache-Control": "no-store" } });
}

// Várias "fatias" da base toda da Shopee (a API devolve no máximo 50 por pedido):
// mais vendidos (2 páginas), mais relevantes e mais baratos. sortType: 1 relevância, 2 vendas, 4 menor preço.
export const FATIAS_SHOPEE = [[2, 1], [2, 2], [1, 1], [4, 1]];

// Tempo máximo da busca ao vivo: passou disso, responde com o que já chegou ("parcial") em vez de deixar a pessoa esperando.
export const PRAZO_MS = 6000;

async function shopeePagina(q, sort, page, appId, secret, fim = Date.now() + PRAZO_MS) {
  // mesmos campos do motor/shopee.py (CAMPOS), que funcionam
  const campos = "itemId productName priceMin priceMax priceDiscountRate commissionRate imageUrl offerLink shopName sales ratingStar";
  const query = `{productOfferV2(keyword:${JSON.stringify(q)},sortType:${sort},page:${page},limit:${POR_LOJA_SHOPEE}){nodes{${campos}}}}`;
  const payload = JSON.stringify({ query });
  // a Shopee às vezes devolve "System Error 10000" sem motivo: tenta até 3 vezes
  for (let tentativa = 1; ; tentativa++) {
    const ts = String(Math.floor(Date.now() / 1000));
    const sig = await assinaturaShopee(appId, ts, payload, secret);
    const r = await fetch(SHOPEE_URL, {
      method: "POST", body: payload, signal: AbortSignal.timeout(Math.max(500, fim - Date.now())),
      headers: { "Content-Type": "application/json", Authorization: `SHA256 Credential=${appId}, Timestamp=${ts}, Signature=${sig}` },
    });
    // a Shopee às vezes responde "error code: 520/525" (falha de conexão do lado dela): também tenta de novo
    const txt = await r.text();
    let d = null, msg = "";
    try { d = JSON.parse(txt); } catch { msg = `HTTP ${r.status} ${txt.slice(0, 40).trim()} 10000`; }
    if (d && !d.errors) return (d.data && d.data.productOfferV2 && d.data.productOfferV2.nodes) || [];
    if (d) msg = JSON.stringify(d.errors).slice(0, 200);
    const pausa = 300 * tentativa + Math.floor(Math.random() * 200);
    if (tentativa >= 5 || !msg.includes("10000") || Date.now() + pausa + 500 > fim) throw new Error(msg);
    await new Promise((ok) => setTimeout(ok, pausa));
  }
}

async function shopee(q, env) {
  const appId = (env.SHOPEE_APP_ID || "").trim(), secret = (env.SHOPEE_SECRET || "").trim();
  if (!appId || !secret) return { status: "sem chave", itens: [] };
  // pedidos espaçados (250 ms): vários juntos fazem a Shopee devolver "System Error 10000"
  const espera = (ms) => new Promise((ok) => setTimeout(ok, ms));
  // uma fatia por vez: em paralelo a Shopee quase sempre devolve "System Error 10000" em alguma delas
  const res = [], fim = Date.now() + PRAZO_MS;
  for (const [s, pg] of FATIAS_SHOPEE) {
    if (res.length && Date.now() + 700 > fim) { res.push({ status: "rejected", reason: "sem tempo" }); continue; }
    try { res.push({ status: "fulfilled", value: await shopeePagina(q, s, pg, appId, secret, fim) }); }
    catch (e) { res.push({ status: "rejected", reason: e }); }
    await espera(300);
  }
  const ok = res.filter((r) => r.status === "fulfilled");
  if (!ok.length) throw res[0].reason;
  const nodes = ok.flatMap((r) => r.value);
  const vistos = new Set();
  const itens = [], reserva = [];
  for (const n of nodes) {
    if (vistos.has(n.itemId)) continue;
    vistos.add(n.itemId);
    const propria = /vyra/i.test(n.shopName || "");
    const o = {
      i: propria ? `casa-${n.itemId}` : `shopee-${n.itemId}`, l: propria ? "Vyra Semijoias" : "Shopee",
      t: n.productName, p: parseFloat(n.priceMin), d: Math.round(parseFloat(n.priceDiscountRate || 0)),
      n: parseFloat(n.ratingStar || 0), v: parseInt(n.sales || 0, 10), img: n.imageUrl, s: n.shopName || "",
      u: propria ? `https://shopee.com.br/product/${LOJA_PROPRIA}/${n.itemId}` : n.offerLink,
    };
    if (!o.u || !(o.p > 0)) continue;
    if (!propria && bloqueado(o.t, o.s)) continue;
    if (propria || (o.n >= NOTA_MIN && o.v >= VENDAS_MIN)) itens.push(item(o));
    else if (o.n >= NOTA_MIN_NICHO && o.v >= VENDAS_MIN_NICHO) reserva.push(item(o));
  }
  // produto de nicho (vitrola, fantasia…) quase não tem 50 vendas: com poucos resultados, entram os bem avaliados com menos vendas
  if (itens.length < POUCOS) itens.push(...reserva.sort((a, b) => b.v - a.v).slice(0, POUCOS * 2 - itens.length));
  const falhas = res.map((r, k) => r.status === "rejected" ? `${FATIAS_SHOPEE[k].join("/")}: ${String(r.reason).slice(0, 80)}` : null).filter(Boolean);
  return { status: ok.length === res.length ? "ok" : "parcial", itens, falhas };
}

// ---------- Lomadee ----------
// "https://www.magazinemateus.com.br/..." -> "magazinemateus.com.br"
export function lojaDoLink(url) {
  try { return new URL(url).hostname.replace(/^www\./, ""); } catch { return ""; }
}

export function linkLomadee(p) {
  // Se a API já devolver link de afiliado, usa; senão monta o deep link do canal.
  const pronto = p.link || p.deeplink || p.affiliateLink || p.trackingLink;
  if (pronto) return pronto;
  if (!p.url) return "";
  if (/lmdee\.link|lomadee/.test(p.url)) return p.url;
  return `https://lmdee.link/deep/${LOMADEE_CANAL}?url=${encodeURIComponent(p.url)}`;
}

async function lomadee(q, env) {
  const key = (env.LOMADEE_API_KEY || "").trim();
  if (!key) return { status: "sem chave", itens: [] };
  // 3 páginas em paralelo; se a API ignorar "page", os repetidos caem no "vistos"
  // pedidos espaçados; "429" (muitos pedidos) tenta de novo uma vez depois de 1 s
  const espera = (ms) => new Promise((ok) => setTimeout(ok, ms));
  const pagina = async (page) => {
    await espera(300 * (page - 1));
    for (let tentativa = 1; ; tentativa++) {
      const r = await fetch(`${LOMADEE_URL}?${new URLSearchParams({ search: q, limit: String(POR_LOJA), page: String(page) })}`,
        { headers: { "x-api-key": key, accept: "application/json" }, signal: AbortSignal.timeout(PRAZO_MS) });
      if (r.status === 429 && tentativa < 2) { await espera(1000); continue; }
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      return (await r.json()).data || [];
    }
  };
  const res = await Promise.allSettled([1, 2, 3].map(pagina));
  if (res[0].status === "rejected") throw res[0].reason;
  const produtos = res.filter((r) => r.status === "fulfilled").flatMap((r) => r.value);
  const itens = [], vistos = new Set();
  for (const p of produtos) {
    if (p.available === false) continue;
    const op = (p.options || [{}])[0] || {}, pr = (op.pricing || [{}])[0] || {};
    const preco = Number(pr.price || 0), de = Number(pr.listPrice || 0); // Lomadee manda em reais
    const loja = lojaDoLink(p.url) || "Loja parceira";
    const id = `lomadee-${p.id || op.id || p._id}`;
    if (vistos.has(id)) continue;
    vistos.add(id);
    const o = {
      i: id, l: loja, t: p.name || "", p: preco, a: de > preco ? de : 0,
      n: parseFloat(p.rating || p.rate || 0), v: parseInt(p.sales || 0, 10),
      img: (op.images && op.images[0] && (op.images[0].url || op.images[0])) || (p.images && p.images[0] && (p.images[0].url || p.images[0])) || p.thumbnail || "",
      u: linkLomadee(p), s: loja,
    };
    if (!o.u || !(o.p > 0) || !o.t) continue;
    if (/(^|[.-])test|catalog\.yampi\.io$/.test(o.l)) continue; // lojas de teste da plataforma
    if (bloqueado(o.t, o.s)) continue;
    itens.push(item(o));
  }
  return { status: "ok", itens };
}

// ---------- HTTP ----------
function cors(origem) {
  const ok = ORIGENS.includes(origem) ? origem : ORIGENS[0];
  return { "Access-Control-Allow-Origin": ok, "Access-Control-Allow-Methods": "GET, POST, OPTIONS", Vary: "Origin" };
}

function json(obj, status, origem, extra = {}) {
  return new Response(JSON.stringify(obj), {
    status, headers: { "Content-Type": "application/json; charset=utf-8", ...cors(origem), ...extra },
  });
}

export async function buscar(q, env) {
  const fontes = {}, itens = [], avisos = {};
  const res = await Promise.allSettled([shopee(q, env), lomadee(q, env)]);
  ["Shopee", "Lomadee"].forEach((nome, k) => {
    const r = res[k];
    if (r.status === "fulfilled") {
      fontes[nome] = r.value.status; itens.push(...r.value.itens);
      if (r.value.falhas && r.value.falhas.length) avisos[nome] = r.value.falhas;
    }
    else { fontes[nome] = "erro"; avisos[nome] = [String(r.reason).slice(0, 80)]; console.log(nome, "falhou:", String(r.reason)); }
  });
  return { q, gerado: new Date().toISOString(), fontes, avisos, itens };
}

// ---------- cliques em "Ver na loja" ----------
// Guardados no KV "CLIQUES" (painel Cloudflare → Workers → vydescontos-busca → Configurações → Vinculações).
// Chave: c|AAAA-MM-DD|loja|origem|meio|campanha → número de cliques. Sem dado pessoal.
const curto = (v, n = 40) => String(v || "").toLowerCase().replace(/[^a-z0-9 _.-]/g, "").trim().slice(0, n) || "-";
export function chaveClique(d, hoje) {
  const loja = ["Shopee", "Mercado Livre", "Magalu", "Amazon", "Lomadee"].includes(d.l) ? d.l : "outra";
  return ["c", hoje, loja, curto(d.s), curto(d.m), curto(d.c)].join("|");
}
const hojeBRT = () => new Date(Date.now() - 3 * 3600e3).toISOString().slice(0, 10);

async function clique(req, env, origem) {
  if (!ORIGENS.includes(origem) || !env.CLIQUES) return new Response(null, { status: 204, headers: cors(origem) });
  let d = {};
  try { d = JSON.parse((await req.text()).slice(0, 600)); } catch (e) { return new Response(null, { status: 400 }); }
  const k = chaveClique(d, hojeBRT());
  const n = parseInt(await env.CLIQUES.get(k) || "0", 10) + 1;
  await env.CLIQUES.put(k, String(n), { expirationTtl: 400 * 86400 });
  return new Response(null, { status: 204, headers: cors(origem) });
}

// GET /cliques?dias=30 → totais por loja, por origem e por campanha (post)
async function relatorio(url, env, origem) {
  if (!env.CLIQUES) return json({ erro: "KV CLIQUES não vinculado" }, 503, origem);
  const dias = Math.min(parseInt(url.searchParams.get("dias") || "30", 10) || 30, 400);
  const desde = new Date(Date.now() - 3 * 3600e3 - (dias - 1) * 86400e3).toISOString().slice(0, 10);
  const out = { desde, total: 0, por_loja: {}, por_origem: {}, por_campanha: {}, por_dia: {} };
  let cursor;
  do {
    const r = await env.CLIQUES.list({ prefix: "c|", cursor });
    for (const { name } of r.keys) {
      const [, dia, loja, s, m, c] = name.split("|");
      if (dia < desde) continue;
      const n = parseInt(await env.CLIQUES.get(name) || "0", 10);
      const soma = (o, k) => (o[k] = (o[k] || 0) + n);
      out.total += n; soma(out.por_loja, loja); soma(out.por_origem, `${s}/${m}`); soma(out.por_dia, dia);
      if (c !== "-") soma(out.por_campanha, `${s}/${c}`);
    }
    cursor = r.list_complete ? null : r.cursor;
  } while (cursor);
  return json(out, 200, origem);
}

// ---------- travas ----------
// Limite por IP e por minuto (memória da instância: barra robôs e abuso; não é contabilidade exata).
const LIMITES = { "/buscar": 30, "/clique": 60, "/ir/shopee": 30 };
const janela = new Map();
export function passouDoLimite(ip, rota, agora = Date.now()) {
  const max = LIMITES[rota];
  if (!max || !ip) return false;
  const min = Math.floor(agora / 60000), k = `${rota}|${ip}`;
  const v = janela.get(k);
  if (!v || v.min !== min) { janela.set(k, { min, n: 1 }); if (janela.size > 5000) janela.clear(); return false; }
  v.n++;
  return v.n > max;
}

// Relatório de cliques só com a chave (Secret RELATORIO_CHAVE no Worker, criado pela Djeh).
function chaveOk(url, env) {
  const k = (env.RELATORIO_CHAVE || "").trim();
  return k.length >= 16 && url.searchParams.get("chave") === k;
}

// ---------- relógio (Cron Trigger da Cloudflare, "* * * * *") ----------
// O agendamento do GitHub Actions atrasa horas ou some. A Cloudflare roda este relógio todo minuto
// e, no horário certo, manda o GitHub rodar o robô (workflow_dispatch).
// Secret GITHUB_TOKEN (da Djeh): token fine-grained só deste repositório, permissão "Actions: Read and write".
// Horários em UTC (Brasília = UTC-3).
const REPO = "djehbarbosa-acompanha/vydescontos";
export const AGENDA = [
  { robo: "motor.yml", quando: ["10:47", "15:07", "22:11"] },     // 07h47, 12h07 (Reels), 19h11 (carrossel) BRT
  { robo: "stories.yml", quando: ["12:03", "16:03", "00:03"] },   // 09h03, 13h03, 21h03 BRT
  { robo: "comentarios.yml", aCada15: true, horas: [10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 0, 1, 2] }, // 07h–23h BRT
];

export function robosDaHora(data) {
  const h = data.getUTCHours(), m = data.getUTCMinutes();
  const hhmm = `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}`;
  return AGENDA.filter((a) => (a.quando && a.quando.includes(hhmm)) || (a.aCada15 && m % 15 === 0 && a.horas.includes(h))).map((a) => a.robo);
}

export async function dispararRobo(robo, env) {
  const r = await fetch(`https://api.github.com/repos/${REPO}/actions/workflows/${robo}/dispatches`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${(env.GITHUB_TOKEN || "").trim()}`, Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "vydescontos-relogio", "Content-Type": "application/json",
    },
    body: JSON.stringify({ ref: "main" }),
  });
  if (r.status !== 204) throw new Error(`${robo}: GitHub respondeu ${r.status} ${(await r.text()).slice(0, 200)}`);
  return true;
}

async function relogio(quando, env) {
  if (!env.GITHUB_TOKEN) { console.log("relógio: falta o Secret GITHUB_TOKEN"); return []; }
  const robos = robosDaHora(new Date(quando));
  const res = await Promise.allSettled(robos.map((r) => dispararRobo(r, env)));
  res.forEach((x, i) => console.log("relógio:", robos[i], x.status === "fulfilled" ? "disparado" : String(x.reason)));
  return robos;
}

export default {
  async scheduled(evento, env, ctx) {
    ctx.waitUntil(relogio(evento.scheduledTime, env));
  },

  async fetch(req, env, ctx) {
    const url = new URL(req.url), origem = req.headers.get("Origin") || "";
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: cors(origem) });
    if (url.pathname === "/") return json({ ok: true, servico: "Vydescontos busca ao vivo", ir_shopee: true }, 200, origem);
    const ip = req.headers.get("CF-Connecting-IP") || "";
    if (passouDoLimite(ip, url.pathname)) return json({ erro: "muitas buscas seguidas; tente em 1 minuto" }, 429, origem, { "Retry-After": "60" });
    if (url.pathname === "/clique" && req.method === "POST") return clique(req, env, origem);
    if (url.pathname === "/ir/shopee" && req.method === "GET") return irShopee(url, env);
    if (url.pathname === "/cliques" && req.method === "GET") {
      if (!chaveOk(url, env)) return json({ erro: "acesso restrito" }, 401, origem);
      return relatorio(url, env, origem);
    }
    if (url.pathname !== "/buscar" || req.method !== "GET") return json({ erro: "não encontrado" }, 404, origem);
    // só o próprio site usa a busca (o navegador manda o Origin; outros sites e robôs ficam de fora)
    if (!ORIGENS.includes(origem)) return json({ erro: "uso permitido só pelo site vydescontos.com.br" }, 403, origem);

    const q = (url.searchParams.get("q") || "").trim().replace(/\s+/g, " ").slice(0, 80);
    if (q.length < 2) return json({ erro: "busca muito curta" }, 400, origem);

    // cache por termo (independe da origem); CORS é aplicado na saída
    const chave = new Request(`https://cache.vydescontos/buscar?q=${encodeURIComponent(norm(q))}`);
    const cache = typeof caches !== "undefined" ? caches.default : null;
    if (cache) {
      const hit = await cache.match(chave);
      if (hit) return json(await hit.json(), 200, origem, { "X-Cache": "HIT" });
    }
    const out = await buscar(q, env);
    const algumOk = Object.values(out.fontes).some((v) => v === "ok" || v === "parcial");
    const tudoOk = Object.values(out.fontes).every((v) => v === "ok" || v === "parcial");
    if (cache && tudoOk) {  // com alguma loja falhando, não guarda: a próxima busca tenta de novo
      const seg = Object.values(out.fontes).every((v) => v === "ok") ? CACHE_SEG : 5 * 60; // parcial: guarda pouco
      ctx.waitUntil(cache.put(chave, new Response(JSON.stringify(out), {
        headers: { "Content-Type": "application/json", "Cache-Control": `public, max-age=${seg}` },
      })));
    }
    return json(out, algumOk ? 200 : 502, origem, { "Cache-Control": "public, max-age=300" });
  },
};
