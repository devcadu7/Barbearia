from django.contrib import admin

from .models import Barbeiro, Bloqueio, Funcionamento


@admin.register(Barbeiro)
class BarbeiroAdmin(admin.ModelAdmin):
    list_display = ("nome", "usuario")


@admin.register(Funcionamento)
class FuncionamentoAdmin(admin.ModelAdmin):
    list_display = ("barbeiro", "dia_semana", "abre", "fecha")
    list_filter = ("barbeiro",)


# TODO(duvida-6): ao criar Bloqueio sobre agendamentos existentes, a regra de recusa (CA17)
# virá em services.py; até lá, o admin grava Bloqueio sem essa checagem.
@admin.register(Bloqueio)
class BloqueioAdmin(admin.ModelAdmin):
    list_display = ("barbeiro", "inicio", "fim", "motivo")
    list_filter = ("barbeiro",)
