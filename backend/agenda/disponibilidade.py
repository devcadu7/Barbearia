"""Cálculo de horários livres (RN2, RN5, RN6, RN7).

Função pura: não acessa o banco nem o relógio. Quem chama busca o
funcionamento do dia, os bloqueios e os agendamentos ativos (confirmados)
e passa os intervalos prontos.

Todo intervalo é [inicio, fim): um atendimento que termina às 15h libera
as 15h para o próximo.
"""

from datetime import date, datetime, time, timedelta, tzinfo
from typing import Iterable, Optional, Tuple

Intervalo = Tuple[datetime, datetime]


def _sobrepoe(inicio: datetime, fim: datetime, outro: Intervalo) -> bool:
    # [inicio, fim) e [o_inicio, o_fim) se sobrepõem se cada um começa
    # antes de o outro terminar.
    return inicio < outro[1] and outro[0] < fim


def horarios_livres(
    *,
    dia: date,
    funcionamento: Optional[Tuple[time, time]],
    bloqueios: Iterable[Intervalo],
    agendamentos: Iterable[Intervalo],
    duracao_min: int,
    passo_min: int,
    tz: Optional[tzinfo] = None,
) -> list:
    """Devolve os horários de início livres do dia, em ordem crescente.

    funcionamento: (abre, fecha) do dia, ou None se o dia é fechado (CA15).
    bloqueios, agendamentos: intervalos (inicio, fim) de datetimes. Devem ter
        o mesmo tipo (naive ou aware) dos horários gerados; para aware, passe
        o fuso em `tz`.
    duracao_min: duração do atendimento em minutos (RN2).
    passo_min: passo da grade (TODO(duvida-9): 15 min por suposição validada
        pelo estagiário; o chamador decide o valor).
    """
    if duracao_min <= 0:
        raise ValueError("duracao_min deve ser positiva")
    if passo_min <= 0:
        raise ValueError("passo_min deve ser positivo")
    if funcionamento is None:
        return []

    abre, fecha = funcionamento
    abertura = datetime.combine(dia, abre, tzinfo=tz)
    fechamento = datetime.combine(dia, fecha, tzinfo=tz)
    duracao = timedelta(minutes=duracao_min)
    passo = timedelta(minutes=passo_min)

    ocupados = [*bloqueios, *agendamentos]
    livres = []
    inicio = abertura
    while inicio + duracao <= fechamento:
        fim = inicio + duracao
        if not any(_sobrepoe(inicio, fim, o) for o in ocupados):
            livres.append(inicio)
        inicio += passo
    return livres
