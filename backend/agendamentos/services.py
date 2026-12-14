"""Gravação de Agendamento (RN6). Toda escrita passa por aqui, dentro de transaction.atomic().

A proteção contra reservas simultâneas vem do SQLite com
"transaction_mode": "IMMEDIATE" (settings.py): atomic() abre a transação já
com a trava de escrita do banco, então a segunda reserva espera até o COMMIT
ou ROLLBACK da primeira e só então consulta a agenda. select_for_update()
não tem efeito no SQLite e não é usado.
"""

import secrets
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from agenda.disponibilidade import verificar
from agenda.models import Funcionamento
from catalogo.models import Servico

from .models import Agendamento, Cliente


class ServicoInvalido(Exception):
    """Lista de serviços vazia (RN1) ou com serviço inexistente ou inativo (dúvida 10)."""


class HorarioIndisponivel(Exception):
    """O horário pedido não cabe na agenda. `motivo` é um de
    "no_passado", "fora_do_horario" (E3), "fora_da_grade", "tempo_insuficiente" (E4) ou "ocupado" (E2)."""

    def __init__(self, motivo):
        self.motivo = motivo
        super().__init__(motivo)


def criar_agendamento(barbeiro, servicos, inicio, dados_cliente):
    """Cria um Agendamento confirmado.

    Levanta HorarioIndisponivel se não couber e ServicoInvalido se os serviços forem inválidos.

    servicos: Servico(s) ativos (ao menos um, RN1). inicio: datetime com fuso.
    dados_cliente: dict com "nome" e "telefone" (validados pelo serializer).
    """
    ids = {s.pk for s in servicos}
    if not ids:
        raise ServicoInvalido("Informe ao menos um serviço (RN1).")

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

        cliente = Cliente.objects.create(
            nome=dados_cliente["nome"], telefone=dados_cliente["telefone"]
        )
        agendamento = Agendamento.objects.create(
            cliente=cliente,
            barbeiro=barbeiro,
            inicio=inicio,
            duracao_min=duracao_min,
            codigo=secrets.token_urlsafe(32),
        )
        agendamento.servicos.set(do_banco)
        return agendamento
