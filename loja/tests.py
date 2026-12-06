from datetime import datetime, time
from decimal import Decimal
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .horarios import gerar_senha_retirada, listar_horarios_disponiveis
from .models import ItemPedido, Pedido, Produto

FUSO_HORARIO = ZoneInfo("America/Sao_Paulo")


def criar_produto(nome="Pão francês", preco="0.50", disponivel=True):
    return Produto.objects.create(nome=nome, preco=Decimal(preco), disponivel=disponivel)


class ModelosTest(TestCase):
    def test_str_do_produto_retorna_o_nome(self):
        produto = criar_produto(nome="Sonho")
        self.assertEqual(str(produto), "Sonho")

    def test_produto_novo_esta_disponivel(self):
        produto = Produto.objects.create(nome="Bolo", preco=Decimal("5.00"))
        self.assertTrue(produto.disponivel)

    def test_subtotal_do_item(self):
        cliente = User.objects.create_user("maria", password="senha-forte-123")
        pedido = Pedido.objects.create(cliente=cliente, tipo_entrega=Pedido.TipoEntrega.ENTREGA)
        item = ItemPedido.objects.create(
            pedido=pedido, produto=criar_produto(), quantidade=3, preco_unitario=Decimal("0.50")
        )
        self.assertEqual(item.calcular_subtotal(), Decimal("1.50"))

    def test_pedido_novo_tem_status_recebido(self):
        cliente = User.objects.create_user("maria", password="senha-forte-123")
        pedido = Pedido.objects.create(cliente=cliente, tipo_entrega=Pedido.TipoEntrega.ENTREGA)
        self.assertEqual(pedido.status, Pedido.Status.RECEBIDO)


class CatalogoTest(TestCase):
    def test_catalogo_abre(self):
        resposta = self.client.get(reverse("catalogo"))
        self.assertEqual(resposta.status_code, 200)

    def test_mostra_produto_disponivel_e_esconde_indisponivel(self):
        criar_produto(nome="Croissant")
        criar_produto(nome="Pudim", disponivel=False)
        resposta = self.client.get(reverse("catalogo"))
        self.assertContains(resposta, "Croissant")
        self.assertContains(resposta, "R$ 0,50")
        self.assertNotContains(resposta, "Pudim")


class ContasTest(TestCase):
    def test_cadastro_valido_cria_usuario_e_redireciona(self):
        resposta = self.client.post(
            reverse("cadastrar"),
            {
                "username": "joao",
                "first_name": "João",
                "email": "joao@exemplo.com",
                "password1": "senha-forte-123",
                "password2": "senha-forte-123",
            },
        )
        self.assertRedirects(resposta, reverse("catalogo"))
        self.assertTrue(User.objects.filter(username="joao").exists())

    def test_cadastro_com_senhas_diferentes_nao_cria_usuario(self):
        self.client.post(
            reverse("cadastrar"),
            {
                "username": "joao",
                "first_name": "João",
                "email": "joao@exemplo.com",
                "password1": "senha-forte-123",
                "password2": "outra-senha-456",
            },
        )
        self.assertFalse(User.objects.filter(username="joao").exists())

    def test_login_redireciona_para_catalogo(self):
        User.objects.create_user("maria", password="senha-forte-123")
        resposta = self.client.post(
            reverse("login"), {"username": "maria", "password": "senha-forte-123"}
        )
        self.assertRedirects(resposta, reverse("catalogo"))


