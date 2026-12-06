"""Funções para manipular o carrinho guardado na sessão.

O carrinho é um dicionário {"id_do_produto": quantidade}.
As chaves são texto porque a sessão é salva em JSON.
"""
from .models import Produto

CHAVE_CARRINHO_NA_SESSAO = "carrinho"


def obter_carrinho(request):
    return request.session.get(CHAVE_CARRINHO_NA_SESSAO, {})


def salvar_carrinho(request, carrinho):
    request.session[CHAVE_CARRINHO_NA_SESSAO] = carrinho


def adicionar_produto(request, produto_id, quantidade):
    carrinho = obter_carrinho(request)
    chave_produto = str(produto_id)
    carrinho[chave_produto] = carrinho.get(chave_produto, 0) + quantidade
    salvar_carrinho(request, carrinho)


def alterar_quantidade(request, produto_id, quantidade):
    if quantidade <= 0:
        remover_produto(request, produto_id)
        return
    carrinho = obter_carrinho(request)
    carrinho[str(produto_id)] = quantidade
    salvar_carrinho(request, carrinho)


def remover_produto(request, produto_id):
    carrinho = obter_carrinho(request)
    carrinho.pop(str(produto_id), None)
    salvar_carrinho(request, carrinho)


def limpar_carrinho(request):
    salvar_carrinho(request, {})


def contar_itens(request):
    return sum(obter_carrinho(request).values())


def listar_itens_com_subtotal(request):
    carrinho = obter_carrinho(request)
    produtos = Produto.objects.filter(id__in=carrinho.keys(), disponivel=True)
    itens = []
    for produto in produtos:
        quantidade = carrinho[str(produto.id)]
        itens.append(
            {
                "produto": produto,
                "quantidade": quantidade,
                "subtotal": produto.preco * quantidade,
            }
        )
    return itens


def calcular_total(request):
    return sum(item["subtotal"] for item in listar_itens_com_subtotal(request))
