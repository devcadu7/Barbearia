"""Testes de agendamentos.services.criar_agendamento (UC04).

Horários em America/Sao_Paulo (TIME_ZONE do projeto). 2026-12-14 é segunda-feira.
"""

import threading
from unittest import mock
from datetime import datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase, TransactionTestCase

from agenda.models import Barbeiro, Bloqueio, Funcionamento
from agendamentos.models import Agendamento, Cliente
from agendamentos.services import (
    HorarioIndisponivel,
    PerfilIncompleto,
    ServicoInvalido,
    criar_agendamento,
)
from catalogo.models import Servico

TZ = ZoneInfo("America/Sao_Paulo")


def novo_cliente(nome="João", telefone="11999999999", username=None):
    """Cliente com usuário (login único): o agendamento usa o cliente da sessão."""
    username = username or nome.lower()
    user = get_user_model().objects.create_user(username, password="x")
    return Cliente.objects.create(usuario=user, nome=nome, telefone=telefone)


def h(hora, minuto=0, dia=14):
    return datetime(2026, 12, dia, hora, minuto, tzinfo=TZ)


AGORA = datetime(2026, 12, 13, 12, 0, tzinfo=TZ)  # domingo, véspera da segunda usada nos testes


def fixar_agora(testcase, agora=AGORA):
    """Congela timezone.now() para os testes não dependerem da data real."""
    testcase.enterContext(mock.patch("django.utils.timezone.now", return_value=agora))


def montar_cenario(testcase):
    fixar_agora(testcase)
    user = get_user_model().objects.create_user("barbeiro", password="x")
    testcase.barbeiro = Barbeiro.objects.create(usuario=user, nome="Zé")
    testcase.cliente = novo_cliente()
    # Segunda-feira, 9h às 18h.
    Funcionamento.objects.create(
        barbeiro=testcase.barbeiro,
        dia_semana=Funcionamento.DiaSemana.SEGUNDA,
        abre=time(9),
        fecha=time(18),
    )
    testcase.corte = Servico.objects.create(
        nome="Corte", preco=Decimal("40.00"), duracao_padrao_min=30
    )
    testcase.barba = Servico.objects.create(
        nome="Barba", preco=Decimal("25.00"), duracao_padrao_min=20
    )
    testcase.hidratacao = Servico.objects.create(
        nome="Hidratação", preco=Decimal("50.00"), duracao_padrao_min=45
    )
    testcase.sobrancelha = Servico.objects.create(
        nome="Sobrancelha", preco=Decimal("15.00"), duracao_padrao_min=40
    )


