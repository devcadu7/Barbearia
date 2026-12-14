from django.core.validators import MinValueValidator
from django.db import models


class Servico(models.Model):
    """Serviço do catálogo. Não se apaga: desativa-se com ativo=False (dúvida 10)."""

    nome = models.CharField(max_length=100)
    descricao = models.TextField(blank=True)
    # Sem default: preço e duração são obrigatórios (RN3, CA14).
    preco = models.DecimalField(
        max_digits=8, decimal_places=2, validators=[MinValueValidator(0)]
    )
    duracao_padrao_min = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)]
    )
    ativo = models.BooleanField(default=True)

    class Meta:
        ordering = ["nome"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(preco__gte=0), name="servico_preco_nao_negativo"
            ),
            models.CheckConstraint(
                condition=models.Q(duracao_padrao_min__gte=1),
                name="servico_duracao_positiva",
            ),
        ]

    def __str__(self):
        return self.nome
