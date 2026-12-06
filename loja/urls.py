from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("", views.catalogo, name="catalogo"),
    # Carrinho
    path("carrinho/", views.ver_carrinho, name="ver_carrinho"),
    path("carrinho/adicionar/<int:produto_id>/", views.adicionar_ao_carrinho, name="adicionar_ao_carrinho"),
    path("carrinho/atualizar/<int:produto_id>/", views.atualizar_carrinho, name="atualizar_carrinho"),
    path("carrinho/remover/<int:produto_id>/", views.remover_do_carrinho, name="remover_do_carrinho"),
    # Pedidos
    path("finalizar/", views.finalizar_pedido, name="finalizar_pedido"),
    path("pedidos/", views.meus_pedidos, name="meus_pedidos"),
    path("pedidos/<int:pedido_id>/", views.detalhe_pedido, name="detalhe_pedido"),
    # Contas
    path("cadastro/", views.cadastrar, name="cadastrar"),
    path("entrar/", auth_views.LoginView.as_view(), name="login"),
    path("sair/", auth_views.LogoutView.as_view(), name="logout"),
]
