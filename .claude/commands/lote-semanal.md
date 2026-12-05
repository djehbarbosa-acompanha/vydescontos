Monte os lotes semanais de Mercado Livre, Magalu e Amazon do Vydescontos e salve no repositório.

Antes de tudo, leia `data/alta.json` (radar em alta do motor): os `termos` são o que mais está vendendo agora. Priorize esses assuntos nos três lotes.

Pré-requisito: o Chrome da Djeh conectado (Claude in Chrome), logado no Mercado Livre. Se houver mais de um navegador conectado ou o Chrome não responder, pare e avise.

1. **Mercado Livre** (~16 itens)
   - Leia os cards `.poly-card` de https://www.mercadolivre.com.br/ofertas?page=1 até page=5 (parse do innerText do card).
   - Metade dos itens deve vir do que está em alta: https://www.mercadolivre.com.br/mais-vendidos (categorias do momento) e dos termos de `data/alta.json`, desde que tenham desconto real.
   - Filtre: desconto 20–70%, nota ≥4,6, ≥100 vendidos, sem bebida alcoólica, sem genérico duvidoso, variedade de categorias.
   - Se o card mostrar preço "no Pix", use o preço "ou R$" (não Pix) e recalcule o desconto sobre o preço "de".
   - Gere os links no https://www.mercadolivre.com.br/afiliados/linkbuilder: cole as URLs no textarea (setter nativo + evento input), clique em Gerar e leia os links `meli.la` do textarea de resultado (mesma ordem).
   - Salve em `data/ml/AAAA-MM-DD.csv` no mesmo formato do CSV mais recente dessa pasta.
2. **Magalu** (~24 itens)
   - Páginas públicas de https://www.magazinevoce.com.br/magazinein_2469289/ (seleções do momento na home: ofertasdodia, relampago…, e a seleção de mais vendidos, se houver). Se o Chrome bloquear por "categoria de segurança", use o navegador próprio do Claude.
   - Dados no `__NEXT_DATA__`: só `seller.category == "1p"`; "de"=`price.price`, "por"=`price.fullPrice`; nota `rating.score`, avaliações `rating.count`.
   - Filtre: desconto 20–70%, nota ≥4,5, ≥20 avaliações, sem bebida alcoólica.
   - Salve em `data/magalu/AAAA-MM-DD.csv` (link e imagem podem ir só com o caminho).
3. **Amazon** (~16 itens): de preferência da lista Mais Vendidos (https://www.amazon.com.br/gp/bestsellers) nas categorias dos termos em alta; produtos bem avaliados, só ASIN, título, imagem e categoria — **sem preço**. Salve em `data/amazon/AAAA-MM-DD.csv`.
4. Rode `python -c "import sys; sys.path.insert(0,'motor'); import mercadolivre, amazon; print(len(mercadolivre.carregar_magalu()))"` (ou equivalente) para validar que os lotes carregam.
5. Commit "Lotes semanais AAAA-MM-DD", `git pull --rebase`, push. Dispare o workflow "Motor de ofertas" (workflow_dispatch) e confira em ~3 min se os itens entraram em vydescontos.com.br.
6. Resuma para a Djeh em 3–4 linhas: quantos itens por loja e qualquer problema.
