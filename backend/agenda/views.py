from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from catalogo.models import Servico

from .consultas import barbeiro_unico, horarios_do_dia


class ConsultaDisponibilidadeSerializer(serializers.Serializer):
    data = serializers.DateField()
    servicos = serializers.CharField()

    def validate_servicos(self, valor):
        try:
            ids = {int(p) for p in valor.split(",") if p.strip()}
        except ValueError:
            raise serializers.ValidationError("Use ids separados por vírgula.")
        if not ids:
            raise serializers.ValidationError("Informe ao menos um serviço.")
        servicos = list(Servico.objects.filter(pk__in=ids, ativo=True))
        if len(servicos) != len(ids):
            raise serializers.ValidationError("Serviço inexistente ou inativo.")
        return servicos


class DisponibilidadeView(APIView):
    """UC02: horários livres do dia para a duração somada dos serviços (RN2, RN7)."""

    def get(self, request):
        ser = ConsultaDisponibilidadeSerializer(data=request.query_params)
        ser.is_valid(raise_exception=True)
        dia = ser.validated_data["data"]
        # TODO(duvida-5): combo = soma das durações padrão, sem desconto.
        duracao = sum(s.duracao_padrao_min for s in ser.validated_data["servicos"])

        barbeiro = barbeiro_unico()
        if barbeiro is None:
            return Response({"detail": "Nenhum barbeiro cadastrado."}, status=503)

        horarios = horarios_do_dia(barbeiro, dia, duracao)
        return Response(
            {
                "data": dia.isoformat(),
                "duracao_min": duracao,
                "horarios": [h.isoformat() for h in horarios],
            }
        )
