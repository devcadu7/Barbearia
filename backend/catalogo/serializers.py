from rest_framework import serializers

from .models import Servico


class ServicoSerializer(serializers.ModelSerializer):
    """Visão pública do catálogo (UC01)."""

    class Meta:
        model = Servico
        fields = ["id", "nome", "descricao", "preco", "duracao_padrao_min"]
        read_only_fields = fields


class ServicoGestaoSerializer(serializers.ModelSerializer):
    """Cadastro do barbeiro (UC08). Preço e duração são obrigatórios (RN3, CA14)."""

    class Meta:
        model = Servico
        fields = ["id", "nome", "descricao", "preco", "duracao_padrao_min", "ativo"]
