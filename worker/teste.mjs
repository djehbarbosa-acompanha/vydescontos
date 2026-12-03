// Teste do Worker sem chaves reais: simula as respostas da Shopee e da Lomadee.
// Rodar: node worker/teste.mjs
import assert from "node:assert/strict";
import w, { passouDoLimite, robosDaHora, dispararRobo, chaveClique, assinaturaShopee, bloqueado, linkLomadee, categoria, lojaDoLink } from "./busca.js";
assert.equal(lojaDoLink("https://www.magazinemateus.com.br/kit/p"), "magazinemateus.com.br");

// assinatura igual à do motor/shopee.py: sha256(app_id + ts + payload + secret)
// (valor conferido com hashlib.sha256(b"12{}s") no Python)
assert.equal(await assinaturaShopee("1", "2", "{}", "s"), "2cc4036e3914ea971a10a6cb449528b81d70af5999de82bd661d8d63548f2ef6");

assert.equal(bloqueado("Tênis Nike Air Max primeira linha", "Loja X"), true);
assert.equal(bloqueado("Tênis estilo casual", "Loja X"), false);
assert.equal(bloqueado("Capa para iPhone 15", "Loja X"), false);
assert.equal(bloqueado("Tênis Nike Revolution", "Nike Store Oficial"), false);
assert.equal(bloqueado("Kit Cerveja Artesanal 6 garrafas", "Loja X"), true);
assert.equal(categoria("Kit Teclado e Mouse sem fio"), "tech");
assert.match(linkLomadee({ url: "https://www.loja.com/p/1" }), /^https:\/\/lmdee\.link\/deep\/vydescontos\?url=https%3A/);
assert.equal(linkLomadee({ url: "x", link: "https://lmdee.link/abc" }), "https://lmdee.link/abc");

let pedidos = [];
globalThis.fetch = async (url, op = {}) => {
  pedidos.push({ url: String(url), op });
  if (String(url).includes("shopee")) {
    return new Response(JSON.stringify({ data: { productOfferV2: { nodes: [
      { itemId: 1, productLink: "https://shopee.com.br/product/9/1", productName: "Kit Teclado e Mouse Sem Fio", priceMin: "79.90", priceDiscountRate: 30, imageUrl: "i1", offerLink: "https://s.shopee.com.br/a", shopName: "Tech", sales: 5000, ratingStar: 4.8 },
      { itemId: 2, productLink: "https://shopee.com.br/product/9/2", productName: "Kit Teclado Mouse nota baixa", priceMin: "50", priceDiscountRate: 0, imageUrl: "i2", offerLink: "https://s.shopee.com.br/b", shopName: "X", sales: 9000, ratingStar: 3.9 },
      { itemId: 3, shopName: "Vyra Semijoias", productName: "Colar Vyra", priceMin: "39.9", priceDiscountRate: 0, imageUrl: "i3", offerLink: "https://s.shopee.com.br/afiliado", productLink: "https://shopee.com.br/product/393802109/3", sales: 3, ratingStar: 0 },
    ] } } }));
  }
  return new Response(JSON.stringify({ count: 1, data: [
    { id: "L1", available: true, name: "Combo Teclado e Mouse USB", url: "https://www.kabum.com.br/p/1", images: [{ url: "img" }],
      options: [{ id: "o1", images: null, pricing: [{ price: 89.9, listPrice: 129.9 }] }] },
    { id: "L1", available: true, name: "Combo Teclado e Mouse USB", url: "https://www.kabum.com.br/p/1", images: [{ url: "img" }],
      options: [{ id: "o1", images: null, pricing: [{ price: 89.9, listPrice: 129.9 }] }] },
    { id: "L2", available: false, name: "Teclado esgotado", url: "https://www.kabum.com.br/p/2", options: [{ pricing: [{ price: 10 }] }] },
  ] }));
};

const env = { SHOPEE_APP_ID: "123", SHOPEE_SECRET: "abc", LOMADEE_API_KEY: "k" };
const ctx = { waitUntil() {} };
const r = await w.fetch(new Request("https://x.workers.dev/buscar?q=kit%20teclado%20e%20mouse", { headers: { Origin: "http://localhost:8000" } }), env, ctx);
assert.equal(r.status, 200);
assert.equal(r.headers.get("Access-Control-Allow-Origin"), "http://localhost:8000");
const d = await r.json();
assert.deepEqual(d.fontes, { Shopee: "ok", Lomadee: "ok" });
const ids = d.itens.map((x) => x.i);
assert.deepEqual(ids, ["shopee-1", "casa-3", "lomadee-L1"]);
const vyra = d.itens.find((x) => x.i === "casa-3");
assert.equal(vyra.u, "https://shopee.com.br/product/393802109/3"); // sem afiliada
assert.equal(vyra.l, "Vyra Semijoias");
const lom = d.itens.find((x) => x.i === "lomadee-L1");
assert.equal(lom.p, 89.9); assert.equal(lom.a, 129.9); assert.equal(lom.d, 31); assert.equal(lom.l, "kabum.com.br"); assert.equal(lom.img, "img");
const sh = d.itens.find((x) => x.i === "shopee-1");
assert.equal(sh.a, 114.14); assert.equal(sh.c, "tech");
// cabeçalho de autorização no formato da Shopee, sem vazar o secret
const auth = pedidos.find((x) => x.url.includes("shopee")).op.headers.Authorization;
assert.match(auth, /^SHA256 Credential=123, Timestamp=\d+, Signature=[0-9a-f]{64}$/);
assert.ok(!auth.includes("abc"));

// sem chaves: responde 502 dizendo o que falta, sem quebrar
const r2 = await w.fetch(new Request("https://x.workers.dev/buscar?q=fone", { headers: { Origin: "https://vydescontos.com.br" } }), {}, ctx);
assert.equal(r2.status, 502);
assert.deepEqual((await r2.json()).fontes, { Shopee: "sem chave", Lomadee: "sem chave" });

