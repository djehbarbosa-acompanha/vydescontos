# Vydescontos — instruções para o Claude Code

Site de ofertas e buscador/comparador de preços com links de afiliada da Djéssica (Djeh).
Site: https://vydescontos.com.br (GitHub Pages, pasta `docs/`, domínio em `docs/CNAME`).
Instagram: @vydescontos. Responder sempre em **português**.

## Regras que não se negociam
- **Nunca** digitar, gravar, imprimir ou commitar senha, token, chave de API ou Secret. Eles ficam em GitHub → Settings → Secrets, e quem preenche é a Djeh.
- Códigos de verificação, aceite de termos e validação de identidade são sempre da Djeh.
- Publicar post, enviar mensagem ou mudar algo público fora do fluxo automático já aprovado precisa de "sim" dela.
- Nada de depoimento falso, preço "de/por" inventado ou desconto que não seja real.
- **Vyra Semijoias** (loja própria, shopId 393802109): link direto, **sem** afiliada.
- **Amazon:** não mostrar preço nem desconto até liberar a Creators API (10 vendas qualificadas em 30 dias). Exibir "Ver preço na loja".
- Sem scraping agressivo. Ofertas de ML, Magalu e Amazon entram por **lotes** (CSV), não por robô contra a loja.
- Bloquear réplicas e marcas (`config.json → bloqueio_replicas`); sem bebida alcoólica.

## Arquitetura
```
motor/                  Python 3.12, roda no GitHub Actions (só depende de pillow + ffmpeg)
  main.py               orquestra: Shopee + lotes → filtro → artes → vitrine → catálogo
  shopee.py             API de afiliado Shopee (GraphQL productOfferV2; offerLink já é afiliado)
  mercadolivre.py       carrega lotes CSV: carregar() p/ ML, carregar_magalu() p/ Magalu
  amazon.py             lote Amazon (sem preço)
  filtro.py             critérios de qualidade e bloqueios
  catalogo.py           catálogo do buscador (1x/dia após 6h BRT) + histórico de preços
  vitrine.py            gera docs/index.html (home)
  cards.py, og.py       artes dos cards e capa de compartilhamento (docs/og.jpg)
  reels.py, ig.py, social.py, telegram.py   redes sociais
  comentarios.py        robô "Comenta LINK" no Instagram
  teste.py              teste de conexões (Shopee, IG, Lomadee)
data/                   estado versionado (o motor commita)
  ml/AAAA-MM-DD.csv     lotes Mercado Livre (valem 7 dias)
  magalu/AAAA-MM-DD.csv lotes Magalu (valem 7 dias)
  amazon/AAAA-MM-DD.csv lotes Amazon (valem 7 dias)
  precos.json           histórico próprio {id: [[data, preço], ...]}, 90 dias
  vyra.csv              peças da Vyra (item_id;titulo;preco;imagem;desconto). A API de afiliados só traz peças
                        inscritas no Programa de Afiliados; motor/vyra.py junta as duas fontes. Atualizar quando mudar o catálogo da loja.
  historico.json, rodada.json, posts_ig.json, comentarios.json
docs/                   site publicado
  index.html            vitrine (gerada — não editar à mão, editar vitrine.py)
  busca.html            buscador (estático, lê /catalogo.json)
  catalogo.json         gerado por catalogo.py: {data, gerado, lojas, itens:[{i,l,t,p,d,n,v,img,u,c,a?,m?,x?,h?}]}
  posts.html            artes de carrossel (?post=<nome>)
  logo.html, marca/     logo (gradiente ciano→verde)
config.json             filtros, vagas por loja (ml_por_rodada, magalu_por_rodada), loja_propria, bloqueios
.github/workflows/
  motor.yml             08h, 12h, 19h BRT + manual (workflow_dispatch)
  comentarios.yml       a cada 15 min
  teste.yml, instalar.yml
```
Campos do catálogo: i=id, l=loja, t=título, p=preço, d=% desconto, n=nota, v=vendas, img, u=link afiliado, c=categoria, a=preço "de", m/x=mín/máx 30 dias, h=dias de histórico.

