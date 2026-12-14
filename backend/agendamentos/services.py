"""Gravação de Agendamento (RN6). Toda escrita passa por aqui, dentro de transaction.atomic().

A proteção contra reservas simultâneas vem do SQLite com
"transaction_mode": "IMMEDIATE" (settings.py): atomic() abre a transação já
com a trava de escrita do banco, então a segunda reserva espera até o COMMIT
ou ROLLBACK da primeira e só então consulta a agenda. select_for_update()
não tem efeito no SQLite e não é usado.
"""

from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from agenda.disponibilidade import OCUPADO, TEMPO_INSUFICIENTE, verificar
from agenda.models import Bloqueio, Funcionamento
from catalogo.models import Servico

from .models import Agendamento


class ServicoInvalido(Exception):
    """Lista de serviços vazia (RN1) ou com serviço inexistente ou inativo (dúvida 10)."""


class HorarioIndisponivel(Exception):
    """O horário pedido não cabe na agenda. `motivo` é um de
    "no_passado", "fora_do_horario" (E3), "fora_da_grade", "tempo_insuficiente" (E4) ou "ocupado" (E2)."""

    def __init__(self, motivo):
        self.motivo = motivo
        super().__init__(motivo)


class PerfilIncompleto(Exception):
    """O perfil do cliente não tem os dados exigidos (E1). `campos`: os que faltam.

    TODO(duvida-11): hoje só se exige nome e telefone não vazios; o formato do telefone
    segue sem decisão.
    """

    def __init__(self, campos):
        self.campos = campos
        super().__init__(", ".join(campos))


def criar_agendamento(barbeiro, servicos, inicio, cliente):
    """Cria um Agendamento confirmado para o `cliente` (o perfil do usuário logado).

    Levanta HorarioIndisponivel se não couber, ServicoInvalido se os serviços forem
    inválidos e PerfilIncompleto se o perfil não tiver nome ou telefone.

    servicos: Servico(s) ativos (ao menos um, RN1). inicio: datetime com fuso.
    """
    ids = {s.pk for s in servicos}
    if not ids:
        raise ServicoInvalido("Informe ao menos um serviço (RN1).")
    faltam = [c for c in ("nome", "telefone") if not getattr(cliente, c).strip()]
    if faltam:
        raise PerfilIncompleto(faltam)

    with transaction.atomic():
        # Durações lidas já dentro da transação (RN3). Serviço inativo não
        # aceita novas reservas (dúvida 10).
        do_banco = list(Servico.objects.filter(pk__in=ids, ativo=True))
        if len(do_banco) != len(ids):
            raise ServicoInvalido("Serviço inexistente ou inativo.")

        # TODO(duvida-5): combo = soma das durações padrão, sem desconto
        # (suposição validada pelo estagiário).
        duracao_min = sum(s.duracao_padrao_min for s in do_banco)
        fim = inicio + timedelta(minutes=duracao_min)

        # Funcionamento é expresso no horário local da barbearia.
        local = timezone.localtime(inicio)
        local_fim = local + timedelta(minutes=duracao_min)
        funcionamento = (
            Funcionamento.objects.filter(
                barbeiro=barbeiro, dia_semana=local.weekday()
            )
            .values_list("abre", "fecha")
            .first()
        )
        bloqueios = [
            (b.inicio, b.fim)
            for b in barbeiro.bloqueios.filter(inicio__lt=fim, fim__gt=inicio)
        ]
        # Só confirmado ocupa a agenda (docs/arquitetura.md).
        ativos = [
            (a.inicio, a.fim)
            for a in Agendamento.objects.filter(
                barbeiro=barbeiro,
                status=Agendamento.Status.CONFIRMADO,
                inicio__lt=fim,
                fim__gt=inicio,
            )
        ]

        motivo = verificar(
            inicio=local,
            fim=local_fim,
            funcionamento=funcionamento,
            bloqueios=bloqueios,
            agendamentos=ativos,
            passo_min=settings.PASSO_GRADE_MIN,
            agora=timezone.now(),
        )
        if motivo:
            raise HorarioIndisponivel(motivo)

        agendamento = Agendamento.objects.create(
            cliente=cliente,
            barbeiro=barbeiro,
            inicio=inicio,
            duracao_min=duracao_min,
        )
        agendamento.servicos.set(do_banco)
        return agendamento


# --- Cliente: consultar e cancelar os próprios agendamentos (UC05, UC06) ------


class AgendamentoNaoEncontrado(Exception):
    """Não há agendamento com esse id para esse cliente. Id inexistente e id de outro
    cliente são o mesmo caso (CA22): nada revela que o agendamento existe."""


class PrazoCancelamentoVencido(Exception):
    """Falta menos que settings.PRAZO_CANCELAMENTO_MIN para o início (ou já começou)."""


def agendamentos_do_cliente(cliente):
    """UC05: só os agendamentos do `cliente` (o da sessão), do mais novo ao mais antigo.

    TODO(duvida-7): login único (mudança de requisito pedida pelo estagiário).
    """
    return (
        Agendamento.objects.filter(cliente=cliente)
        .select_related("cliente")
        .prefetch_related("servicos")
        .order_by("-inicio")
    )


