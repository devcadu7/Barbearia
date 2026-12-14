"""Leituras da agenda usadas pela API (não gravam nada)."""

from datetime import datetime, timedelta

from django.conf import settings
from django.utils import timezone

from agendamentos.models import Agendamento

from .disponibilidade import horarios_livres
from .models import Barbeiro, Funcionamento


def barbeiro_unico():
    """TODO(duvida-1): modelam-se vários barbeiros, mas só um é cadastrado.
    O cliente não escolhe barbeiro; usa-se o primeiro. None se não há nenhum."""
    return Barbeiro.objects.order_by("pk").first()


def horarios_do_dia(barbeiro, dia, duracao_min):
    """Horários de início livres de `dia` (date) para `duracao_min`, com fuso local."""
    tz = timezone.get_current_timezone()
    funcionamento = (
        Funcionamento.objects.filter(barbeiro=barbeiro, dia_semana=dia.weekday())
        .values_list("abre", "fecha")
        .first()
    )
    ini_dia = datetime.combine(dia, datetime.min.time(), tzinfo=tz)
    fim_dia = ini_dia + timedelta(days=1)
    bloqueios = [
        (b.inicio, b.fim)
        for b in barbeiro.bloqueios.filter(inicio__lt=fim_dia, fim__gt=ini_dia)
    ]
    # Só confirmado ocupa a agenda (docs/arquitetura.md).
    ativos = [
        (a.inicio, a.fim)
        for a in Agendamento.objects.filter(
            barbeiro=barbeiro,
            status=Agendamento.Status.CONFIRMADO,
            inicio__lt=fim_dia,
            fim__gt=ini_dia,
        )
    ]
    return horarios_livres(
        dia=dia,
        funcionamento=funcionamento,
        bloqueios=bloqueios,
        agendamentos=ativos,
        duracao_min=duracao_min,
        passo_min=settings.PASSO_GRADE_MIN,
        tz=tz,
        agora=timezone.now(),
    )
