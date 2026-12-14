"""Testes do comando `popular_demo` (dados de demonstração, só com DEBUG=True).

"Agora" fixo em domingo 2026-12-13 12h (ver fixar_agora).
"""

from datetime import time, timedelta
from io import StringIO

from django.contrib.auth import authenticate
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from agenda.models import Barbeiro, Bloqueio, Funcionamento
from agendamentos.models import Agendamento, Cliente
from agendamentos.tests.test_services import fixar_agora
from catalogo.models import Servico


def rodar():
    saida = StringIO()
    call_command("popular_demo", stdout=saida)
    return saida.getvalue()


class PopularDemoTests(TestCase):
    def setUp(self):
        fixar_agora(self)

    def test_recusa_sem_debug(self):
        with override_settings(DEBUG=False):
            with self.assertRaises(CommandError):
                rodar()
        self.assertEqual(Barbeiro.objects.count(), 0)
        self.assertEqual(Servico.objects.count(), 0)
        self.assertEqual(Agendamento.objects.count(), 0)

    @override_settings(DEBUG=True)
    def test_cria_barbeiro_que_consegue_logar(self):
        rodar()
        user = authenticate(username="barbeiro", password="barbeiro123")
        self.assertIsNotNone(user)
        self.assertTrue(Barbeiro.objects.filter(usuario=user).exists())

    @override_settings(DEBUG=True)
    def test_cria_cliente_demo_com_senha_curta_que_consegue_logar(self):
        rodar()
        user = authenticate(username="cliente123", password="123")
        self.assertIsNotNone(user)
        self.assertTrue(Cliente.objects.filter(usuario=user).exists())
        self.assertFalse(Barbeiro.objects.filter(usuario=user).exists())

    @override_settings(DEBUG=True)
    def test_senha_do_demo_nao_passa_nos_validadores_que_seguem_ligados(self):
        from django.contrib.auth.password_validation import validate_password
        from django.core.exceptions import ValidationError

        with self.assertRaises(ValidationError):
            validate_password("123")  # os validadores não foram desligados

    @override_settings(DEBUG=True)
    def test_clientes_ficticios_nao_tem_senha_utilizavel(self):
        rodar()
        ficticios = Cliente.objects.exclude(usuario__username="cliente123")
        self.assertGreater(ficticios.count(), 0)
        for c in ficticios:
            self.assertFalse(c.usuario.has_usable_password())

    @override_settings(DEBUG=True)
    def test_funcionamento_segunda_a_sabado_9h_as_18h(self):
        rodar()
        dias = {f.dia_semana: (f.abre, f.fecha) for f in Funcionamento.objects.all()}
        self.assertEqual(sorted(dias), [0, 1, 2, 3, 4, 5])  # domingo (6) fechado
        self.assertTrue(all(v == (time(9), time(18)) for v in dias.values()))

    @override_settings(DEBUG=True)
    def test_quatro_servicos_com_duracoes(self):
        rodar()
        duracoes = {s.nome: s.duracao_padrao_min for s in Servico.objects.all()}
        self.assertEqual(len(duracoes), 4)
        self.assertEqual(duracoes["Corte"], 30)
        self.assertEqual(duracoes["Barba"], 20)
        self.assertEqual(duracoes["Hidratação"], 45)
        self.assertIn("Corte + Barba", duracoes)  # combo = soma, sem desconto (duvida-5)
        self.assertEqual(duracoes["Corte + Barba"], 50)
        self.assertTrue(all(s.ativo for s in Servico.objects.all()))

    @override_settings(DEBUG=True)
    def test_oito_agendamentos_confirmados_nos_proximos_7_dias_e_um_bloqueio(self):
        rodar()
        agora = timezone.now()
        futuros = Agendamento.objects.filter(inicio__gt=agora)
        self.assertEqual(futuros.count(), 8)
        for a in futuros:
            self.assertEqual(a.status, Agendamento.Status.CONFIRMADO)
            self.assertLessEqual(a.inicio, agora + timedelta(days=7))
            self.assertGreater(a.servicos.count(), 0)
        self.assertEqual(Bloqueio.objects.count(), 1)

    @override_settings(DEBUG=True)
    def test_agendamentos_nao_se_sobrepoem_nem_tocam_o_bloqueio(self):
        rodar()
        bloqueio = Bloqueio.objects.get()
        ativos = list(Agendamento.objects.order_by("inicio"))
        for a in ativos:
            self.assertFalse(a.inicio < bloqueio.fim and a.fim > bloqueio.inicio)
        for anterior, seguinte in zip(ativos, ativos[1:]):
            self.assertLessEqual(anterior.fim, seguinte.inicio)

    @override_settings(DEBUG=True)
    def test_um_agendamento_confirmado_ja_iniciado_para_demonstrar_ca23(self):
        rodar()
        passados = Agendamento.objects.filter(inicio__lt=timezone.now())
        self.assertEqual(passados.count(), 1)
        self.assertEqual(passados.get().status, Agendamento.Status.CONFIRMADO)

    @override_settings(DEBUG=True)
    def test_rodar_de_novo_nao_duplica(self):
        rodar()
        contagens = lambda: (
            Barbeiro.objects.count(),
            Cliente.objects.count(),
            Servico.objects.count(),
            Funcionamento.objects.count(),
            Bloqueio.objects.count(),
            Agendamento.objects.count(),
        )
        antes = contagens()
        rodar()
        self.assertEqual(contagens(), antes)
