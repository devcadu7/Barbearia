"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import SimpleRouter

from agenda.autenticacao import CsrfView, LoginView, LogoutView, MeView
from agenda.views import AgendaView, BloqueioViewSet, DisponibilidadeView, FuncionamentoViewSet
from agendamentos.views import (
    AgendamentoBarbeiroView,
    AgendamentoCriarView,
    CancelarMeuAgendamentoView,
    MeusAgendamentosView,
)
from catalogo.views import ServicoViewSet

router = SimpleRouter()
router.register('servicos', ServicoViewSet, basename='servico')
router.register('funcionamento', FuncionamentoViewSet, basename='funcionamento')
router.register('bloqueios', BloqueioViewSet, basename='bloqueio')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include(router.urls)),
    path('api/auth/csrf/', CsrfView.as_view()),
    path('api/auth/login/', LoginView.as_view()),
    path('api/auth/logout/', LogoutView.as_view()),
    path('api/auth/me/', MeView.as_view()),
    path('api/disponibilidade/', DisponibilidadeView.as_view()),
    path('api/agenda/', AgendaView.as_view()),
    path('api/agendamentos/', AgendamentoCriarView.as_view()),
    path('api/agendamentos/<int:pk>/', AgendamentoBarbeiroView.as_view()),
    path('api/meus-agendamentos/', MeusAgendamentosView.as_view()),
    path('api/meus-agendamentos/<int:pk>/cancelar/', CancelarMeuAgendamentoView.as_view()),
]
