from rest_framework.generics import ListAPIView

from .models import Servico
from .serializers import ServicoSerializer


class ServicoListView(ListAPIView):
    """UC01: serviços ativos. Serviço desativado some só das novas reservas (dúvida 10)."""

    queryset = Servico.objects.filter(ativo=True)
    serializer_class = ServicoSerializer
    pagination_class = None
