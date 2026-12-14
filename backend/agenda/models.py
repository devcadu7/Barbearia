from django.conf import settings
from django.db import models


class Barbeiro(models.Model):
    # TODO(duvida-1): modelam-se vários barbeiros, cadastra-se um (suposição validada pelo estagiário).
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="barbeiros"
    )
    nome = models.CharField(max_length=100)

    class Meta:
        ordering = ["nome"]

    def __str__(self):
        return self.nome


class Funcionamento(models.Model):
    """Uma linha por dia de trabalho do barbeiro."""

    class DiaSemana(models.IntegerChoices):
        # Mesma numeração de datetime.weekday().
        SEGUNDA = 0, "Segunda-feira"
        TERCA = 1, "Terça-feira"
        QUARTA = 2, "Quarta-feira"
        QUINTA = 3, "Quinta-feira"
        SEXTA = 4, "Sexta-feira"
        SABADO = 5, "Sábado"
        DOMINGO = 6, "Domingo"

    barbeiro = models.ForeignKey(
        Barbeiro, on_delete=models.CASCADE, related_name="funcionamentos"
    )
    dia_semana = models.PositiveSmallIntegerField(choices=DiaSemana.choices)
    abre = models.TimeField()
    fecha = models.TimeField()

    class Meta:
        ordering = ["barbeiro", "dia_semana"]
        verbose_name = "funcionamento"
        verbose_name_plural = "funcionamentos"
        constraints = [
            models.UniqueConstraint(
                fields=["barbeiro", "dia_semana"], name="funcionamento_um_por_dia"
            ),
            models.CheckConstraint(
                condition=models.Q(abre__lt=models.F("fecha")),
                name="funcionamento_abre_antes_de_fechar",
            ),
        ]

    def __str__(self):
        return f"{self.barbeiro} - {self.get_dia_semana_display()} {self.abre:%H:%M}-{self.fecha:%H:%M}"


class Bloqueio(models.Model):
    """Período sem atendimento (RF12)."""

    barbeiro = models.ForeignKey(
        Barbeiro, on_delete=models.CASCADE, related_name="bloqueios"
    )
    inicio = models.DateTimeField()
    fim = models.DateTimeField()
    motivo = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["inicio"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(inicio__lt=models.F("fim")),
                name="bloqueio_inicio_antes_do_fim",
            ),
        ]

    def __str__(self):
        return f"{self.barbeiro}: {self.inicio:%d/%m/%Y %H:%M} a {self.fim:%d/%m/%Y %H:%M}"
