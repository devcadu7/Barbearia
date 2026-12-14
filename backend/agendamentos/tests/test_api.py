"""Testes da API do cliente (UC01, UC02, UC04).

Horários em America/Sao_Paulo. 2026-12-14 é segunda-feira (9h às 18h, ver montar_cenario).
"""

from datetime import timedelta

from django.test import TestCase
from rest_framework.test import APIClient

from agendamentos.models import Agendamento, Cliente
from agendamentos.services import criar_agendamento
from agendamentos.tests.test_services import CLIENTE, fixar_agora, h, montar_cenario
from agenda.models import Bloqueio
from catalogo.models import Servico


def iso(dt):
    return dt.isoformat()


class ApiBase(TestCase):
    def setUp(self):
        montar_cenario(self)
        self.api = APIClient()

    def post(self, **extra):
        corpo = {
            "servicos": [self.corte.pk],
            "inicio": iso(h(14)),
            "nome": "João",
            "telefone": "11999999999",
        }
        corpo.update(extra)
        return self.api.post("/api/agendamentos/", corpo, format="json")


class CatalogoApiTests(ApiBase):
    def test_ca01_lista_so_servicos_ativos_com_nome_descricao_e_preco(self):
        self.corte.descricao = "Corte na tesoura"
        self.corte.save()
        self.sobrancelha.ativo = False
        self.sobrancelha.save()

        resp = self.api.get("/api/servicos/")

        self.assertEqual(resp.status_code, 200)
        nomes = {s["nome"] for s in resp.json()}
        self.assertEqual(nomes, {"Barba", "Corte", "Hidratação"})
        corte = next(s for s in resp.json() if s["nome"] == "Corte")
        self.assertEqual(corte["descricao"], "Corte na tesoura")
        self.assertEqual(corte["preco"], "40.00")
        self.assertEqual(corte["duracao_padrao_min"], 30)
        self.assertIn("id", corte)


