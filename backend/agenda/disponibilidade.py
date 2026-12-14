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
    agora: datetime,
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
    agora: obrigatório; horários com início <= agora são omitidos (CA24).
        Mesmo tipo (naive ou aware) dos horários gerados.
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
        if inicio > agora and not any(_sobrepoe(inicio, fim, o) for o in ocupados):
            livres.append(inicio)
        inicio += passo
    return livres


NO_PASSADO = "no_passado"
FORA_DO_HORARIO = "fora_do_horario"
TEMPO_INSUFICIENTE = "tempo_insuficiente"
OCUPADO = "ocupado"
FORA_DA_GRADE = "fora_da_grade"


def verificar(
    *,
    inicio: datetime,
    fim: datetime,
    funcionamento: Optional[Tuple[time, time]],
    bloqueios: Iterable[Intervalo],
    agendamentos: Iterable[Intervalo],
    passo_min: int,
    agora: datetime,
    ignorar_passado: bool = False,
) -> Optional[str]:
    """Diz se [inicio, fim) cabe na agenda. Devolve None se cabe, ou o motivo.

    funcionamento: (abre, fecha) do dia de `inicio`, ou None se fechado.
    inicio e fim devem estar no fuso em que funcionamento é expresso.
    passo_min: passo da grade, contada a partir da abertura (como em horarios_livres).

    agora: obrigatório; recusa inicio <= agora (mesmo tipo de `inicio`, CA24).
    ignorar_passado: pula só a checagem de "no_passado". Serve para revalidar um
        agendamento que já existe (ajuste de duração), cujo início pode ter passado.

    Motivos, nesta ordem de precedência:
    - "no_passado": inicio <= agora.
    - "fora_do_horario": dia fechado, fora de abre/fecha ou sobre bloqueio (E3).
    - "fora_da_grade": dentro do expediente, mas início fora da grade de passo_min.
    - "ocupado": começa dentro de outro agendamento (E2).
    - "tempo_insuficiente": começa livre, mas invade o próximo agendamento (E4).
    """
    if not ignorar_passado and inicio <= agora:
        return NO_PASSADO
    if funcionamento is None:
        return FORA_DO_HORARIO
    abre, fecha = funcionamento
    abertura = datetime.combine(inicio.date(), abre, tzinfo=inicio.tzinfo)
    fechamento = datetime.combine(inicio.date(), fecha, tzinfo=inicio.tzinfo)
    if inicio < abertura or fim > fechamento:
        return FORA_DO_HORARIO
    if any(_sobrepoe(inicio, fim, b) for b in bloqueios):
        return FORA_DO_HORARIO
    if (inicio - abertura).total_seconds() % (passo_min * 60) != 0:
        return FORA_DA_GRADE

    conflitos = [a for a in agendamentos if _sobrepoe(inicio, fim, a)]
    if not conflitos:
        return None
    if any(a[0] <= inicio for a in conflitos):
        return OCUPADO
    return TEMPO_INSUFICIENTE
