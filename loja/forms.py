from datetime import datetime

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .horarios import listar_horarios_disponiveis
from .models import Pedido


class FormularioCadastro(UserCreationForm):
    first_name = forms.CharField(label="Nome", max_length=150)
    email = forms.EmailField(label="E-mail")

    class Meta:
        model = User
        fields = ["username", "first_name", "email"]


class FormularioFinalizarPedido(forms.Form):
    tipo_entrega = forms.ChoiceField(
        label="Como você quer receber?",
        choices=Pedido.TipoEntrega.choices,
        widget=forms.RadioSelect,
        initial=Pedido.TipoEntrega.RETIRADA,
    )
    horario_retirada = forms.ChoiceField(
        label="Horário de retirada",
        required=False,
        help_text="Preencha só se for retirar na padaria.",
    )
    endereco_entrega = forms.CharField(
        label="Endereço de entrega",
        max_length=255,
        required=False,
        help_text="Preencha só se for receber em casa.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        opcoes_de_horario = [("", "Escolha um horário")]
        for horario in listar_horarios_disponiveis():
            texto_horario = horario.strftime("%H:%M")
            opcoes_de_horario.append((texto_horario, texto_horario))
        self.fields["horario_retirada"].choices = opcoes_de_horario

    def clean(self):
        dados = super().clean()
        tipo_entrega = dados.get("tipo_entrega")

        if tipo_entrega == Pedido.TipoEntrega.RETIRADA:
            if not dados.get("horario_retirada"):
                self.add_error("horario_retirada", "Escolha um horário para retirar.")
            else:
                dados["horario_retirada"] = datetime.strptime(
                    dados["horario_retirada"], "%H:%M"
                ).time()
            dados["endereco_entrega"] = ""

        if tipo_entrega == Pedido.TipoEntrega.ENTREGA:
            if not dados.get("endereco_entrega", "").strip():
                self.add_error("endereco_entrega", "Informe o endereço de entrega.")
            dados["horario_retirada"] = None

        return dados
