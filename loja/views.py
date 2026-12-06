from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import carrinho
from .forms import FormularioCadastro, FormularioFinalizarPedido
from .horarios import TAXA_ENTREGA, gerar_senha_retirada, listar_horarios_disponiveis
from .models import ItemPedido, Pedido, Produto


def ler_quantidade(request):
    """Lê a quantidade enviada no formulário. Retorna None se for inválida."""
    try:
        quantidade = int(request.POST.get("quantidade", 1))
    except ValueError:
        return None
    if quantidade < 0:
        return None
    return quantidade


# ---------- Catálogo ----------

def catalogo(request):
    produtos = Produto.objects.filter(disponivel=True)
    return render(request, "loja/catalogo.html", {"produtos": produtos})


# ---------- Contas ----------

def cadastrar(request):
    if request.method == "POST":
        formulario = FormularioCadastro(request.POST)
        if formulario.is_valid():
            usuario = formulario.save()
            login(request, usuario)
            messages.success(request, "Conta criada! Bem-vindo(a).")
            return redirect("catalogo")
    else:
        formulario = FormularioCadastro()
    return render(request, "registration/cadastro.html", {"formulario": formulario})


# ---------- Carrinho ----------

def ver_carrinho(request):
    contexto = {
        "itens": carrinho.listar_itens_com_subtotal(request),
        "total": carrinho.calcular_total(request),
    }
    return render(request, "loja/carrinho.html", contexto)


@require_POST
def adicionar_ao_carrinho(request, produto_id):
    produto = get_object_or_404(Produto, id=produto_id, disponivel=True)
    quantidade = ler_quantidade(request)
    if not quantidade:
        messages.error(request, "Quantidade inválida.")
        return redirect("catalogo")
    carrinho.adicionar_produto(request, produto.id, quantidade)
    messages.success(request, f"{produto.nome} adicionado ao carrinho.")
    return redirect("catalogo")


@require_POST
def atualizar_carrinho(request, produto_id):
    quantidade = ler_quantidade(request)
    if quantidade is None:
        messages.error(request, "Quantidade inválida.")
    else:
        carrinho.alterar_quantidade(request, produto_id, quantidade)
        messages.success(request, "Carrinho atualizado.")
    return redirect("ver_carrinho")


@require_POST
def remover_do_carrinho(request, produto_id):
    carrinho.remover_produto(request, produto_id)
    messages.success(request, "Produto removido do carrinho.")
    return redirect("ver_carrinho")


# ---------- Pedidos ----------

@login_required
def finalizar_pedido(request):
    itens = carrinho.listar_itens_com_subtotal(request)
    if not itens:
        messages.warning(request, "Seu carrinho está vazio.")
        return redirect("ver_carrinho")

    total_dos_produtos = carrinho.calcular_total(request)

    if request.method == "POST":
        formulario = FormularioFinalizarPedido(request.POST)
        if formulario.is_valid():
            pedido = criar_pedido(request, formulario.cleaned_data, itens, total_dos_produtos)
            carrinho.limpar_carrinho(request)
            messages.success(request, "Pedido confirmado!")
            return redirect("detalhe_pedido", pedido_id=pedido.id)
    else:
        formulario = FormularioFinalizarPedido()

    contexto = {
        "formulario": formulario,
        "itens": itens,
        "total": total_dos_produtos,
        "taxa_entrega": TAXA_ENTREGA,
        "existem_horarios_disponiveis": bool(listar_horarios_disponiveis()),
    }
    return render(request, "loja/finalizar_pedido.html", contexto)


def criar_pedido(request, dados_do_formulario, itens, total_dos_produtos):
    tipo_entrega = dados_do_formulario["tipo_entrega"]
    valor_total = total_dos_produtos
    senha_retirada = ""

    with transaction.atomic():
        if tipo_entrega == Pedido.TipoEntrega.ENTREGA:
            valor_total += TAXA_ENTREGA
        else:
            senha_retirada = gerar_senha_retirada()

        pedido = Pedido.objects.create(
            cliente=request.user,
            tipo_entrega=tipo_entrega,
            endereco_entrega=dados_do_formulario["endereco_entrega"],
            horario_retirada=dados_do_formulario["horario_retirada"],
            senha_retirada=senha_retirada,
            valor_total=valor_total,
        )
        for item in itens:
            ItemPedido.objects.create(
                pedido=pedido,
                produto=item["produto"],
                quantidade=item["quantidade"],
                preco_unitario=item["produto"].preco,
            )
    return pedido


@login_required
def meus_pedidos(request):
    pedidos = Pedido.objects.filter(cliente=request.user)
    return render(request, "loja/meus_pedidos.html", {"pedidos": pedidos})


@login_required
def detalhe_pedido(request, pedido_id):
    pedido = get_object_or_404(Pedido, id=pedido_id, cliente=request.user)
    return render(request, "loja/detalhe_pedido.html", {"pedido": pedido})
