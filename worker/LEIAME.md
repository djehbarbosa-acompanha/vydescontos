# Busca ao vivo (Cloudflare Worker)

O `busca.html` já procura no catálogo do dia. Com este Worker no ar, cada busca também consulta
**na hora** a Shopee e as lojas da Lomadee e junta tudo, com o link de afiliada de cada uma.
Mercado Livre, Magalu e Amazon continuam vindo dos lotes semanais (não têm busca liberada).

O Worker existe para **guardar as chaves**: elas ficam no Cloudflare, nunca no site.

## O que ele faz
- `GET /buscar?q=kit teclado e mouse` → até ~200 itens da Shopee (4 fatias de 50: mais vendidos págs. 1–2,
  relevância e menor preço; `FATIAS_SHOPEE`) + até 120 da Lomadee (3 páginas de 40), sem repetidos.
- `fontes`: "ok", "parcial" (alguma fatia falhou, o resto vem), "erro" ou "sem chave"; `avisos` diz o que falhou.
- Filtros iguais aos do catálogo: nota ≥ 4,5 e ≥ 50 vendas na Shopee, bloqueio de réplicas/marcas
  (cópia de `config.json → bloqueio_replicas`) e sem bebida alcoólica.
- Vyra Semijoias: link direto, sem afiliada.
- Guarda cada busca por 30 min (não gasta a API à toa). Só responde ao site vydescontos.com.br.
- Se uma loja falhar (ex.: "System Error 10000" da Shopee), a outra continua.

## No ar
- Endereço: https://vydescontos-busca.djehbarbosa.workers.dev (conta Cloudflare da Djeh, Worker `vydescontos-busca`).
- Secrets cadastrados lá: `SHOPEE_APP_ID`, `SHOPEE_SECRET`, `LOMADEE_API_KEY`.
- Para atualizar o código: painel Cloudflare → Workers e Pages → vydescontos-busca → Editar código →
  colar o conteúdo de `worker/busca.js` → Implantar.
- Teste: `https://vydescontos-busca.djehbarbosa.workers.dev/buscar?q=air fryer` deve mostrar
  `"fontes":{"Shopee":"ok","Lomadee":"ok"}`.

## Cliques em "Ver na loja" (desde 01/12/2026)
O site (`docs/clique.js`) avisa o Worker a cada clique para uma loja: `POST /clique` com loja + origem (utm_source/medium/campaign).
Nada pessoal é guardado. Relatório: `https://vydescontos-busca.djehbarbosa.workers.dev/cliques?dias=30&chave=SUA_CHAVE`
(o relatório só abre com a chave: Secret `RELATORIO_CHAVE` no Worker, com 16+ caracteres, criado pela Djeh)
(totais por loja, origem, campanha/post e dia).
Para ligar (uma vez, no painel da Cloudflare):
1. Workers e Pages → KV → Criar namespace `vydescontos-cliques`.
2. Worker `vydescontos-busca` → Configurações → Vinculações → Adicionar → Namespace KV: nome da variável `CLIQUES`, namespace `vydescontos-cliques`.
3. Editar código → colar o `worker/busca.js` novo → Implantar.
Sem o KV, o `/clique` só responde 204 e não conta nada (o site não quebra).

## Travas (desde 01/12/2026)
- `/buscar` só responde ao site (cabeçalho Origin de vydescontos.com.br ou localhost:8000); outros sites e robôs recebem 403.
- Limite por IP: 30 buscas e 60 cliques por minuto (429 acima disso).
- `/cliques` exige `?chave=` igual ao Secret `RELATORIO_CHAVE`.

## Relógio dos robôs (desde 02/12/2026)
O agendamento do GitHub Actions atrasava ou pulava rodadas (ex.: o motor das 8h não rodou em 02/12).
Agora quem dá a hora é a Cloudflare: Cron Trigger `* * * * *` no Worker → `scheduled()` → `robosDaHora()`
confere a lista `AGENDA` (horários em **UTC**) e chama a API do GitHub (`workflow_dispatch`) para o robô da vez.
- motor.yml: 10:47, 15:07, 22:11 UTC (08h47, 12h07, 19h11 BRT)
- stories.yml: 12:03, 16:03, 00:03 UTC (09h03, 13h03, 21h03 BRT)
- comentarios.yml: a cada 15 min, das 07h às 23h45 BRT
- Os `.yml` não têm mais `schedule:` (só `workflow_dispatch`), para nada rodar duas vezes.
- Precisa do Secret `GITHUB_TOKEN` no Worker: token fine-grained `vydescontos-relogio`, só o repositório
  vydescontos, permissão **Actions: Read and write** (criado pela Djeh). **Quando o token vencer, os robôs param**:
  gerar outro no GitHub e trocar o Secret.
- Conferir: GitHub → Actions → as rodadas aparecem como "workflow_dispatch". Erros aparecem nos logs do Worker.
- Mudar horário: editar `AGENDA` em `busca.js`, rodar `node worker/teste.mjs` e reimplantar.

## Quando mexer
- Mudou `bloqueio_replicas` no `config.json` → atualizar a lista `BLOQ` em `busca.js` e reimplantar.
- Teste sem chaves reais: `node worker/teste.mjs`.
- Testar o site com um Worker local: `http://localhost:8000/busca.html?api=http://localhost:8787`
  (o `?api=` só vale em localhost).

## O que aprendemos com as APIs reais (01/12/2026)
- **Lomadee:** preço vem em **reais** (não centavos), em `options[0].pricing[0].price`/`listPrice`. Não vem nome
  de loja: o Worker usa o domínio do `url` (ex.: `magazinemateus.com.br`). Imagem em `images[0].url`. Sem nota
  nem vendas. Link: deep link `lmdee.link/deep/vydescontos?url=…`. Lojas de teste (`*.catalog.yampi.io`) são ignoradas.
- **Shopee:** pedir o campo `shopId` dava "System Error 10000"; usar os mesmos campos do `motor/shopee.py`.
  O erro 10000 também aparece de vez em quando (e sempre para a palavra "fone" sozinha): o Worker tenta 3 vezes
  e não guarda no cache buscas em que a Shopee falhou de todo.
  Também aparecem "error code: 520/525" (conexão do lado da Shopee): o Worker tenta de novo. Os pedidos saem espaçados
  (250 ms Shopee, 300 ms Lomadee) porque muitos juntos dão 10000 e "HTTP 429" na Lomadee.