class CarrinhoTest(TestCase):
    def setUp(self):
        self.pao = criar_produto(nome="Pão", preco="0.50")
        self.bolo = criar_produto(nome="Bolo", preco="7.00")

    def adicionar(self, produto, quantidade):
        return self.client.post(
            reverse("adicionar_ao_carrinho", args=[produto.id]), {"quantidade": quantidade}
        )

    def carrinho_da_sessao(self):
        return self.client.session.get("carrinho", {})

    def test_adicionar_mesmo_produto_soma_quantidade(self):
        self.adicionar(self.pao, 2)
        self.adicionar(self.pao, 2)
        self.assertEqual(self.carrinho_da_sessao()[str(self.pao.id)], 4)

    def test_alterar_quantidade_para_zero_remove_item(self):
        self.adicionar(self.pao, 2)
        self.client.post(reverse("atualizar_carrinho", args=[self.pao.id]), {"quantidade": 0})
        self.assertNotIn(str(self.pao.id), self.carrinho_da_sessao())

    def test_remover_item(self):
        self.adicionar(self.pao, 2)
        self.client.post(reverse("remover_do_carrinho", args=[self.pao.id]))
        self.assertNotIn(str(self.pao.id), self.carrinho_da_sessao())

    def test_total_com_dois_produtos(self):
        self.adicionar(self.pao, 4)
        self.adicionar(self.bolo, 1)
        resposta = self.client.get(reverse("ver_carrinho"))
        self.assertEqual(resposta.context["total"], Decimal("9.00"))

    def test_nao_adiciona_produto_indisponivel(self):
        indisponivel = criar_produto(nome="Pudim", disponivel=False)
        resposta = self.adicionar(indisponivel, 1)
        self.assertEqual(resposta.status_code, 404)

    def test_nao_adiciona_produto_inexistente(self):
        resposta = self.client.post(reverse("adicionar_ao_carrinho", args=[9999]), {"quantidade": 1})
        self.assertEqual(resposta.status_code, 404)

    def test_rejeita_quantidade_invalida(self):
        self.adicionar(self.pao, -1)
        self.adicionar(self.pao, "abc")
        self.assertEqual(self.carrinho_da_sessao(), {})

    def test_carrinho_vazio_mostra_mensagem(self):
        resposta = self.client.get(reverse("ver_carrinho"))
        self.assertContains(resposta, "Seu carrinho está vazio")


class HorariosTest(TestCase):
    def setUp(self):
        self.cliente = User.objects.create_user("maria", password="senha-forte-123")

    def criar_pedido_de_retirada(self, horario):
        return Pedido.objects.create(
            cliente=self.cliente,
            tipo_entrega=Pedido.TipoEntrega.RETIRADA,
            horario_retirada=horario,
        )

    def test_horarios_respeitam_abertura_fechamento_e_intervalo(self):
        cinco_da_manha = datetime(2026, 1, 10, 5, 0, tzinfo=FUSO_HORARIO)
        horarios = listar_horarios_disponiveis(agora=cinco_da_manha)
        self.assertEqual(horarios[0], time(6, 0))
        self.assertEqual(horarios[1], time(6, 15))
        self.assertEqual(horarios[-1], time(19, 45))

    def test_horarios_comecam_depois_do_tempo_de_preparo(self):
        dez_horas = datetime(2026, 1, 10, 10, 0, tzinfo=FUSO_HORARIO)
        horarios = listar_horarios_disponiveis(agora=dez_horas)
        self.assertEqual(horarios[0], time(10, 30))

    def test_horario_com_cinco_pedidos_nao_aparece(self):
        for _ in range(5):
            self.criar_pedido_de_retirada(time(19, 0))
        hoje_cinco_da_manha = timezone.localtime().replace(hour=5, minute=0)
        horarios = listar_horarios_disponiveis(agora=hoje_cinco_da_manha)
        self.assertNotIn(time(19, 0), horarios)
        self.assertIn(time(19, 15), horarios)

    def test_depois_do_fechamento_nao_ha_horarios(self):
        nove_da_noite = datetime(2026, 1, 10, 21, 0, tzinfo=FUSO_HORARIO)
        self.assertEqual(listar_horarios_disponiveis(agora=nove_da_noite), [])

    def test_senhas_sao_sequenciais(self):
        self.assertEqual(gerar_senha_retirada(), "001")
        self.criar_pedido_de_retirada(time(10, 0))
        self.assertEqual(gerar_senha_retirada(), "002")


# Horários fixos para os testes de checkout não dependerem da hora atual.
HORARIOS_DE_TESTE = [time(10, 0), time(10, 15)]


