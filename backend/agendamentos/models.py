from datetime import timedelta

from django.conf import settings
from django.db import models


class Cliente(models.Model):
    """Perfil do cliente, ligado a um usuário que entra pelo mesmo login do barbeiro.

    TODO(duvida-7): login único para barbeiro e cliente é mudança de requisito pedida
    pelo estagiário (2026-12-13), sujeita à confirmação do dono da barbearia.
    Nome e telefone vêm daqui: o agendamento usa o cliente da sessão.
    """

    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="cliente"
    )
    nome = models.CharField(max_length=100)
    telefone = models.CharField(max_length=20)

    def __str__(self):
        return f"{self.nome} ({self.telefone})"


class Agendamento(models.Model):
    """Toda gravação passa por agendamentos/services.py (RN6), nunca direto por view, serializer ou admin."""

    class Status(models.TextChoices):
        # TODO(duvida-2): sem aprovação do barbeiro, o status inicial é confirmado.
        # TODO(duvida-8): lista de status. Todas são suposições validadas pelo estagiário.
        CONFIRMADO = "confirmado", "Confirmado"
        CANCELADO = "cancelado", "Cancelado"
        CONCLUIDO = "concluido", "Concluído"
        NAO_COMPARECEU = "nao_compareceu", "Não compareceu"

    cliente = models.ForeignKey(
        Cliente, on_delete=models.PROTECT, related_name="agendamentos"
    )
    barbeiro = models.ForeignKey(
        "agenda.Barbeiro", on_delete=models.PROTECT, related_name="agendamentos"
    )
    servicos = models.ManyToManyField("catalogo.Servico", related_name="agendamentos")
    inicio = models.DateTimeField()
    # Gravada no agendamento: mudar a duração padrão do serviço não a altera (RN8).
    duracao_min = models.PositiveSmallIntegerField()
    # Sempre inicio + duracao_min, calculado em save(). Existe para a consulta de sobreposição.
    fim = models.DateTimeField(editable=False)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.CONFIRMADO
    )

    class Meta:
        ordering = ["inicio"]
        indexes = [
            models.Index(fields=["barbeiro", "inicio", "fim"], name="agend_sobreposicao_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(duracao_min__gte=1),
                name="agendamento_duracao_positiva",
            ),
            models.CheckConstraint(
                condition=models.Q(inicio__lt=models.F("fim")),
                name="agendamento_inicio_antes_do_fim",
            ),
        ]

    def __str__(self):
        return f"{self.cliente.nome} - {self.inicio:%d/%m/%Y %H:%M} ({self.status})"

    def save(self, *args, **kwargs):
        self.fim = self.inicio + timedelta(minutes=self.duracao_min)
        update_fields = kwargs.get("update_fields")
        if update_fields is not None and "fim" not in update_fields:
            kwargs["update_fields"] = [*update_fields, "fim"]
        super().save(*args, **kwargs)
