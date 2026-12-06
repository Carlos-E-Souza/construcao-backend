from django.contrib import admin

from .models import ItemPedido, Pedido, Produto

admin.site.site_header = "Padaria - Painel"
admin.site.site_title = "Padaria - Painel"


@admin.register(Produto)
class ProdutoAdmin(admin.ModelAdmin):
    list_display = ["nome", "preco", "disponivel"]
    list_editable = ["preco", "disponivel"]
    search_fields = ["nome"]


class ItemPedidoInline(admin.TabularInline):
    model = ItemPedido
    extra = 0


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "cliente",
        "tipo_entrega",
        "horario_retirada",
        "senha_retirada",
        "status",
        "valor_total",
        "criado_em",
    ]
    list_editable = ["status"]
    list_filter = ["status", "tipo_entrega", "criado_em"]
    inlines = [ItemPedidoInline]
