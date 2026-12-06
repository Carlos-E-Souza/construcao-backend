from . import carrinho


def quantidade_itens_carrinho(request):
    """Deixa a quantidade de itens do carrinho disponível em todos os templates."""
    return {"quantidade_itens_carrinho": carrinho.contar_itens(request)}
