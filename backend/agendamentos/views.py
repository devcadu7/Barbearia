from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from agenda.acesso import BarbeiroMixin, resposta_conflito
from agenda.consultas import barbeiro_unico
from agenda.serializers import AgendaSerializer

from .models import Agendamento
from .serializers import (
    AgendamentoSerializer,
    AjustarAgendamentoSerializer,
    CriarAgendamentoSerializer,
)
from .services import (
    ConflitoComAgendamentos,
    HorarioIndisponivel,
    OperacaoInvalida,
    ServicoInvalido,
    atualizar_agendamento,
    criar_agendamento,
)

MENSAGENS_OPERACAO = {
    "agendamento_nao_confirmado": "Só agendamento confirmado pode ser alterado.",
    # TODO(duvida-8): suposição validada pelo estagiário.
    "nao_compareceu_antes_do_inicio": "Não comparecimento só pode ser marcado depois do horário de início.",
    "concluido_antes_do_inicio": "Só dá para concluir um atendimento depois do horário de início.",
}

MENSAGENS_HORARIO = {
    "fora_do_horario": "A nova duração passa do fechamento ou invade um período bloqueado. Nada foi alterado.",
}


class AgendamentoCriarView(APIView):
    """UC04. Valida a entrada e delega a gravação a services.criar_agendamento."""

    def post(self, request):
        ser = CriarAgendamentoSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        dados = ser.validated_data

        barbeiro = barbeiro_unico()
        if barbeiro is None:
            return Response({"detail": "Nenhum barbeiro cadastrado."}, status=503)

        try:
            agendamento = criar_agendamento(
                barbeiro,
                dados["servicos"],
                dados["inicio"],
                {"nome": dados["nome"], "telefone": dados["telefone"]},
            )
        except ServicoInvalido as e:
            return Response({"servicos": [str(e)]}, status=status.HTTP_400_BAD_REQUEST)
        except HorarioIndisponivel as e:
            return Response({"motivo": e.motivo}, status=status.HTTP_409_CONFLICT)

        return Response(AgendamentoSerializer(agendamento).data, status=status.HTTP_201_CREATED)


class AgendamentoBarbeiroView(BarbeiroMixin, APIView):
    """UC11, UC12: o barbeiro ajusta duração e/ou status. Só PATCH; grava via services."""

    def patch(self, request, pk):
        ser = AjustarAgendamentoSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        dados = ser.validated_data
        try:
            agendamento = atualizar_agendamento(
                pk,
                self.barbeiro,
                duracao_min=dados.get("duracao_min"),
                status=dados.get("status"),
            )
        except Agendamento.DoesNotExist:
            return Response({"detail": "Agendamento não encontrado."}, status=status.HTTP_404_NOT_FOUND)
        except OperacaoInvalida as e:
            return Response(
                {"motivo": e.motivo, "detail": MENSAGENS_OPERACAO[e.motivo]},
                status=status.HTTP_409_CONFLICT,
            )
        except ConflitoComAgendamentos as e:
            # TODO(duvida-3): recusar e avisar, sem mover o próximo cliente, é suposição validada pelo estagiário.
            return resposta_conflito(
                "conflito_com_agendamento",
                "A nova duração invade outro agendamento. Nada foi alterado nem movido.",
                e.agendamentos,
            )
        except HorarioIndisponivel as e:
            return Response(
                {
                    "motivo": e.motivo,
                    "detail": MENSAGENS_HORARIO.get(e.motivo, "A nova duração não cabe na agenda."),
                },
                status=status.HTTP_409_CONFLICT,
            )
        return Response(AgendaSerializer(agendamento).data)
