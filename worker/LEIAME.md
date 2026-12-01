# Busca ao vivo (Cloudflare Worker)

O `busca.html` já procura no catálogo do dia. Com este Worker no ar, cada busca também consulta
**na hora** a Shopee e as lojas da Lomadee e junta tudo, com o link de afiliada de cada uma.
Mercado Livre, Magalu e Amazon continuam vindo dos lotes semanais (não têm busca liberada).

O Worker existe para **guardar as chaves**: elas ficam no Cloudflare, nunca no site.

## O que ele faz
- `GET /buscar?q=kit teclado e mouse` → até 40 itens da Shopee + 40 da Lomadee.
- Filtros iguais aos do catálogo: nota ≥ 4,5 e ≥ 50 vendas na Shopee, bloqueio de réplicas/marcas
  (cópia de `config.json → bloqueio_replicas`) e sem bebida alcoólica.
- Vyra Semijoias: link direto, sem afiliada.
- Guarda cada busca por 30 min (não gasta a API à toa). Só responde ao site vydescontos.com.br.
- Se uma loja falhar (ex.: "System Error 10000" da Shopee), a outra continua.

## Publicar (Djeh, uma vez só)
1. Criar a conta grátis em https://dash.cloudflare.com/sign-up (o e-mail, a senha e a verificação são seus).
2. No painel: **Workers e Pages → Criar → Criar Worker**, nome `vydescontos-busca` → **Implantar**.
3. **Editar código**: apagar o exemplo, colar o conteúdo de `worker/busca.js` → **Implantar**.
4. **Configurações → Variáveis e Segredos → Adicionar**, tipo **Segredo**, um por vez:
   `SHOPEE_APP_ID`, `SHOPEE_SECRET`, `LOMADEE_API_KEY` (os mesmos valores dos Secrets do GitHub).
5. Copiar o endereço do Worker (algo como `https://vydescontos-busca.SEU-USUARIO.workers.dev`)
   e me passar. Eu coloco em `docs/busca.html` (`const API=""`) e publico.

Teste rápido no navegador: `https://vydescontos-busca.SEU-USUARIO.workers.dev/buscar?q=fone`
deve mostrar `"fontes":{"Shopee":"ok","Lomadee":"ok"}`.

Plano grátis da Cloudflare: 100 mil requisições por dia, sobra.

## Quando mexer
- Mudou `bloqueio_replicas` no `config.json` → atualizar a lista `BLOQ` em `busca.js` e reimplantar.
- Teste sem chaves reais: `node worker/teste.mjs`.
- Testar o site com um Worker local: `http://localhost:8000/busca.html?api=http://localhost:8787`
  (o `?api=` só vale em localhost).

## A conferir na primeira busca real
- **Lomadee:** o formato da resposta foi montado a partir do `motor/teste.py` (preço em centavos,
  `options[0].pricing[0]`). Nome da loja, imagem e link vêm de campos que ainda não vimos ao vivo; se a
  API não trouxer link de afiliado pronto, o Worker monta o deep link `lmdee.link/deep/vydescontos?url=…`.
  Conferir que o clique cai na loja com o rastreio da Lomadee.
- **Shopee:** usa o campo `shopId` para reconhecer a loja da Vyra. Se a API reclamar do campo, tirar
  `shopId` da consulta.
