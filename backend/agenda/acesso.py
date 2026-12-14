"""Acesso à área do barbeiro (RNF04): sessão do Django com CSRF."""

from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import BasePermission


class SessaoAutenticacao(SessionAuthentication):
    """Sessão do Django, com CSRF nas escritas.

    O DRF responde 403 a quem não está autenticado quando a classe não define
    `authenticate_header`. Definindo-o, a resposta passa a ser 401 (CA20), e o
    front redireciona ao login. 403 fica para quem está autenticado sem permissão.
    """

    def authenticate_header(self, request):
        return "Session"


def barbeiro_do_usuario(user):
    """O Barbeiro do usuário logado, ou None. TODO(duvida-1): usa-se o primeiro."""
    if not user or not user.is_authenticated:
        return None
    return user.barbeiros.order_by("pk").first()


class EhBarbeiro(BasePermission):
    """Usuário autenticado que tem perfil de Barbeiro."""

    message = "Apenas o barbeiro acessa esta área."

    def has_permission(self, request, view):
        return barbeiro_do_usuario(request.user) is not None


class BarbeiroMixin:
    """Autenticação por sessão e escopo no barbeiro do usuário logado."""

    authentication_classes = [SessaoAutenticacao]
    permission_classes = [EhBarbeiro]

    @property
    def barbeiro(self):
        return barbeiro_do_usuario(self.request.user)


def resposta_conflito(motivo, detail, agendamentos=()):
    """409 com o motivo e a lista dos agendamentos em conflito (dúvidas 3 e 6)."""
    from rest_framework import status
    from rest_framework.response import Response

    return Response(
        {
            "motivo": motivo,
            "detail": detail,
            "conflitos": [
                {
                    "id": a.pk,
                    "cliente": a.cliente.nome,
                    "inicio": a.inicio,
                    "fim": a.fim,
                    "status": a.status,
                }
                for a in agendamentos
            ],
        },
        status=status.HTTP_409_CONFLICT,
    )