@patch("loja.views.listar_horarios_disponiveis", return_value=HORARIOS_DE_TESTE)
@patch("loja.forms.listar_horarios_disponiveis", return_value=HORARIOS_DE_TESTE)
class FinalizarPedidoTest(TestCase):
    def setUp(self):
        self.cliente = User.objects.create_user("maria", password="senha-forte-123")
        self.pao = criar_produto(nome="Pão", preco="0.50")

    def entrar_e_encher_carrinho(self):
        self.client.login(username="maria", password="senha-forte-123")
        self.client.post(reverse("adicionar_ao_carrinho", args=[self.pao.id]), {"quantidade": 4})

    def test_usuario_nao_logado_vai_para_login(self, *mocks):
        resposta = self.client.get(reverse("finalizar_pedido"))
        self.assertRedirects(resposta, reverse("login") + "?next=" + reverse("finalizar_pedido"))

    def test_carrinho_vazio_volta_para_carrinho(self, *mocks):
        self.client.login(username="maria", password="senha-forte-123")
        resposta = self.client.get(reverse("finalizar_pedido"))
        self.assertRedirects(resposta, reverse("ver_carrinho"))

    def test_pedido_de_retirada_cria_pedido_com_senha_e_horario(self, *mocks):
        self.entrar_e_encher_carrinho()
        self.client.post(
            reverse("finalizar_pedido"),
            {"tipo_entrega": "RETIRADA", "horario_retirada": "10:00"},
        )
        pedido = Pedido.objects.get()
        self.assertEqual(pedido.senha_retirada, "001")
        self.assertEqual(pedido.horario_retirada, time(10, 0))
        self.assertEqual(pedido.valor_total, Decimal("2.00"))
        self.assertEqual(pedido.itens.count(), 1)
        self.assertEqual(self.client.session["carrinho"], {})

    def test_pedido_de_entrega_sem_endereco_nao_cria_pedido(self, *mocks):
        self.entrar_e_encher_carrinho()
        resposta = self.client.post(reverse("finalizar_pedido"), {"tipo_entrega": "ENTREGA"})
        self.assertContains(resposta, "Informe o endereço de entrega.")
        self.assertFalse(Pedido.objects.exists())

    def test_pedido_de_entrega_soma_taxa(self, *mocks):
        self.entrar_e_encher_carrinho()
        self.client.post(
            reverse("finalizar_pedido"),
            {"tipo_entrega": "ENTREGA", "endereco_entrega": "Rua das Flores, 10"},
        )
        pedido = Pedido.objects.get()
        self.assertEqual(pedido.valor_total, Decimal("7.00"))
        self.assertEqual(pedido.senha_retirada, "")


class AcompanharPedidosTest(TestCase):
    def setUp(self):
        self.maria = User.objects.create_user("maria", password="senha-forte-123")
        self.joao = User.objects.create_user("joao", password="senha-forte-123")
        self.pedido_da_maria = Pedido.objects.create(
            cliente=self.maria,
            tipo_entrega=Pedido.TipoEntrega.RETIRADA,
            horario_retirada=time(10, 0),
            senha_retirada="007",
        )
        self.pedido_do_joao = Pedido.objects.create(
            cliente=self.joao,
            tipo_entrega=Pedido.TipoEntrega.ENTREGA,
            endereco_entrega="Rua A, 1",
        )
        self.client.login(username="maria", password="senha-forte-123")

    def test_nao_ve_pedido_de_outro_cliente(self):
        resposta = self.client.get(reverse("detalhe_pedido", args=[self.pedido_do_joao.id]))
        self.assertEqual(resposta.status_code, 404)

    def test_meus_pedidos_lista_apenas_os_proprios(self):
        resposta = self.client.get(reverse("meus_pedidos"))
        self.assertEqual(list(resposta.context["pedidos"]), [self.pedido_da_maria])

    def test_detalhe_de_retirada_mostra_senha(self):
        resposta = self.client.get(reverse("detalhe_pedido", args=[self.pedido_da_maria.id]))
        self.assertContains(resposta, "007")
