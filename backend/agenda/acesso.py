"""Acesso por papel (RNF04): sessão do Django com CSRF. O papel vem do perfil do usuário.

TODO(duvida-7): login único para barbeiro e cliente (mudança de requisito pedida pelo
estagiário em 2026-12-13, sujeita à confirmação do dono da barbearia)."""

from django.utils import timezone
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


def cliente_do_usuario(user):
    """O perfil Cliente do usuário logado, ou None."""
    if not user or not user.is_authenticated:
        return None
    return getattr(user, "cliente", None)


BARBEIRO, CLIENTE = "barbeiro", "cliente"


def papel_do_usuario(user):
    """"barbeiro", "cliente" ou None (sem perfil). Quem tem os dois perfis conta como barbeiro."""
    if barbeiro_do_usuario(user) is not None:
        return BARBEIRO
    if cliente_do_usuario(user) is not None:
        return CLIENTE
    return None


class EhBarbeiro(BasePermission):
    """Usuário autenticado com papel de barbeiro. Cliente logado recebe 403."""

    message = "Apenas o barbeiro acessa esta área."

    def has_permission(self, request, view):
        return papel_do_usuario(request.user) == BARBEIRO


class EhCliente(BasePermission):
    """Usuário autenticado com papel de cliente. Barbeiro logado recebe 403."""

    message = "Apenas o cliente acessa esta área."

    def has_permission(self, request, view):
        return papel_do_usuario(request.user) == CLIENTE


class TemPerfil(BasePermission):
    """Qualquer papel (barbeiro ou cliente)."""

    message = "Usuário sem perfil de barbeiro ou de cliente."

    def has_permission(self, request, view):
        return papel_do_usuario(request.user) is not None


class ClienteMixin:
    """Autenticação por sessão e escopo no Cliente do usuário logado."""

    authentication_classes = [SessaoAutenticacao]
    permission_classes = [EhCliente]

    @property
    def cliente(self):
        return cliente_do_usuario(self.request.user)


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
                    # Fuso da barbearia (RNF05): o front lê a hora do próprio texto.
                    "inicio": timezone.localtime(a.inicio),
                    "fim": timezone.localtime(a.fim),
                    "status": a.status,
                }
                for a in agendamentos
            ],
        },
        status=status.HTTP_409_CONFLICT,
    )
