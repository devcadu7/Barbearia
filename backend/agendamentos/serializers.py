from rest_framework import serializers

from catalogo.models import Servico

from .models import Agendamento


class ServicoResumoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Servico
        fields = ["id", "nome", "preco"]


class CriarAgendamentoSerializer(serializers.Serializer):
    """Só valida a entrada (E1). Quem grava é services.criar_agendamento."""

    servicos = serializers.PrimaryKeyRelatedField(
        queryset=Servico.objects.filter(ativo=True), many=True, allow_empty=False
    )
    inicio = serializers.DateTimeField()
    nome = serializers.CharField(max_length=100)
    # TODO(duvida-11): formato do telefone em aberto; por ora só obrigatório (até 20 caracteres).
    telefone = serializers.CharField(max_length=20)


class AgendamentoSerializer(serializers.ModelSerializer):
    servicos = ServicoResumoSerializer(many=True, read_only=True)
    cliente = serializers.CharField(source="cliente.nome", read_only=True)

    class Meta:
        model = Agendamento
        fields = ["codigo", "cliente", "servicos", "inicio", "fim", "duracao_min", "status"]
        read_only_fields = fields


class AjustarAgendamentoSerializer(serializers.Serializer):
    """Entrada do PATCH do barbeiro (UC11, UC12): só duração e status. Quem grava é services."""

    duracao_min = serializers.IntegerField(min_value=1, max_value=32767, required=False)
    status = serializers.ChoiceField(choices=Agendamento.Status.choices, required=False)

    def validate(self, dados):
        if not dados:
            raise serializers.ValidationError("Informe duracao_min e/ou status.")
        return dados
