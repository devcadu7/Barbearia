from django.contrib import admin

from .models import Agendamento, Cliente


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ("nome", "telefone")
    search_fields = ("nome", "telefone")


@admin.register(Agendamento)
class AgendamentoAdmin(admin.ModelAdmin):
    """Somente leitura: gravar ou alterar Agendamento só via services.py (RN6)."""

    list_display = ("inicio", "fim", "cliente", "barbeiro", "status")
    list_filter = ("status", "barbeiro")
    search_fields = ("cliente__nome", "cliente__telefone")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
