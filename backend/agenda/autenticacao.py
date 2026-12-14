"""Login único de barbeiro e cliente, por sessão do Django (RNF04): /api/auth/.

Fluxo do front: GET csrf/ (cookie + token) -> POST login/ com o cabeçalho
X-CSRFToken -> a sessão vale nas rotas do barbeiro. O login troca o token CSRF,
então o front chama csrf/ de novo depois de entrar.
"""

from django.contrib.auth import authenticate, login, logout
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .acesso import (
    BARBEIRO,
    SessaoAutenticacao,
    TemPerfil,
    barbeiro_do_usuario,
    cliente_do_usuario,
    papel_do_usuario,
)

# Uma mensagem só para usuário inexistente, senha errada, usuário inativo e usuário
# sem perfil (barbeiro ou cliente): o corpo não revela se a conta existe.
CREDENCIAIS_INVALIDAS = "Usuário ou senha inválidos."


def dados_do_usuario(user):
    """O front redireciona pelo `papel`: barbeiro vai para /barbeiro, cliente para /cliente."""
    papel = papel_do_usuario(user)
    perfil = barbeiro_do_usuario(user) if papel == BARBEIRO else cliente_do_usuario(user)
    return {"username": user.get_username(), "nome": perfil.nome, "papel": papel}


class CsrfView(APIView):
    """Entrega o cookie CSRF e o token (o front pode estar em outra porta, sem ler o cookie)."""

    authentication_classes = []
    permission_classes = [AllowAny]

    @method_decorator(ensure_csrf_cookie)
    def get(self, request):
        return Response({"csrfToken": get_token(request)})


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(trim_whitespace=False)


# O DRF isenta as views de CSRF. Sem sessão ativa o DRF não confere o token, e um
# login sem CSRF permitiria forçar a sessão da vítima; por isso csrf_protect explícito.
@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    # Limite contra força bruta: a taxa do escopo "login" está em settings.py.
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        ser = LoginSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = authenticate(
            request,
            username=ser.validated_data["username"],
            password=ser.validated_data["password"],
        )
        # authenticate() já recusa usuário inativo. Só entra quem tem perfil de barbeiro ou de cliente.
        if user is None or papel_do_usuario(user) is None:
            return Response(
                {"detail": CREDENCIAIS_INVALIDAS}, status=status.HTTP_400_BAD_REQUEST
            )
        login(request, user)
        return Response(dados_do_usuario(user))


@method_decorator(csrf_protect, name="dispatch")
class LogoutView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    """Quem está logado e o papel. 401 sem sessão: o front manda para o login (CA20)."""

    authentication_classes = [SessaoAutenticacao]
    permission_classes = [TemPerfil]

    def get(self, request):
        return Response(dados_do_usuario(request.user))
