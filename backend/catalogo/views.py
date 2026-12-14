from rest_framework import status, viewsets
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from agenda.acesso import EhBarbeiro, SessaoAutenticacao, barbeiro_do_usuario

from .models import Servico
from .serializers import ServicoGestaoSerializer, ServicoSerializer


class ServicoViewSet(viewsets.ModelViewSet):
    """`GET` é público (UC01); criar, editar e remover exigem o barbeiro (UC08).

    Remover é desativar (`ativo=False`): agendamentos futuros continuam valendo e o
    serviço some só das novas reservas (dúvida 10). Mudar a duração padrão não
    altera agendamentos já gravados (RN8): a duração fica copiada no agendamento.
    """

    authentication_classes = [SessaoAutenticacao]
    pagination_class = None

    def get_permissions(self):
        if self.action == "list":
            return [AllowAny()]
        return [EhBarbeiro()]

    def _eh_barbeiro(self):
        return barbeiro_do_usuario(self.request.user) is not None

    def get_serializer_class(self):
        return ServicoGestaoSerializer if self._eh_barbeiro() else ServicoSerializer

    def get_queryset(self):
        qs = Servico.objects.all()
        if self.action == "list":
            # Padrão: só ativos, também para o barbeiro (a tela de agendar usa esta lista).
            quer_inativos = self.request.query_params.get("incluir_inativos") == "true"
            if not (self._eh_barbeiro() and quer_inativos):
                qs = qs.filter(ativo=True)
        return qs

    def destroy(self, request, *args, **kwargs):
        servico = self.get_object()
        servico.ativo = False
        servico.save(update_fields=["ativo"])
        return Response(status=status.HTTP_204_NO_CONTENT)
