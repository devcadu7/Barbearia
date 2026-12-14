from rest_framework import mixins, serializers, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from agendamentos.models import Agendamento
from agendamentos.services import (
    ConflitoComAgendamentos,
    atualizar_bloqueio,
    atualizar_funcionamento,
    criar_bloqueio,
    remover_funcionamento,
)
from catalogo.models import Servico

from .acesso import BarbeiroMixin, resposta_conflito
from .consultas import barbeiro_unico, horarios_do_dia
from .models import Bloqueio, Funcionamento
from .serializers import (
    AgendaQuerySerializer,
    AgendaSerializer,
    BloqueioSerializer,
    FuncionamentoSerializer,
)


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


class FuncionamentoViewSet(BarbeiroMixin, viewsets.ModelViewSet):
    """UC09: funcionamento do barbeiro logado. Apagar o dia deixa o dia fechado (CA15).

    Alterar ou apagar passa por agendamentos.services, que recusa (409) se deixar
    agendamento confirmado fora do expediente. TODO(duvida-6): suposição validada pelo estagiário.
    """

    serializer_class = FuncionamentoSerializer
    pagination_class = None

    def get_queryset(self):
        return Funcionamento.objects.filter(barbeiro=self.barbeiro)

    def get_serializer_context(self):
        return {**super().get_serializer_context(), "barbeiro": self.barbeiro}

    def perform_create(self, serializer):
        # Abrir um dia novo não tira nenhum agendamento do expediente.
        serializer.save(barbeiro=self.barbeiro)

    @staticmethod
    def _recusa(e):
        return resposta_conflito(
            "agendamentos_fora_do_expediente",
            "Há agendamentos confirmados fora do novo expediente. Cancele-os antes de alterar.",
            e.agendamentos,
        )

    def update(self, request, *args, partial=False, **kwargs):
        funcionamento = self.get_object()
        ser = self.get_serializer(funcionamento, data=request.data, partial=partial)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        try:
            funcionamento = atualizar_funcionamento(
                funcionamento,
                d.get("dia_semana", funcionamento.dia_semana),
                d.get("abre", funcionamento.abre),
                d.get("fecha", funcionamento.fecha),
            )
        except ConflitoComAgendamentos as e:
            return self._recusa(e)
        return Response(FuncionamentoSerializer(funcionamento).data)

    def partial_update(self, request, *args, **kwargs):
        return self.update(request, *args, partial=True, **kwargs)

    def destroy(self, request, *args, **kwargs):
        try:
            remover_funcionamento(self.get_object())
        except ConflitoComAgendamentos as e:
            return self._recusa(e)
        return Response(status=status.HTTP_204_NO_CONTENT)


class BloqueioViewSet(
    BarbeiroMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """UC10. Criar e alterar passam por agendamentos.services, que revalida conflito."""

    serializer_class = BloqueioSerializer
    pagination_class = None

    def get_queryset(self):
        return Bloqueio.objects.filter(barbeiro=self.barbeiro)

    @staticmethod
    def _recusa(e):
        # TODO(duvida-6): recusar e listar os conflitos é suposição validada pelo estagiário.
        return resposta_conflito(
            "conflito_com_agendamentos",
            "Há agendamentos confirmados nesse período. Cancele-os antes de bloquear.",
            e.agendamentos,
        )

    def create(self, request, *args, **kwargs):
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        try:
            bloqueio = criar_bloqueio(self.barbeiro, d["inicio"], d["fim"], d.get("motivo", ""))
        except ConflitoComAgendamentos as e:
            return self._recusa(e)
        return Response(BloqueioSerializer(bloqueio).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, partial=False, **kwargs):
        bloqueio = self.get_object()
        ser = self.get_serializer(bloqueio, data=request.data, partial=partial)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        try:
            bloqueio = atualizar_bloqueio(
                bloqueio,
                d.get("inicio", bloqueio.inicio),
                d.get("fim", bloqueio.fim),
                d.get("motivo", bloqueio.motivo),
            )
        except ConflitoComAgendamentos as e:
            return self._recusa(e)
        return Response(BloqueioSerializer(bloqueio).data)

    def partial_update(self, request, *args, **kwargs):
        return self.update(request, *args, partial=True, **kwargs)


class AgendaView(BarbeiroMixin, APIView):
    """UC07: agendamentos do barbeiro que tocam [inicio, fim). Dia, semana ou mês é escolha do front."""

    def get(self, request):
        ser = AgendaQuerySerializer(data=request.query_params)
        ser.is_valid(raise_exception=True)
        inicio, fim = ser.validated_data["inicio"], ser.validated_data["fim"]
        agendamentos = (
            Agendamento.objects.filter(barbeiro=self.barbeiro, inicio__lt=fim, fim__gt=inicio)
            .select_related("cliente")
            .prefetch_related("servicos")
            .order_by("inicio")
        )
        return Response(AgendaSerializer(agendamentos, many=True).data)
