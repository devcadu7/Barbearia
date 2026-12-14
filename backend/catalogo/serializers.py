from rest_framework import serializers

from .models import Servico


class ServicoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Servico
        fields = ["id", "nome", "descricao", "preco", "duracao_padrao_min"]
        read_only_fields = fields
