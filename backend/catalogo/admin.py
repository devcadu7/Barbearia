from django.contrib import admin

from .models import Servico


@admin.register(Servico)
class ServicoAdmin(admin.ModelAdmin):
    list_display = ("nome", "preco", "duracao_padrao_min", "ativo")
    list_filter = ("ativo",)
    search_fields = ("nome",)

    def has_delete_permission(self, request, obj=None):
        # Remover serviço é desativar (ativo=False), dúvida 10.
        return False
