"""VSL da Vy para impulsionar (anúncio no Instagram): ~40 s vendendo o HÁBITO de comparar no Vydescontos.
Mesma montagem do vídeo de apresentação (motor/vy_apresentacao.py), com roteiro de vendas. NÃO publica.

python motor/vy.py vsl            -> docs/vy/vsl.mp4 + data/vsl_post.json (legenda pronta para o anúncio)
python motor/vy.py vsl --falso    -> mesma montagem com uma "Vy" de mentira (sem gastar crédito da HeyGen)
python motor/vy.py publicar_vsl   -> publica como Reels (só quando a Djeh pedir); o impulsionamento é feito no app

Regras: a Vy se apresenta como assistente virtual (IA); nada de depoimento ("eu comprei/usei"); nenhum preço falado
(o anúncio roda por semanas e o preço muda: os preços aparecem só na tela, com a data); nunca dizer que é "o mesmo produto".
O aviso de comissão não é falado no vídeo: fica na legenda e no site."""
import vy_apresentacao as base

SAIDA = "docs/vy/vsl.mp4"
FALA, FALA_SRT = "docs/vy/vsl_fala.mp4", "docs/vy/vsl_fala.srt"
POST = "data/vsl_post.json"

# gancho · problema · quem resolve (IA) · demonstração · prova · oferta sem objeção · chamada
ROTEIRO = [
    "Antes de comprar qualquer coisa online, olha isso.",
    "A mesma busca pode ter preços bem diferentes de uma loja pra outra.",
    "Mas quem tem tempo de abrir Shopee, Mercado Livre, Magalu e Amazon, uma por uma? Aí a gente compra o primeiro que aparece.",
    "Eu sou a Vy, a assistente virtual do Vydescontos, e faço isso por você.",
    "Você digita o que procura e quanto quer pagar, tipo air fryer até 300, e eu busco nas quatro lojas de uma vez.",
    "Coloco na frente o que tem nota alta e muita venda, e guardo o histórico de preços pra você não cair em desconto falso.",
    "É grátis, sem aplicativo e sem cadastro. Você escolhe e compra direto na loja.",
    "Toca no link e faz sua primeira busca agora. Antes de comprar, passa no Vydescontos!",
]
MANCHETE = "Você compara preço antes de comprar?"
RODAPE = "Grátis · sem aplicativo · sem cadastro"


def legenda(cfg):
    return "\n".join([
        "Antes de comprar online, faz isso 👇",
        "No Vydescontos você digita o que procura e quanto quer pagar e compara Shopee, Mercado Livre, Magalu e Amazon "
        "de uma vez: nota alta e muitas vendas na frente, com histórico de preços para não cair em desconto falso.",
        "",
        "✅ Grátis · sem aplicativo · sem cadastro",
        "🔎 vydescontos.com.br/buscar",
        "",
        "🤖 A Vy é a assistente virtual (IA) do Vydescontos.",
        "",
        "#vydescontos #comprasonline #economia #achadinhos #compararprecos",
        "",
        "O Vydescontos é gratuito porque as lojas pagam uma pequena comissão quando você compra pelo link, sem custo a mais para você.",
    ])


def gerar(cfg, falso=False, nova=False):
    base.gerar(cfg, falso, nova, roteiro=ROTEIRO, saida=SAIDA, fala=FALA, fala_srt=FALA_SRT, post_arq=POST,
               legenda=legenda, rodape=RODAPE, manchete=MANCHETE, tipo="vsl")


def publicar():
    base.publicar(POST)