class DisponibilidadeApiTests(ApiBase):
    def test_disponibilidade_lista_horarios_livres_do_dia(self):
        criar_agendamento(self.barbeiro, [self.corte], h(14), CLIENTE)

        resp = self.api.get(
            "/api/disponibilidade/", {"data": "2026-12-14", "servicos": str(self.corte.pk)}
        )

        self.assertEqual(resp.status_code, 200)
        corpo = resp.json()
        self.assertEqual(corpo["duracao_min"], 30)
        horarios = corpo["horarios"]
        self.assertIn(iso(h(9)), horarios)
        self.assertIn(iso(h(13, 30)), horarios)
        self.assertNotIn(iso(h(14)), horarios)
        self.assertNotIn(iso(h(14, 15)), horarios)
        self.assertIn(iso(h(14, 30)), horarios)

    def test_disponibilidade_nao_oferece_horarios_passados(self):
        fixar_agora(self, h(14, 0))
        resp = self.api.get(
            "/api/disponibilidade/", {"data": "2026-12-14", "servicos": str(self.corte.pk)}
        )
        horarios = resp.json()["horarios"]
        self.assertNotIn(iso(h(9)), horarios)
        self.assertNotIn(iso(h(13, 45)), horarios)
        self.assertNotIn(iso(h(14)), horarios)  # inicio == agora também é passado
        self.assertIn(iso(h(14, 15)), horarios)

    def test_disponibilidade_dia_inteiro_no_passado_devolve_lista_vazia(self):
        fixar_agora(self, h(10, 0, dia=15))
        resp = self.api.get(
            "/api/disponibilidade/", {"data": "2026-12-14", "servicos": str(self.corte.pk)}
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["horarios"], [])

    def test_disponibilidade_soma_duracao_de_varios_servicos(self):
        ids = f"{self.corte.pk},{self.barba.pk}"
        resp = self.api.get("/api/disponibilidade/", {"data": "2026-12-14", "servicos": ids})
        self.assertEqual(resp.json()["duracao_min"], 50)

    def test_disponibilidade_dia_fechado_devolve_lista_vazia(self):
        resp = self.api.get(
            "/api/disponibilidade/", {"data": "2026-12-15", "servicos": str(self.corte.pk)}
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["horarios"], [])

    def test_disponibilidade_parametros_invalidos_devolvem_400_por_campo(self):
        resp = self.api.get("/api/disponibilidade/", {"data": "ontem", "servicos": "abc"})
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(set(resp.json()), {"data", "servicos"})

    def test_disponibilidade_servico_inativo_devolve_400(self):
        self.corte.ativo = False
        self.corte.save()
        resp = self.api.get(
            "/api/disponibilidade/", {"data": "2026-12-14", "servicos": str(self.corte.pk)}
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn("servicos", resp.json())


class CriarAgendamentoApiTests(ApiBase):
    def test_post_valido_devolve_201_com_o_agendamento(self):
        resp = self.post()

        self.assertEqual(resp.status_code, 201)
        corpo = resp.json()
        self.assertTrue(corpo["codigo"])
        self.assertEqual(corpo["status"], "confirmado")
        self.assertEqual(corpo["duracao_min"], 30)
        self.assertEqual([s["nome"] for s in corpo["servicos"]], ["Corte"])
        ag = Agendamento.objects.get()
        self.assertEqual(ag.codigo, corpo["codigo"])
        self.assertEqual(ag.cliente.telefone, "11999999999")

    def test_ca05_sem_telefone_nao_grava_e_aponta_o_campo(self):
        resp = self.post(telefone="")

        self.assertEqual(resp.status_code, 400)
        self.assertEqual(set(resp.json()), {"telefone"})
        self.assertEqual(Agendamento.objects.count(), 0)
        self.assertEqual(Cliente.objects.count(), 0)

    def test_ca05_telefone_ausente_nao_grava_e_aponta_o_campo(self):
        corpo = {"servicos": [self.corte.pk], "inicio": iso(h(14)), "nome": "João"}
        resp = self.api.post("/api/agendamentos/", corpo, format="json")

        self.assertEqual(resp.status_code, 400)
        self.assertIn("telefone", resp.json())
        self.assertEqual(Agendamento.objects.count(), 0)

    def test_ca05_sem_servico_nao_grava_e_aponta_o_campo(self):
        resp = self.post(servicos=[])

        self.assertEqual(resp.status_code, 400)
        self.assertEqual(set(resp.json()), {"servicos"})
        self.assertEqual(Agendamento.objects.count(), 0)
        self.assertEqual(Cliente.objects.count(), 0)

    def test_ca05_servico_inativo_ou_inexistente_aponta_servicos(self):
        self.corte.ativo = False
        self.corte.save()
        for ids in ([self.corte.pk], [9999]):
            resp = self.post(servicos=ids)
            self.assertEqual(resp.status_code, 400)
            self.assertIn("servicos", resp.json())
        self.assertEqual(Agendamento.objects.count(), 0)

    def test_ca05_varios_campos_faltando_apontam_todos(self):
        resp = self.api.post("/api/agendamentos/", {}, format="json")
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(set(resp.json()), {"servicos", "inicio", "nome", "telefone"})

    def test_ca24_409_no_passado(self):
        fixar_agora(self, h(14, 0))
        resp = self.post(inicio=iso(h(13, 45)))
        self.assertEqual(resp.status_code, 409)
        self.assertEqual(resp.json(), {"motivo": "no_passado"})
        self.assertEqual(Agendamento.objects.count(), 0)

    def test_409_no_passado_tem_precedencia_sobre_fora_do_horario(self):
        # 8h já passou e também está fora do expediente: o motivo é no_passado.
        fixar_agora(self, h(10, 0))
        resp = self.post(inicio=iso(h(8)))
        self.assertEqual(resp.json(), {"motivo": "no_passado"})

    def test_409_fora_do_horario(self):
        # E3: 17h40 + 30 min passa das 18h.
        resp = self.post(inicio=iso(h(17, 40)))
        self.assertEqual(resp.status_code, 409)
        self.assertEqual(resp.json(), {"motivo": "fora_do_horario"})
        self.assertEqual(Agendamento.objects.count(), 0)

    def test_409_fora_do_horario_em_bloqueio(self):
        Bloqueio.objects.create(barbeiro=self.barbeiro, inicio=h(12), fim=h(13))
        resp = self.post(inicio=iso(h(12)))
        self.assertEqual(resp.status_code, 409)
        self.assertEqual(resp.json(), {"motivo": "fora_do_horario"})

    def test_409_fora_da_grade(self):
        resp = self.post(inicio=iso(h(14, 7)))
        self.assertEqual(resp.status_code, 409)
        self.assertEqual(resp.json(), {"motivo": "fora_da_grade"})
        self.assertEqual(Agendamento.objects.count(), 0)

    def test_409_ocupado(self):
        # E2: horário já tomado por outro agendamento.
        criar_agendamento(self.barbeiro, [self.corte], h(14), CLIENTE)
        resp = self.post(inicio=iso(h(14)))
        self.assertEqual(resp.status_code, 409)
        self.assertEqual(resp.json(), {"motivo": "ocupado"})
        self.assertEqual(Agendamento.objects.count(), 1)

    def test_409_tempo_insuficiente(self):
        # E4: começa livre, mas a duração invade o agendamento das 15h.
        criar_agendamento(self.barbeiro, [self.corte], h(15), CLIENTE)
        resp = self.post(inicio=iso(h(14, 30)), servicos=[self.sobrancelha.pk])
        self.assertEqual(resp.status_code, 409)
        self.assertEqual(resp.json(), {"motivo": "tempo_insuficiente"})
        self.assertEqual(Agendamento.objects.count(), 1)

    def test_view_nao_grava_direto_usa_o_servico(self):
        # Garante que a gravação passa por services.criar_agendamento.
        from unittest import mock

        with mock.patch("agendamentos.views.criar_agendamento") as criar:
            criar.side_effect = lambda *a, **k: criar_agendamento(*a, **k)
            self.assertEqual(self.post().status_code, 201)
        criar.assert_called_once()
