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
                        lote com mais de 7 dias fica no buscador até 45 dias SEM preço ("Ver preço na loja"): carregar_vencidos()
  amazon.py             lote Amazon (sem preço)
  filtro.py             critérios de qualidade e bloqueios; `ganho()` = comissão estimada em R$ (pesa no que o motor procura e nos destaques, NUNCA na ordem da busca)
  catalogo.py           catálogo do buscador (1x/dia após 6h BRT) + histórico de preços
  vitrine.py            gera docs/index.html (home)
  paginas.py            páginas por categoria p/ Google (docs/c/*.html + sitemap), refeitas com o catálogo; lista em PAGINAS
  cards.py, og.py       artes dos cards e capa de compartilhamento (docs/og.jpg)
  insta.py              estratégia do Instagram: tema do dia, faixa de preço, seleção, legendas, UTM, direct
  artes.py              artes do Instagram (visual do site: escuro, ciano→verde), feed 1080x1350 e vertical 1080x1920
  reels.py              Reels "Procurei X até R$ Y" (12h) → docs/reels/ + data/reels_post.json
  jingle.py             música própria do Reels (sintetizada, presa às trocas de tela)
  vy.py                 Vy, assistente virtual (IA) que narra o Reels (HeyGen API v3, Secret HEYGEN_API_KEY): bolha no canto + voz;
                        sem chave/avatar ou com erro sai o Reels normal. Setup pelo workflow "Vy (HeyGen)" (criar, vozes, teste, apresentacao) → data/vy.json
  vy_apresentacao.py    vídeo da Vy explicando o site (p/ fixar no perfil) → docs/vy/apresentacao.mp4 + data/apresentacao_post.json; não publica
  vy_vsl.py             VSL da Vy para impulsionar (~45 s, mesma montagem da apresentação): workflow "Vy (HeyGen)" → vsl / publicar_vsl
                        → docs/vy/vsl.mp4 + data/vsl_post.json. Sem preço falado; comissão não é falada (fica na legenda e no site)
  ig_post.py            carrossel temático ou educativo (19h) → docs/ig/AAAA-MM-DD/ + data/carrossel_post.json
  educativos.json       conteúdo dos educativos (terça e sexta)
  stories.py            stories: 9h/13h publicados pela API (docs/stories/, "publicar" depois do push); 21h e pedidos "busca …" → Telegram da Djeh
  previa_ig.py          prévia de tudo SEM publicar (pasta previa_ig/, fora do git)
  ig.py, social.py, telegram.py   publicação (social.py roda depois do push)
  comentarios.py        robô "Comenta LINK" no Instagram (links do post + link de busca) e "COMPARA + produto" (comentário ou direct)
  metricas.py           métricas do Instagram (alcance, visualizações, salvamentos, envios) 1x/dia às 21h → data/ig_metricas.json;
                        resumo da semana no Telegram da Djeh toda segunda (`python motor/metricas.py relatorio` mostra na hora)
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
  clique.js             conta cliques em "Ver na loja" (loja + origem UTM) no Worker → /cliques
  ig/, reels/           artes e vídeos do Instagram (precisam estar públicos para a API)
  busca.html            buscador (estático, lê /catalogo.json); sem busca mostra "Achados de hoje" (marca, desconto real, nota ≥4,7, ≥1000 vendas; título muda no 12.12/Natal/Black Friday)
  catalogo.json         gerado por catalogo.py: {data, gerado, lojas, itens:[{i,l,t,p,d,n,v,img,u,c,a?,m?,x?,h?}]}
  posts.html            artes de carrossel (?post=<nome>)
  logo.html, marca/     logo (gradiente ciano→verde)
config.json             filtros, vagas por loja (ml_por_rodada, magalu_por_rodada), loja_propria, bloqueios
.github/workflows/
  motor.yml             ~08h47, 12h07, 19h11 BRT + manual (workflow_dispatch)
  stories.yml           9h03, 13h03, 21h03 BRT (stories para o Telegram da Djeh)
  comentarios.yml       a cada 15 min (direct + pedidos de story pelo Telegram)
  (os horários acima são disparados pelo relógio da Cloudflare no Worker, não pelo schedule do GitHub; ver worker/LEIAME.md)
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

## Instagram @vydescontos (estratégia desde 01/12/2026)
Objetivo: levar gente ao site e fazer clicar numa oferta (métrica = cliques, não curtidas). Regras em `config.json → instagram_estrategia`.
- **Bio:** link curto `vydescontos.com.br/buscar` (docs/buscar/ redireciona para `busca.html?utm_source=instagram&utm_medium=bio&utm_campaign=bio`) (texto em `instagram_estrategia.bio`; a Djeh troca no app).
- **Reels 12h:** "Procurei X até R$ Y nas 4 lojas e achei isso" (mesma busca do site), ~13 s, 3 achados, "a partir de R$ X" já no 1º segundo,
  fecha com "Busca o seu no link da bio" + "Manda pra quem vive comprando online".
  Música: jingle próprio gerado por `motor/jingle.py` (variante em `instagram_estrategia.jingle`, padrão "alegre": pop dançante de 122 bpm,
  bumbo em todo tempo, palmas, acordes no contratempo; a batida entra com a digitação e um "plim" leve de 2 notas marca cada troca de tela). Nunca usar música de terceiros.
- **Feed 19h (desde 05/12/2026):** seg casa · ter educativo · qua **Comparação** · qui educativo · sex **Preço caiu** · sáb educativo · dom mais vendidos.
  Campanha troca só o tema dos carrosséis/Reels/stories; educativo, Comparação e Preço caiu continuam — exceto no `dia_forte` da campanha (ex.: 12/12), que vira carrossel da campanha com `gancho_dia_forte`.
  `alta_ignorar`: termos do radar "em alta" sem apelo (fita, fusível, lençol…) que não viram Reels/stories. Reels/stories desses dias usam `tema_apoio`.
  - Comparação: mesma busca em cada loja (só se os preços forem parecidos, até 1,8x); sem itens de 2 lojas, "mesma busca, 3 escolhas"
    (mais barato · mais vendido · melhor nota). Nunca dizer que é o mesmo produto.
  - Preço caiu: preço de hoje = menor do nosso histórico, queda ≥15% e ≥14 dias de histórico; sem isso, vai carrossel do tema de apoio.
  - Educativos em `motor/educativos.json` (7; passa por todos sem repetir na semana).
- **Stories:** 9h e 13h publicados sozinhos pela API (`stories_automaticos`; arte diz "Compare no link da bio"; 13h tem o story "COMPARA + produto").
  A API não põe figurinha de link nem enquete → 21h vai para o Telegram da Djeh (TELEGRAM_MEU_CHAT) e ela posta. Se a API falhar, a arte vai para o Telegram.
  Pedido pelo Telegram: "busca air fryer até 300" → arte com o link (lido a cada 15 min).
- **Em alta:** se `docs/catalogo.json` traz `alta` (termos do radar `motor/alta.py`), Reels, stories e Comparação usam primeiro os termos em alta
  que combinam com o tema do dia; carrosséis põem na frente os itens com `q=1`. Sem o radar, segue o rodízio normal.
- **COMPARA:** quem comenta ou manda no direct "COMPARA air fryer" recebe o mais barato entre os 5 mais bem avaliados de cada loja + link da busca.
  Ler o direct precisa da permissão de mensagens do Instagram no app da Meta; sem ela, só o comentário funciona.
- **Produtos:** até R$ 150 e preços parecidos no mesmo post (faixas 30/50/80/100/150); nota ≥4,6; ≥100 vendas (Magalu sem vendas no lote passa);
  desconto real (≥15%); >70% só com histórico; Shopee, ML e Magalu (Amazon fora do Instagram); sem repetir em 14 dias; lista `evitar`.
- **Textos:** gancho · frase com palavras de busca (produto + barato + lojas) · lista · "📌 Salva…" · "📤 Manda pra quem…" · "💬 Comenta LINK…" ·
  "🔎 Procure qualquer coisa no link da bio" · aviso · até 5 hashtags. Alcance: salvar e enviar pesam mais que curtir.
- **Medição:** Shopee com subIds `instagram` + post (ex.: `car20261207`); links do site com `utm_*`; cliques em "Ver na loja" no Worker
  (`/clique`, relatório em `/cliques?dias=30`, precisa do KV `CLIQUES`, ver `worker/LEIAME.md`). ML: etiqueta própria ainda não criada.
- **Vy (IA):** sempre se apresenta como IA (selo na tela + linha na legenda), nunca dá depoimento ("comprei/usei"); só fala preço, nota e loja do catálogo.
- **Alcance (10/12/2026):** Reels com 0–6 visualizações e 17 seguidores. Suspeita: conteúdo visto como "não original" (telas fixas com
  fotos das lojas, sem voz nem pessoa). Proposta à Djeh: Reels gravados por ela 2–3x/semana e menos Reels automáticos; ela escolheu,
  por ora, só a medição (metricas.py). Conferir os números antes de mudar de novo.
- Testar sem publicar: `python motor/previa_ig.py --feed-dia 2026-12-07` (no Windows: `pip install pillow imageio-ffmpeg`).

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
Trocar a bio do Instagram · criar e vincular o KV `CLIQUES` no Worker e reimplantar `worker/busca.js` · etiqueta "instagram" no ML ·
Afiliação às marcas na Lomadee · dados de pagamento no Influenciador Magalu (PIS, banco, endereço) · ativar Programa de Afiliados da Vyra na Shopee · registro INPI.

## Conhecidos
- Shopee às vezes devolve "System Error 10000" → o motor só pula a rodada.
- Robôs não rodaram no horário → ver o Secret GITHUB_TOKEN do Worker (token `vydescontos-relogio`, pode ter vencido) e os logs do Worker.
- Token do Instagram (IG_TOKEN, tipo EAA) pode expirar → gerar de novo no app "Vydescontos Motor" (1479734344115395), portfólio "Vydescontos" (2162675531350759, **não excluir**); a Djeh atualiza o Secret.
- WhatsApp com capa antiga → compartilhar `vydescontos.com.br/?v=2`.
