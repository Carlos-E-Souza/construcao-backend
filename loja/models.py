from django.contrib.auth.models import User
from django.db import models


class Produto(models.Model):
    nome = models.CharField(max_length=100)
    descricao = models.TextField(blank=True)
    preco = models.DecimalField(max_digits=8, decimal_places=2)
    imagem = models.ImageField(upload_to="produtos/", blank=True)
    disponivel = models.BooleanField(default=True)

    class Meta:
        ordering = ["nome"]
        verbose_name = "produto"
        verbose_name_plural = "produtos"

    def __str__(self):
        return self.nome


class Pedido(models.Model):
    class TipoEntrega(models.TextChoices):
        RETIRADA = "RETIRADA", "Retirar na padaria"
        ENTREGA = "ENTREGA", "Receber em casa"

    class Status(models.TextChoices):
        RECEBIDO = "RECEBIDO", "Recebido"
        EM_PREPARO = "EM_PREPARO", "Em preparo"
        PRONTO = "PRONTO", "Pronto"
        ENTREGUE = "ENTREGUE", "Entregue"
        CANCELADO = "CANCELADO", "Cancelado"

    cliente = models.ForeignKey(User, on_delete=models.CASCADE, related_name="pedidos")
    tipo_entrega = models.CharField(max_length=10, choices=TipoEntrega.choices)
    endereco_entrega = models.CharField(max_length=255, blank=True)
    horario_retirada = models.TimeField(null=True, blank=True)
    senha_retirada = models.CharField(max_length=3, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.RECEBIDO)
    valor_total = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "pedido"
        verbose_name_plural = "pedidos"

    def __str__(self):
        return f"Pedido #{self.id} - {self.cliente.username}"


class ItemPedido(models.Model):
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name="itens")
    produto = models.ForeignKey(Produto, on_delete=models.PROTECT)
    quantidade = models.PositiveIntegerField()
    preco_unitario = models.DecimalField(max_digits=8, decimal_places=2)

    class Meta:
        verbose_name = "item do pedido"
        verbose_name_plural = "itens do pedido"

    def __str__(self):
        return f"{self.quantidade}x {self.produto.nome}"

    def calcular_subtotal(self):
        return self.quantidade * self.preco_unitario
