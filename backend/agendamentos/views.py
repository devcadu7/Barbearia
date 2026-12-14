from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from agenda.consultas import barbeiro_unico

from .serializers import AgendamentoSerializer, CriarAgendamentoSerializer
from .services import HorarioIndisponivel, ServicoInvalido, criar_agendamento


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
