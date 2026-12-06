"""Regras de horário de retirada e geração de senha."""
from datetime import datetime, time, timedelta
from decimal import Decimal

from django.utils import timezone

from .models import Pedido

HORARIO_ABERTURA = time(6, 0)
HORARIO_FECHAMENTO = time(20, 0)
INTERVALO_RETIRADA_MINUTOS = 15
MAXIMO_PEDIDOS_POR_HORARIO = 5
TEMPO_MINIMO_PREPARO_MINUTOS = 30
TAXA_ENTREGA = Decimal("5.00")


def pedidos_de_retirada_do_dia(dia):
    return Pedido.objects.filter(
        tipo_entrega=Pedido.TipoEntrega.RETIRADA,
        criado_em__date=dia,
    )


def listar_horarios_disponiveis(agora=None):
    """Retorna os horários de retirada de hoje que ainda aceitam pedidos.

    O parâmetro `agora` existe para facilitar os testes.
    """
    if agora is None:
        agora = timezone.localtime()

    hoje = agora.date()
    primeiro_horario_possivel = agora + timedelta(minutes=TEMPO_MINIMO_PREPARO_MINUTOS)
    pedidos_ativos_de_hoje = pedidos_de_retirada_do_dia(hoje).exclude(
        status=Pedido.Status.CANCELADO
    )

    horarios_disponiveis = []
    horario = datetime.combine(hoje, HORARIO_ABERTURA, tzinfo=agora.tzinfo)
    fechamento = datetime.combine(hoje, HORARIO_FECHAMENTO, tzinfo=agora.tzinfo)

    while horario < fechamento:
        if horario >= primeiro_horario_possivel:
            quantidade_de_pedidos = pedidos_ativos_de_hoje.filter(
                horario_retirada=horario.time()
            ).count()
            if quantidade_de_pedidos < MAXIMO_PEDIDOS_POR_HORARIO:
                horarios_disponiveis.append(horario.time())
        horario += timedelta(minutes=INTERVALO_RETIRADA_MINUTOS)

    return horarios_disponiveis


def gerar_senha_retirada(agora=None):
    """Senha sequencial do dia com 3 dígitos: 001, 002, 003..."""
    if agora is None:
        agora = timezone.localtime()
    numero = pedidos_de_retirada_do_dia(agora.date()).count() + 1
    return f"{numero:03d}"