// uma loja caindo não derruba a outra
globalThis.fetch = async (url) => String(url).includes("shopee") ? Promise.reject(new Error("System Error 10000"))
  : new Response(JSON.stringify({ data: [] }));
const d3 = await (await w.fetch(new Request("https://x.workers.dev/buscar?q=fone", { headers: { Origin: "https://vydescontos.com.br" } }), env, ctx)).json();
assert.deepEqual(d3.fontes, { Shopee: "erro", Lomadee: "ok" });

// "System Error 10000" na 1ª tentativa e sucesso na 2ª
let vezes = 0;
globalThis.fetch = async (url) => {
  if (!String(url).includes("shopee")) return new Response(JSON.stringify({ data: [] }));
  vezes++;
  if (vezes === 1) return new Response(JSON.stringify({ errors: [{ message: "error [10000]: System Error", extensions: { code: 10000 } }] }));
  return new Response(JSON.stringify({ data: { productOfferV2: { nodes: [] } } }));
};
const d5 = await (await w.fetch(new Request("https://x.workers.dev/buscar?q=fone", { headers: { Origin: "https://vydescontos.com.br" } }), env, ctx)).json();
assert.equal(d5.fontes.Shopee, "ok"); assert.equal(vezes, 5); // 4 fatias + 1 nova tentativa

const r4 = await w.fetch(new Request("https://x.workers.dev/buscar?q=a", { headers: { Origin: "https://vydescontos.com.br" } }), env, ctx);
assert.equal(r4.status, 400);

// sem Origin do site (curl, outro site): 403
const r6 = await w.fetch(new Request("https://x.workers.dev/buscar?q=fone"), env, ctx);
assert.equal(r6.status, 403);
// relatório de cliques só com a chave
const r7 = await w.fetch(new Request("https://x.workers.dev/cliques"), { ...env, RELATORIO_CHAVE: "x".repeat(20) }, ctx);
assert.equal(r7.status, 401);
// limite por minuto
let bloq = false;
for (let i = 0; i < 31; i++) bloq = passouDoLimite("1.2.3.4", "/buscar", 1000);
assert.equal(bloq, true);
assert.equal(passouDoLimite("1.2.3.4", "/buscar", 61000), false); // minuto seguinte libera
assert.equal(passouDoLimite("5.6.7.8", "/buscar", 1000), false);

console.log("Worker: todos os testes passaram");

// cliques em "Ver na loja": chave sem dado pessoal e KV em memória
assert.equal(chaveClique({ l: "Shopee", s: "instagram", m: "story", c: "st20261202091" }, "2026-12-02"), "c|2026-12-02|Shopee|instagram|story|st20261202091");
assert.equal(chaveClique({ l: "<script>", s: "" }, "2026-12-02"), "c|2026-12-02|outra|-|-|-");
{
  const kv = new Map();
  const env2 = { ...env, RELATORIO_CHAVE: "chave-de-teste-123456", CLIQUES: { get: async (k) => kv.get(k) ?? null, put: async (k, v) => kv.set(k, v),
    list: async ({ prefix }) => ({ keys: [...kv.keys()].filter((k) => k.startsWith(prefix)).map((name) => ({ name })), list_complete: true }) } };
  const post = () => new Request("https://w/clique", { method: "POST", headers: { Origin: "https://vydescontos.com.br" },
    body: JSON.stringify({ l: "Mercado Livre", s: "instagram", m: "direct", c: "car20261207" }) });
  assert.equal((await w.fetch(post(), env2, ctx)).status, 204);
  await w.fetch(post(), env2, ctx);
  const fora = new Request("https://w/clique", { method: "POST", headers: { Origin: "https://outro.com" }, body: "{}" });
  await w.fetch(fora, env2, ctx);
  const rel = await (await w.fetch(new Request("https://w/cliques?dias=7&chave=chave-de-teste-123456"), env2, ctx)).json();
  assert.equal(rel.total, 2); assert.equal(rel.por_loja["Mercado Livre"], 2); assert.equal(rel.por_campanha["instagram/car20261207"], 2);
  console.log("cliques: ok");
}

// relógio: horários (UTC) -> robôs
{
  const em = (hhmm) => robosDaHora(new Date(`2026-12-02T${hhmm}:00Z`));
  assert.deepEqual(em("10:47"), ["motor.yml"]);
  assert.deepEqual(em("12:03"), ["stories.yml"]);
  assert.deepEqual(em("00:03"), ["stories.yml"]);
  assert.deepEqual(em("15:00"), ["comentarios.yml"]);
  assert.deepEqual(em("15:07"), ["motor.yml"]);
  assert.deepEqual(em("22:11"), ["motor.yml"]);
  assert.deepEqual(em("05:00"), []);      // 02h BRT: robô de comentários dorme
  assert.deepEqual(em("10:48"), []);
  let pedido;
  globalThis.fetch = async (url, op) => { pedido = { url: String(url), op }; return new Response(null, { status: 204 }); };
  await dispararRobo("motor.yml", { GITHUB_TOKEN: "tk" });
  assert.equal(pedido.url, "https://api.github.com/repos/djehbarbosa-acompanha/vydescontos/actions/workflows/motor.yml/dispatches");
  assert.equal(JSON.parse(pedido.op.body).ref, "main");
  assert.equal(pedido.op.headers.Authorization, "Bearer tk");
  globalThis.fetch = async () => new Response("Bad credentials", { status: 401 });
  await assert.rejects(dispararRobo("motor.yml", { GITHUB_TOKEN: "x" }), /401/);
  console.log("relógio: ok");
}
