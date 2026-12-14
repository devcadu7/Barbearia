from datetime import datetime, timedelta, timezone as dt_timezone
from decimal import Decimal

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase

from agenda.models import Barbeiro
from agendamentos.models import Agendamento, Cliente
from catalogo.models import Servico


class AgendamentoModelTests(TestCase):
    """Invariantes do model. Gravação de verdade passa por services.py (fora desta tarefa)."""

    @classmethod
    def setUpTestData(cls):
        user = get_user_model().objects.create_user("barbeiro", password="x")
        cls.barbeiro = Barbeiro.objects.create(usuario=user, nome="Zé")
        cls.cliente = Cliente.objects.create(
            usuario=get_user_model().objects.create_user("joao", password="x"),
            nome="João",
            telefone="11999999999",
        )
        cls.servico = Servico.objects.create(
            nome="Corte", preco=Decimal("40.00"), duracao_padrao_min=30
        )

    def _agendamento(self, **kw):
        dados = dict(
            cliente=self.cliente,
            barbeiro=self.barbeiro,
            inicio=datetime(2026, 12, 20, 14, 0, tzinfo=dt_timezone.utc),
            duracao_min=50,
        )
        dados.update(kw)
        return Agendamento.objects.create(**dados)

    def test_fim_e_inicio_mais_duracao(self):
        ag = self._agendamento()
        self.assertEqual(ag.fim, ag.inicio + timedelta(minutes=50))

    def test_fim_ignora_valor_informado(self):
        ag = self._agendamento(fim=datetime(2030, 1, 1, tzinfo=dt_timezone.utc))
        self.assertEqual(ag.fim, ag.inicio + timedelta(minutes=50))

    def test_fim_recalculado_ao_mudar_duracao(self):
        ag = self._agendamento()
        ag.duracao_min = 80
        ag.save()
        ag.refresh_from_db()
        self.assertEqual(ag.fim, ag.inicio + timedelta(minutes=80))

    def test_fim_recalculado_com_update_fields(self):
        ag = self._agendamento()
        ag.duracao_min = 80
        ag.save(update_fields=["duracao_min"])
        ag.refresh_from_db()
        self.assertEqual(ag.fim, ag.inicio + timedelta(minutes=80))

    def test_status_inicial_e_confirmado(self):
        self.assertEqual(self._agendamento().status, "confirmado")

    def test_opcoes_de_status(self):
        # TODO(duvida-2) e TODO(duvida-8): suposições validadas pelo estagiário.
        self.assertEqual(
            [v for v, _ in Agendamento.Status.choices],
            ["confirmado", "cancelado", "concluido", "nao_compareceu"],
        )

    def test_rn8_duracao_do_agendamento_independe_do_servico(self):
        ag = self._agendamento(duracao_min=40)
        ag.servicos.add(self.servico)
        self.servico.duracao_padrao_min = 50
        self.servico.save()
        ag.refresh_from_db()
        self.assertEqual(ag.duracao_min, 40)


class AgendamentoAdminTests(TestCase):
    def test_admin_agendamento_somente_leitura(self):
        user = get_user_model().objects.create_superuser("root", password="x")
        request = RequestFactory().get("/admin/")
        request.user = user
        model_admin = admin.site._registry[Agendamento]
        self.assertFalse(model_admin.has_add_permission(request))
        self.assertFalse(model_admin.has_change_permission(request))
        self.assertFalse(model_admin.has_delete_permission(request))
        self.assertTrue(model_admin.has_view_permission(request))