def cancelar_agendamento(cliente, pk):
    """UC06: o `cliente` cancela o próprio agendamento, dentro do prazo.

    Levanta AgendamentoNaoEncontrado (inexistente ou de outro cliente),
    OperacaoInvalida("agendamento_nao_confirmado") se já não estiver confirmado, ou
    PrazoCancelamentoVencido (então só o barbeiro cancela).

    TODO(duvida-4): prazo mínimo de settings.PRAZO_CANCELAMENTO_MIN (120 min) é
    suposição validada pelo estagiário.
    """
    with transaction.atomic():
        # Relido dentro da transação: a trava de escrita já está tomada.
        try:
            agendamento = Agendamento.objects.select_related("cliente").get(
                pk=pk, cliente=cliente
            )
        except Agendamento.DoesNotExist:
            raise AgendamentoNaoEncontrado from None
        if agendamento.status != Agendamento.Status.CONFIRMADO:
            raise OperacaoInvalida("agendamento_nao_confirmado")
        limite = agendamento.inicio - timedelta(minutes=settings.PRAZO_CANCELAMENTO_MIN)
        if timezone.now() > limite:
            raise PrazoCancelamentoVencido
        agendamento.status = Agendamento.Status.CANCELADO
        agendamento.save()
        return agendamento


# --- Barbeiro: bloqueios (UC10) e ajuste de agendamento (UC11, UC12) ---------


class ConflitoComAgendamentos(Exception):
    """O período pedido para bloqueio, ou a nova duração, colide com agendamentos confirmados.

    `agendamentos`: lista dos Agendamento em conflito. Nada é movido nem cancelado.
    """

    def __init__(self, agendamentos):
        self.agendamentos = agendamentos
        super().__init__("Conflito com agendamentos confirmados.")


class OperacaoInvalida(Exception):
    """Mudança de agendamento recusada. `motivo` é um de "agendamento_nao_confirmado",
    "nao_compareceu_antes_do_inicio" ou "concluido_antes_do_inicio"."""

    def __init__(self, motivo):
        self.motivo = motivo
        super().__init__(motivo)


def _confirmados_no_periodo(barbeiro, inicio, fim, excluir_pk=None):
    # Só confirmado ocupa a agenda (docs/arquitetura.md). Intervalo [inicio, fim).
    qs = Agendamento.objects.filter(
        barbeiro=barbeiro,
        status=Agendamento.Status.CONFIRMADO,
        inicio__lt=fim,
        fim__gt=inicio,
    ).select_related("cliente")
    if excluir_pk is not None:
        qs = qs.exclude(pk=excluir_pk)
    return list(qs.order_by("inicio"))


def criar_bloqueio(barbeiro, inicio, fim, motivo=""):
    """Cria um Bloqueio (RF12). Levanta ConflitoComAgendamentos se houver agendamento confirmado no período.

    TODO(duvida-6): recusar e listar os conflitos, sem cancelar nada, é suposição
    validada pelo estagiário; o barbeiro cancela os agendamentos e depois bloqueia.
    """
    with transaction.atomic():
        conflitos = _confirmados_no_periodo(barbeiro, inicio, fim)
        if conflitos:
            raise ConflitoComAgendamentos(conflitos)
        return Bloqueio.objects.create(
            barbeiro=barbeiro, inicio=inicio, fim=fim, motivo=motivo
        )


def atualizar_bloqueio(bloqueio, inicio, fim, motivo):
    """Altera um Bloqueio, revalidando conflito com o período novo. TODO(duvida-6)."""
    with transaction.atomic():
        conflitos = _confirmados_no_periodo(bloqueio.barbeiro, inicio, fim)
        if conflitos:
            raise ConflitoComAgendamentos(conflitos)
        bloqueio.inicio, bloqueio.fim, bloqueio.motivo = inicio, fim, motivo
        bloqueio.save()
        return bloqueio


def atualizar_agendamento(pk, barbeiro, duracao_min=None, status=None):
    """Ajusta a duração (RN4, UC12) e/ou o status (UC11) de um agendamento do barbeiro.

    Tudo ou nada, numa só transação. Só agendamento `confirmado` muda. Levanta
    Agendamento.DoesNotExist, OperacaoInvalida, ConflitoComAgendamentos (outro
    agendamento no caminho) ou HorarioIndisponivel (fora do funcionamento ou sobre
    bloqueio, com os motivos de `verificar`).

    TODO(duvida-3): se a nova duração colide, recusa e avisa; nunca empurra o
    próximo cliente (suposição validada pelo estagiário).
    TODO(duvida-8): concluido e nao_compareceu só depois do início (suposição
    validada pelo estagiário).
    """
    with transaction.atomic():
        # Relido dentro da transação: a trava de escrita já está tomada.
        agendamento = Agendamento.objects.select_related("cliente").get(
            pk=pk, barbeiro=barbeiro
        )
        if agendamento.status != Agendamento.Status.CONFIRMADO:
            raise OperacaoInvalida("agendamento_nao_confirmado")

        if status in _SO_APOS_O_INICIO and timezone.now() < agendamento.inicio:
            raise OperacaoInvalida(f"{status}_antes_do_inicio")

        novo_status = status or agendamento.status
        novo_fim = agendamento.inicio
        if duracao_min is not None:
            novo_fim = agendamento.inicio + timedelta(minutes=duracao_min)
        # Reduzir nunca cria conflito novo, então só estender é revalidado.
        if novo_status == Agendamento.Status.CONFIRMADO and novo_fim > agendamento.fim:
            _revalidar_extensao(agendamento, barbeiro, novo_fim)

        if duracao_min is not None:
            agendamento.duracao_min = duracao_min
        agendamento.status = novo_status
        agendamento.save()  # save() recalcula `fim`
        return agendamento


