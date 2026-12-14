from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from agenda.acesso import BarbeiroMixin, ClienteMixin, resposta_conflito
from agenda.consultas import barbeiro_unico
from agenda.serializers import AgendaSerializer

from .models import Agendamento
from .serializers import (
    AgendamentoSerializer,
    AjustarAgendamentoSerializer,
    CriarAgendamentoSerializer,
)
from .services import (
    AgendamentoNaoEncontrado,
    ConflitoComAgendamentos,
    HorarioIndisponivel,
    OperacaoInvalida,
    PerfilIncompleto,
    PrazoCancelamentoVencido,
    ServicoInvalido,
    agendamentos_do_cliente,
    atualizar_agendamento,
    cancelar_agendamento,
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


class AgendamentoCriarView(ClienteMixin, APIView):
    """UC04. Exige cliente logado, valida a entrada e delega a gravação a services.criar_agendamento.

    TODO(duvida-7): o cliente vem da sessão (mudança de requisito pedida pelo estagiário).
    """

    def post(self, request):
        ser = CriarAgendamentoSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        dados = ser.validated_data

        barbeiro = barbeiro_unico()
        if barbeiro is None:
            return Response({"detail": "Nenhum barbeiro cadastrado."}, status=503)

        try:
            agendamento = criar_agendamento(
                barbeiro, dados["servicos"], dados["inicio"], self.cliente
            )
        except ServicoInvalido as e:
            return Response({"servicos": [str(e)]}, status=status.HTTP_400_BAD_REQUEST)
        except PerfilIncompleto as e:
            # TODO(duvida-11): só se exige que o dado exista; o formato do telefone está em aberto.
            return Response(
                {c: ["Complete seu perfil: este dado é obrigatório."] for c in e.campos},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except HorarioIndisponivel as e:
            return Response({"motivo": e.motivo}, status=status.HTTP_409_CONFLICT)

        return Response(AgendamentoSerializer(agendamento).data, status=status.HTTP_201_CREATED)


class MeusAgendamentosView(ClienteMixin, APIView):
    """UC05: o cliente logado vê só os próprios agendamentos."""

    def get(self, request):
        return Response(
            AgendamentoSerializer(agendamentos_do_cliente(self.cliente), many=True).data
        )


class CancelarMeuAgendamentoView(ClienteMixin, APIView):
    """UC06: o cliente logado cancela o próprio agendamento, dentro do prazo. Grava via services.

    TODO(duvida-4): prazo de 2h em settings é suposição validada pelo estagiário.
    """

    def post(self, request, pk):
        try:
            agendamento = cancelar_agendamento(self.cliente, pk)
        except AgendamentoNaoEncontrado:
            # CA22: id inexistente e id de outro cliente têm a mesma resposta.
            return Response(
                {"detail": "Agendamento não encontrado."}, status=status.HTTP_404_NOT_FOUND
            )
        except OperacaoInvalida as e:
            return Response(
                {"motivo": e.motivo, "detail": MENSAGENS_OPERACAO[e.motivo]},
                status=status.HTTP_409_CONFLICT,
            )
        except PrazoCancelamentoVencido:
            return Response(
                {
                    "motivo": "prazo_cancelamento_vencido",
                    "detail": "O prazo para cancelar pelo site acabou. Fale com a barbearia.",
                },
                status=status.HTTP_409_CONFLICT,
            )
        return Response(AgendamentoSerializer(agendamento).data)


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