## Como rodar localmente
```bash
pip install pillow
python motor/main.py                 # precisa dos Secrets como variáveis de ambiente (pedir à Djeh para exportar; nunca gravar)
FORCAR_CATALOGO=1 python motor/main.py   # força refazer o catálogo
python -m http.server -d docs 8000   # ver o site em http://localhost:8000
```
Sem os Secrets, dá para testar `vitrine.py`, `catalogo.py` (parte de lotes) e `docs/busca.html` com o `docs/catalogo.json` atual.
O motor faz commit em `data/` e `docs/`: sempre `git pull --rebase` antes de dar push.

## Afiliados
- **Shopee:** API de afiliado (Secrets SHOPEE_APP_ID / SHOPEE_SECRET).
- **Mercado Livre:** afiliada ativa (matt_word db20251021132803, matt_tool 43474324). Sem API (DevCenter negado, busca pública 403).
  Links `meli.la` gerados no Gerador oficial https://www.mercadolivre.com.br/afiliados/linkbuilder (precisa do Chrome logado da Djeh).
- **Magalu (Influenciador Magalu):** loja `magazinein_2469289`. Link = `https://www.magazinevoce.com.br/magazinein_2469289/` + caminho do produto (`slug/p/sku/cat/sub/`).
  Usar **só itens vendidos pela Magalu (1p)**: comissão 4–12% contra 2–4% no marketplace. Dados no `__NEXT_DATA__` da página: `price.price`="de", `price.fullPrice`="por", `price.bestPrice`=Pix, `seller.category`="1p".
- **Amazon:** tag `vydescontos-20` → `https://www.amazon.com.br/dp/ASIN?tag=vydescontos-20`.
- **Lomadee:** canal "vydescontos", Secret LOMADEE_API_KEY; deep link `lmdee.link/deep/vydescontos?url=…`; preço vem em reais. Por ora só lojas pequenas.

## Lotes semanais (segunda de manhã)
Use o comando `/lote-semanal` (arquivo `.claude/commands/lote-semanal.md`). Exige o Chrome da Djeh conectado (só **um** Chrome conectado).
Critérios:
- **ML:** mercadolivre.com.br/ofertas págs. 1–5; desconto 20–70%, nota ≥4,6, ≥100 vendidos. Se o card mostra preço "no Pix", usar o preço normal e recalcular o desconto. ~16 itens.
- **Magalu:** vendido pela Magalu, desconto 20–70%, nota ≥4,5, ≥20 avaliações. ~24 itens. Seleções mudam de nome (ex.: `ofertasdodia`, `relampago…`); achar na home da loja.
- **Amazon:** ~16 itens bem avaliados, só ASIN + título + imagem (sem preço).
- Sempre sem bebida alcoólica e sem genérico duvidoso. Ver o formato exato copiando o CSV mais recente da mesma pasta.

## Roadmap (buscador estilo Skyscanner)
- **Fase 1 (no ar 01/12/2026):** `docs/busca.html` + catálogo diário (~1.100 itens) + histórico de preços próprio.
  Pendente: ampliar `TERMOS` em catalogo.py (categorias fracas: panela, air fryer…) e lotes maiores de ML/Magalu; medir cliques.
- **Fase 2 (no ar 01/12/2026):** busca ao vivo (Shopee + Lomadee) via Cloudflare Worker `worker/busca.js`,
  em https://vydescontos-busca.djehbarbosa.workers.dev (detalhes e como atualizar em `worker/LEIAME.md`).
  O `docs/busca.html` junta o resultado ao vivo com o catálogo do dia. Teste: `node worker/teste.mjs`.
- **Fase 3:** Amazon via API (após 10 vendas); busca conversando com IA; resumo de avaliações.
- **Fase 4:** alertas de preço (WhatsApp/Telegram).
- Proteção: marca e software no INPI (Djeh). PF por enquanto; CNPJ quando a renda justificar.

## Pendências do lado da Djeh
Afiliação às marcas na Lomadee · dados de pagamento no Influenciador Magalu (PIS, banco, endereço) · ativar Programa de Afiliados da Vyra na Shopee · registro INPI.

## Conhecidos
- Shopee às vezes devolve "System Error 10000" → o motor só pula a rodada.
- Token do Instagram (IG_TOKEN, tipo EAA) pode expirar → gerar de novo no app "Vydescontos Motor" (1479734344115395), portfólio "Vydescontos" (2162675531350759, **não excluir**); a Djeh atualiza o Secret.
- WhatsApp com capa antiga → compartilhar `vydescontos.com.br/?v=2`.