class CriarAgendamentoTests(TestCase):
    def setUp(self):
        montar_cenario(self)

    def test_ca24_no_passado_recusa_inicio_antes_de_agora(self):
        fixar_agora(self, h(14, 0))
        with self.assertRaises(HorarioIndisponivel) as ctx:
            criar_agendamento(self.barbeiro, [self.corte], h(13, 45), self.cliente)
        self.assertEqual(ctx.exception.motivo, "no_passado")
        self.assertEqual(Agendamento.objects.count(), 0)

    def test_no_passado_recusa_inicio_igual_a_agora(self):
        fixar_agora(self, h(14, 0))
        with self.assertRaises(HorarioIndisponivel) as ctx:
            criar_agendamento(self.barbeiro, [self.corte], h(14, 0), self.cliente)
        self.assertEqual(ctx.exception.motivo, "no_passado")

    def test_no_passado_aceita_inicio_depois_de_agora(self):
        fixar_agora(self, h(14, 0))
        ag = criar_agendamento(self.barbeiro, [self.corte], h(14, 15), self.cliente)
        self.assertEqual(ag.inicio, h(14, 15))

    def test_ca04_horario_livre_grava_agendamento_completo(self):
        ag = criar_agendamento(self.barbeiro, [self.corte], h(14), self.cliente)

        ag = Agendamento.objects.get(pk=ag.pk)
        self.assertEqual(ag.cliente.nome, "João")
        self.assertEqual(ag.cliente.telefone, "11999999999")
        self.assertEqual(ag.barbeiro, self.barbeiro)
        self.assertEqual(list(ag.servicos.all()), [self.corte])
        self.assertEqual(ag.inicio, h(14))
        self.assertEqual(ag.duracao_min, 30)
        self.assertEqual(ag.fim, h(14, 30))
        self.assertEqual(ag.status, Agendamento.Status.CONFIRMADO)
        # Código para o cliente consultar/cancelar (dúvida 7).
        self.assertEqual(ag.cliente, self.cliente)  # o cliente da sessão, não dados soltos

    def test_ca09_combo_e_a_soma_das_duracoes_sem_desconto(self):
        # TODO(duvida-5): combo = soma das durações padrão (suposição validada pelo estagiário).
        ag = criar_agendamento(self.barbeiro, [self.corte, self.barba], h(14), self.cliente)

        ag.refresh_from_db()
        self.assertEqual(ag.duracao_min, 50)
        self.assertEqual(ag.fim, h(14, 50))
        self.assertEqual(ag.servicos.count(), 2)

    def test_ca13_mudar_duracao_padrao_nao_altera_agendamento_existente(self):
        ag = criar_agendamento(self.barbeiro, [self.sobrancelha], h(14), self.cliente)
        self.assertEqual(ag.duracao_min, 40)

        self.sobrancelha.duracao_padrao_min = 50
        self.sobrancelha.save()

        ag.refresh_from_db()
        self.assertEqual(ag.duracao_min, 40)
        self.assertEqual(ag.fim, h(14, 40))
        # Novas reservas já usam a duração nova.
        novo = criar_agendamento(self.barbeiro, [self.sobrancelha], h(16), self.cliente)
        self.assertEqual(novo.duracao_min, 50)

    def test_ca07_recusa_servico_que_termina_depois_do_fechamento(self):
        # Fecha às 18h: 17h40 + 40 min termina às 18h20.
        with self.assertRaises(HorarioIndisponivel) as ctx:
            criar_agendamento(self.barbeiro, [self.sobrancelha], h(17, 40), self.cliente)
        self.assertEqual(ctx.exception.motivo, "fora_do_horario")
        self.assertEqual(Agendamento.objects.count(), 0)

    def test_limite_na_grade_que_termina_exatamente_no_fechamento_e_aceito(self):
        # 17h15 + 45 min = 18h00, intervalo [inicio, fim): cabe.
        ag = criar_agendamento(self.barbeiro, [self.hidratacao], h(17, 15), self.cliente)
        self.assertEqual(ag.fim, h(18))

    def test_recusa_inicio_fora_da_grade(self):
        # 17h20 + 40 min = 18h00 caberia no expediente; só a grade de 15 min recusa.
        with self.assertRaises(HorarioIndisponivel) as ctx:
            criar_agendamento(self.barbeiro, [self.sobrancelha], h(17, 20), self.cliente)
        self.assertEqual(ctx.exception.motivo, "fora_da_grade")
        self.assertEqual(Agendamento.objects.count(), 0)

    def test_ca08_recusa_quando_duracao_nao_cabe_antes_do_proximo(self):
        criar_agendamento(self.barbeiro, [self.corte], h(15), self.cliente)
        # 14h30 + 40 min = 15h10, invade o agendamento das 15h.
        with self.assertRaises(HorarioIndisponivel) as ctx:
            criar_agendamento(self.barbeiro, [self.sobrancelha], h(14, 30), self.cliente)
        self.assertEqual(ctx.exception.motivo, "tempo_insuficiente")
        self.assertEqual(Agendamento.objects.count(), 1)

    # Demais motivos da recusa (E2, E3, E4).

    def test_motivo_ocupado_quando_comeca_dentro_de_outro_agendamento(self):
        criar_agendamento(self.barbeiro, [self.sobrancelha], h(14), self.cliente)
        with self.assertRaises(HorarioIndisponivel) as ctx:
            criar_agendamento(self.barbeiro, [self.corte], h(14, 15), self.cliente)
        self.assertEqual(ctx.exception.motivo, "ocupado")
        self.assertEqual(Agendamento.objects.count(), 1)

    def test_motivo_fora_do_horario_dia_sem_funcionamento(self):
        domingo = h(14, dia=13)
        with self.assertRaises(HorarioIndisponivel) as ctx:
            criar_agendamento(self.barbeiro, [self.corte], domingo, self.cliente)
        self.assertEqual(ctx.exception.motivo, "fora_do_horario")

    def test_motivo_fora_do_horario_em_bloqueio(self):
        Bloqueio.objects.create(barbeiro=self.barbeiro, inicio=h(12), fim=h(13))
        with self.assertRaises(HorarioIndisponivel) as ctx:
            criar_agendamento(self.barbeiro, [self.corte], h(11, 45), self.cliente)
        self.assertEqual(ctx.exception.motivo, "fora_do_horario")

    def test_encaixa_colado_no_agendamento_vizinho(self):
        criar_agendamento(self.barbeiro, [self.corte], h(14), self.cliente)
        # Termina às 14h30: libera as 14h30 (intervalo [inicio, fim)).
        ag = criar_agendamento(self.barbeiro, [self.corte], h(14, 30), self.cliente)
        self.assertEqual(ag.inicio, h(14, 30))

    def test_agendamento_cancelado_nao_ocupa_a_agenda(self):
        ag = criar_agendamento(self.barbeiro, [self.corte], h(14), self.cliente)
        Agendamento.objects.filter(pk=ag.pk).update(status=Agendamento.Status.CANCELADO)
        novo = criar_agendamento(self.barbeiro, [self.corte], h(14), self.cliente)
        self.assertEqual(novo.inicio, h(14))

    def test_recusa_nao_grava_nada(self):
        with self.assertRaises(HorarioIndisponivel):
            criar_agendamento(self.barbeiro, [self.corte], h(20), self.cliente)
        self.assertEqual(Agendamento.objects.count(), 0)
        self.assertEqual(Cliente.objects.count(), 1)  # o perfil da sessão segue intacto

    def test_sem_servico_ou_servico_inativo_nao_grava(self):
        with self.assertRaises(ServicoInvalido):
            criar_agendamento(self.barbeiro, [], h(14), self.cliente)
        self.corte.ativo = False
        self.corte.save()
        with self.assertRaises(ServicoInvalido):
            criar_agendamento(self.barbeiro, [self.corte], h(14), self.cliente)
        self.assertEqual(Agendamento.objects.count(), 0)

    def test_perfil_sem_telefone_nao_agenda_e_aponta_o_campo(self):
        """CA05: nada é gravado e o campo é apontado (o telefone vem do perfil)."""
        self.cliente.telefone = " "
        with self.assertRaises(PerfilIncompleto) as ctx:
            criar_agendamento(self.barbeiro, [self.corte], h(14), self.cliente)
        self.assertEqual(ctx.exception.campos, ["telefone"])
        self.assertEqual(Agendamento.objects.count(), 0)


