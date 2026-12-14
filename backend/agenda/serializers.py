from rest_framework import serializers

from agendamentos.models import Agendamento
from agendamentos.serializers import ServicoResumoSerializer

from .models import Bloqueio, Funcionamento


class FuncionamentoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Funcionamento
        fields = ["id", "dia_semana", "abre", "fecha"]

    def validate(self, dados):
        abre = dados.get("abre", getattr(self.instance, "abre", None))
        fecha = dados.get("fecha", getattr(self.instance, "fecha", None))
        if abre is not None and fecha is not None and abre >= fecha:
            raise serializers.ValidationError({"fecha": "Deve ser depois do horário de abertura."})

        dia = dados.get("dia_semana", getattr(self.instance, "dia_semana", None))
        repetido = Funcionamento.objects.filter(
            barbeiro=self.context["barbeiro"], dia_semana=dia
        )
        if self.instance is not None:
            repetido = repetido.exclude(pk=self.instance.pk)
        if repetido.exists():
            raise serializers.ValidationError({"dia_semana": "Esse dia já tem horário de funcionamento."})
        return dados


class BloqueioSerializer(serializers.ModelSerializer):
    """Só valida a entrada. Quem grava é agendamentos.services (revalida conflito)."""

    class Meta:
        model = Bloqueio
        fields = ["id", "inicio", "fim", "motivo"]

    def validate(self, dados):
        inicio = dados.get("inicio", getattr(self.instance, "inicio", None))
        fim = dados.get("fim", getattr(self.instance, "fim", None))
        if inicio is not None and fim is not None and inicio >= fim:
            raise serializers.ValidationError({"fim": "Deve ser depois do início."})
        return dados


class AgendaQuerySerializer(serializers.Serializer):
    """`inicio` e `fim` são datas ou datas e horas ISO. O intervalo é [inicio, fim)."""

    inicio = serializers.DateTimeField()
    fim = serializers.DateTimeField()

    def validate(self, dados):
        if dados["inicio"] >= dados["fim"]:
            raise serializers.ValidationError({"fim": "Deve ser depois de inicio."})
        return dados


class ClienteAgendaSerializer(serializers.Serializer):
    nome = serializers.CharField()
    telefone = serializers.CharField()


class AgendaSerializer(serializers.ModelSerializer):
    """Agendamento como o barbeiro vê (UC07). Sem `codigo`: é segredo do cliente (dúvida 7)."""

    cliente = ClienteAgendaSerializer(read_only=True)
    servicos = ServicoResumoSerializer(many=True, read_only=True)

    class Meta:
        model = Agendamento
        fields = ["id", "cliente", "servicos", "inicio", "fim", "duracao_min", "status"]
        read_only_fields = fields