_SO_APOS_O_INICIO = (
    Agendamento.Status.NAO_COMPARECEU,
    Agendamento.Status.CONCLUIDO,
)


def _revalidar_extensao(agendamento, barbeiro, novo_fim):
    """Confere com `verificar` (RN6, RN7) que [inicio, novo_fim) cabe na agenda."""
    local = timezone.localtime(agendamento.inicio)
    funcionamento = (
        Funcionamento.objects.filter(barbeiro=barbeiro, dia_semana=local.weekday())
        .values_list("abre", "fecha")
        .first()
    )
    bloqueios = [
        (b.inicio, b.fim)
        for b in barbeiro.bloqueios.filter(
            inicio__lt=novo_fim, fim__gt=agendamento.inicio
        )
    ]
    outros = _confirmados_no_periodo(
        barbeiro, agendamento.inicio, novo_fim, excluir_pk=agendamento.pk
    )
    motivo = verificar(
        inicio=local,
        fim=timezone.localtime(novo_fim),
        funcionamento=funcionamento,
        bloqueios=bloqueios,
        agendamentos=[(a.inicio, a.fim) for a in outros],
        # O início já foi validado ao agendar: aqui não vale "passado" nem a grade
        # (passo de 1 min = sem restrição de grade).
        passo_min=1,
        agora=timezone.now(),
        ignorar_passado=True,
    )
    if motivo in (OCUPADO, TEMPO_INSUFICIENTE):
        raise ConflitoComAgendamentos(outros)
    if motivo:
        raise HorarioIndisponivel(motivo)


# --- Barbeiro: funcionamento (UC09) -------------------------------------------


def _fora_do_expediente(barbeiro, dia_semana, janela):
    """Agendamentos confirmados e futuros de `dia_semana` que não cabem em `janela`.

    janela: (abre, fecha) ou None se o dia ficará fechado. Só os futuros contam:
    os que já passaram não podem travar a edição do expediente para sempre.
    """
    # Django numera week_day de 1 (domingo) a 7; weekday() vai de 0 (segunda) a 6.
    qs = (
        Agendamento.objects.filter(
            barbeiro=barbeiro,
            status=Agendamento.Status.CONFIRMADO,
            inicio__gt=timezone.now(),
            inicio__week_day=(dia_semana + 1) % 7 + 1,
        )
        .select_related("cliente")
        .order_by("inicio")
    )
    if janela is None:
        return list(qs)
    abre, fecha = janela
    fora = []
    for a in qs:
        ini, fim = timezone.localtime(a.inicio), timezone.localtime(a.fim)
        if ini.time() < abre or fim.date() != ini.date() or fim.time() > fecha:
            fora.append(a)
    return fora


def atualizar_funcionamento(funcionamento, dia_semana, abre, fecha):
    """Altera um Funcionamento. Recusa se deixar agendamento confirmado fora do expediente.

    TODO(duvida-6): recusar e listar, sem cancelar nada (mesma lógica do CA17), é
    suposição validada pelo estagiário. Mover a linha para outro dia fecha o dia antigo.
    """
    barbeiro = funcionamento.barbeiro
    with transaction.atomic():
        conflitos = []
        if dia_semana != funcionamento.dia_semana:
            conflitos += _fora_do_expediente(barbeiro, funcionamento.dia_semana, None)
        conflitos += _fora_do_expediente(barbeiro, dia_semana, (abre, fecha))
        if conflitos:
            raise ConflitoComAgendamentos(sorted(conflitos, key=lambda a: a.inicio))
        funcionamento.dia_semana, funcionamento.abre, funcionamento.fecha = (
            dia_semana,
            abre,
            fecha,
        )
        funcionamento.save()
        return funcionamento


def remover_funcionamento(funcionamento):
    """Remove o dia de funcionamento (o dia fica fechado). TODO(duvida-6): como em atualizar_funcionamento."""
    with transaction.atomic():
        conflitos = _fora_do_expediente(
            funcionamento.barbeiro, funcionamento.dia_semana, None
        )
        if conflitos:
            raise ConflitoComAgendamentos(conflitos)
        funcionamento.delete()