class ReservasSimultaneasTests(TransactionTestCase):
    """TransactionTestCase: TestCase envolve tudo numa transação e esconderia a corrida."""

    def setUp(self):
        montar_cenario(self)

    def test_ca06_reservas_simultaneas(self):
        barreira = threading.Barrier(2)
        resultados = []

        clientes = {"Ana": novo_cliente("Ana"), "Bia": novo_cliente("Bia")}

        def reservar(nome):
            try:
                barreira.wait(timeout=10)
                ag = criar_agendamento(self.barbeiro, [self.corte], h(14), clientes[nome])
                resultados.append(("ok", ag.pk))
            except HorarioIndisponivel as e:
                resultados.append(("recusado", e.motivo))
            except Exception as e:  # noqa: BLE001 - qualquer outra falha reprova o teste
                resultados.append(("erro", repr(e)))
            finally:
                connection.close()

        threads = [threading.Thread(target=reservar, args=(n,)) for n in ("Ana", "Bia")]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=30)
            self.assertFalse(t.is_alive(), "thread não terminou")

        self.assertEqual(len(resultados), 2, resultados)
        self.assertEqual(sorted(r[0] for r in resultados), ["ok", "recusado"], resultados)
        # O perdedor recebe "horário acabou de ser ocupado" (E2).
        self.assertIn(("recusado", "ocupado"), resultados)
        self.assertEqual(Agendamento.objects.count(), 1)
