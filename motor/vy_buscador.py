"""Reels da Vy apresentando o buscador, com tema de presente de Natal e a roupa de Natal.
Mesma montagem do vídeo de apresentação (motor/vy_apresentacao.py). NÃO publica.

python motor/vy.py buscador            -> docs/vy/buscador.mp4 + data/buscador_post.json
python motor/vy.py buscador --falso    -> mesma montagem com uma "Vy" de mentira (sem gastar crédito)
python motor/vy.py publicar_buscador   -> publica como Reels (só quando a Djeh pedir)

Regras: a Vy se apresenta como assistente virtual (IA); nada de depoimento; nenhum preço falado
(os preços aparecem só na tela, com a data); o aviso de comissão fica na legenda e no site."""
import vy_apresentacao as base

SAIDA = "docs/vy/buscador.mp4"
FALA, FALA_SRT = "docs/vy/buscador_fala.mp4", "docs/vy/buscador_fala.srt"
POST = "data/buscador_post.json"
EXEMPLO = ("fone bluetooth", 100)
LOOK = "natal"

ROTEIRO = [
    "Ainda falta comprar presente de Natal? Olha esse jeito de não pagar a mais.",
    "Eu sou a Vy, a assistente virtual do Vydescontos.",
    "Você digita o presente e quanto quer gastar, tipo fone bluetooth até 100,",
    "e eu procuro na Shopee, no Mercado Livre, na Magalu e na Amazon ao mesmo tempo.",
    "São mais de cinco mil produtos, com os mais bem avaliados na frente e o menor preço de cada loja.",
    "É grátis, sem aplicativo e sem cadastro. Você compra direto na loja.",
    "Salva esse vídeo e faz sua busca pelo link da bio!",
]
MANCHETE = "Presente de Natal sem pagar a mais"
RODAPE = "Grátis · sem aplicativo · sem cadastro"


def legenda(cfg):
    return "\n".join([
        "Presente de Natal sem pagar a mais 🎁👇",
        "No Vydescontos você digita o presente e quanto quer gastar e compara Shopee, Mercado Livre, Magalu e Amazon "
        "de uma vez, com os mais bem avaliados na frente e o menor preço de cada loja.",
        "",
        "📌 Salva pra usar nas compras de Natal",
        "📤 Manda pra quem ainda não comprou os presentes",
        "🔎 O link está na bio: vydescontos.com.br/buscar",
        "",
        "🤖 A Vy é a assistente virtual (IA) do Vydescontos.",
        "Link de afiliado: posso receber comissão, sem custo a mais para você. Preços do momento da gravação; podem mudar na loja.",
        "",
        "#presentedenatal #vydescontos #achadinhos #comprasonline #economia",
    ])


def gerar(cfg, falso=False, nova=False):
    base.gerar(cfg, falso, nova, roteiro=ROTEIRO, saida=SAIDA, fala=FALA, fala_srt=FALA_SRT, post_arq=POST,
               legenda=legenda, rodape=RODAPE, manchete=MANCHETE, tipo="buscador", exemplo=EXEMPLO, look=LOOK)


def publicar():
    base.publicar(POST)
