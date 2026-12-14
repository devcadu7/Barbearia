"""Testes da API do barbeiro (UC07 a UC12), com sessão do Django e CSRF.

Horários em America/Sao_Paulo. 2026-12-14 é segunda-feira; "agora" fixo em 2026-12-13 12h.
"""

from datetime import time, timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from agenda.models import Bloqueio, Funcionamento
from agendamentos.models import Agendamento
from agendamentos.services import criar_agendamento
from agendamentos.tests.test_services import fixar_agora, h, montar_cenario
from catalogo.models import Servico

TOKEN_CSRF = "a" * 32


def iso(dt):
    return dt.isoformat()


class BarbeiroBase(TestCase):
    def setUp(self):
        montar_cenario(self)
        self.api = APIClient()
        self.api.force_login(self.barbeiro.usuario)

    def agendar(self, inicio, servicos=None):
        return criar_agendamento(
            self.barbeiro, servicos or [self.corte], inicio, self.cliente
        )


class CA20AutenticacaoTests(BarbeiroBase):
    """CA20 (RNF04): sem login, a área do barbeiro responde 401 (o front redireciona ao login)."""

    ROTAS = [
        ("get", "/api/agenda/?inicio=2026-12-14&fim=2026-12-15"),
        ("post", "/api/servicos/"),
        ("get", "/api/funcionamento/"),
        ("post", "/api/funcionamento/"),
        ("get", "/api/bloqueios/"),
        ("post", "/api/bloqueios/"),
        ("patch", "/api/agendamentos/1/"),
    ]

    def test_ca20_nao_autenticado_recebe_401_em_todas_as_rotas_do_barbeiro(self):
        anonimo = APIClient()
        for metodo, rota in self.ROTAS:
            with self.subTest(metodo=metodo, rota=rota):
                resp = getattr(anonimo, metodo)(rota, {}, format="json")
                self.assertEqual(resp.status_code, 401)

    def test_ca20_autenticado_sem_perfil_de_barbeiro_recebe_403(self):
        intruso = get_user_model().objects.create_user("intruso", password="x")
        api = APIClient()
        api.force_login(intruso)
        self.assertEqual(api.get("/api/agenda/?inicio=2026-12-14&fim=2026-12-15").status_code, 403)
        self.assertEqual(api.get("/api/bloqueios/").status_code, 403)

    def test_ca20_escrita_com_sessao_exige_csrf(self):
        api = APIClient(enforce_csrf_checks=True)
        api.force_login(self.barbeiro.usuario)
        corpo = {"nome": "Pezinho", "preco": "10.00", "duracao_padrao_min": 10}

        sem_token = api.post("/api/servicos/", corpo, format="json")
        self.assertEqual(sem_token.status_code, 403)
        self.assertFalse(Servico.objects.filter(nome="Pezinho").exists())

        api.cookies[settings.CSRF_COOKIE_NAME] = TOKEN_CSRF
        com_token = api.post(
            "/api/servicos/", corpo, format="json", HTTP_X_CSRFTOKEN=TOKEN_CSRF
        )
        self.assertEqual(com_token.status_code, 201)

    def test_basic_auth_nao_e_aceita(self):
        # Credencial em cabeçalho dispensaria o CSRF; só a sessão vale.
        import base64

        cred = base64.b64encode(b"barbeiro:x").decode()
        resp = APIClient().get(
            "/api/bloqueios/", HTTP_AUTHORIZATION=f"Basic {cred}"
        )
        self.assertEqual(resp.status_code, 401)


class CA12AgendaTests(BarbeiroBase):
    """CA12 (UC07): a visão da semana traz todos os agendamentos, com horário, cliente, serviço e duração."""

    def setUp(self):
        super().setUp()
        for dia in (1, 2):  # terça e quarta
            Funcionamento.objects.create(
                barbeiro=self.barbeiro, dia_semana=dia, abre=time(9), fecha=time(18)
            )

    def test_ca12_semana_lista_todos_com_horario_cliente_servico_e_duracao(self):
        a1 = self.agendar(h(10), [self.corte, self.barba])  # 50 min
        a2 = self.agendar(h(15, dia=16), [self.hidratacao])  # quarta
        fora = self.agendar(h(10, dia=21))  # semana seguinte

        resp = self.api.get(
            "/api/agenda/", {"inicio": "2026-12-14", "fim": "2026-12-21"}
        )

        self.assertEqual(resp.status_code, 200)
        dados = resp.json()
        self.assertEqual([d["id"] for d in dados], [a1.pk, a2.pk])
        self.assertNotIn(fora.pk, [d["id"] for d in dados])

        primeiro = dados[0]
        self.assertEqual(primeiro["cliente"], {"nome": "João", "telefone": "11999999999"})
        self.assertEqual(
            sorted(s["nome"] for s in primeiro["servicos"]), ["Barba", "Corte"]
        )
        self.assertEqual(primeiro["duracao_min"], 50)
        self.assertEqual(primeiro["status"], "confirmado")
        self.assertTrue(primeiro["inicio"].startswith("2026-12-14T10:00"))
        self.assertTrue(primeiro["fim"].startswith("2026-12-14T10:50"))
        # O código é segredo do cliente (dúvida 7): não vai para a agenda.
        self.assertNotIn("codigo", primeiro)

    def test_agenda_inclui_cancelados_com_o_status(self):
        a = self.agendar(h(10))
        Agendamento.objects.filter(pk=a.pk).update(status="cancelado")
        resp = self.api.get("/api/agenda/", {"inicio": "2026-12-14", "fim": "2026-12-15"})
        self.assertEqual([d["status"] for d in resp.json()], ["cancelado"])

    def test_agenda_intervalo_e_aberto_no_fim(self):
        self.agendar(h(10, dia=15))  # terça, às 10h
        resp = self.api.get("/api/agenda/", {"inicio": "2026-12-14", "fim": "2026-12-15"})
        self.assertEqual(resp.json(), [])

    def test_agenda_exige_inicio_e_fim_validos(self):
        self.assertEqual(self.api.get("/api/agenda/").status_code, 400)
        resp = self.api.get("/api/agenda/", {"inicio": "2026-12-15", "fim": "2026-12-14"})
        self.assertEqual(resp.status_code, 400)

    def test_agenda_so_mostra_agendamentos_do_proprio_barbeiro(self):
        outro_user = get_user_model().objects.create_user("outro", password="x")
        from agenda.models import Barbeiro

        outro = Barbeiro.objects.create(usuario=outro_user, nome="Outro")
        Funcionamento.objects.create(
            barbeiro=outro, dia_semana=0, abre=time(9), fecha=time(18)
        )
        criar_agendamento(outro, [self.corte], h(10), self.cliente)
        resp = self.api.get("/api/agenda/", {"inicio": "2026-12-14", "fim": "2026-12-15"})
        self.assertEqual(resp.json(), [])


class ServicoCrudTests(BarbeiroBase):
    def test_ca13_mudar_duracao_padrao_nao_altera_agendamento_existente(self):
        """CA13 (UC08, RN8): o agendamento de 40 min continua com 40 min."""
        agendamento = self.agendar(h(14), [self.sobrancelha])  # 40 min
        self.assertEqual(agendamento.duracao_min, 40)

        resp = self.api.patch(
            f"/api/servicos/{self.sobrancelha.pk}/",
            {"duracao_padrao_min": 50},
            format="json",
        )

        self.assertEqual(resp.status_code, 200)
        self.sobrancelha.refresh_from_db()
        self.assertEqual(self.sobrancelha.duracao_padrao_min, 50)
        agendamento.refresh_from_db()
        self.assertEqual(agendamento.duracao_min, 40)
        self.assertEqual(agendamento.fim, h(14, 40))

    def test_ca14_sem_preco_ou_duracao_nao_grava(self):
        for corpo in (
            {"nome": "X", "duracao_padrao_min": 10},
            {"nome": "X", "preco": "10.00"},
            {"nome": "X", "preco": "10.00", "duracao_padrao_min": 0},
        ):
            with self.subTest(corpo=corpo):
                resp = self.api.post("/api/servicos/", corpo, format="json")
                self.assertEqual(resp.status_code, 400)
        self.assertFalse(Servico.objects.filter(nome="X").exists())

    def test_cria_servico(self):
        resp = self.api.post(
            "/api/servicos/",
            {"nome": "Pezinho", "descricao": "Acabamento", "preco": "10.00", "duracao_padrao_min": 10},
            format="json",
        )
        self.assertEqual(resp.status_code, 201)
        servico = Servico.objects.get(nome="Pezinho")
        self.assertTrue(servico.ativo)
        self.assertEqual(servico.preco, Decimal("10.00"))

    def test_delete_desativa_em_vez_de_apagar(self):
        """Dúvida 10: o agendamento futuro continua valendo e o serviço some só das novas reservas."""
        agendamento = self.agendar(h(14))
        resp = self.api.delete(f"/api/servicos/{self.corte.pk}/")
        self.assertEqual(resp.status_code, 204)
        self.corte.refresh_from_db()
        self.assertFalse(self.corte.ativo)
        agendamento.refresh_from_db()
        self.assertEqual(list(agendamento.servicos.all()), [self.corte])
        publico = APIClient().get("/api/servicos/").json()
        self.assertNotIn("Corte", [s["nome"] for s in publico])

    def test_lista_publica_continua_so_com_ativos_mesmo_para_o_barbeiro(self):
        self.sobrancelha.ativo = False
        self.sobrancelha.save()
        nomes = [s["nome"] for s in self.api.get("/api/servicos/").json()]
        self.assertNotIn("Sobrancelha", nomes)

    def test_barbeiro_lista_inativos_com_incluir_inativos(self):
        self.sobrancelha.ativo = False
        self.sobrancelha.save()
        resp = self.api.get("/api/servicos/", {"incluir_inativos": "true"})
        por_nome = {s["nome"]: s for s in resp.json()}
        self.assertFalse(por_nome["Sobrancelha"]["ativo"])

    def test_anonimo_nao_ve_inativos_nem_o_campo_ativo(self):
        self.sobrancelha.ativo = False
        self.sobrancelha.save()
        resp = APIClient().get("/api/servicos/", {"incluir_inativos": "true"})
        self.assertEqual(resp.status_code, 200)
        self.assertNotIn("Sobrancelha", [s["nome"] for s in resp.json()])
        self.assertNotIn("ativo", resp.json()[0])

    def test_reativa_servico(self):
        self.sobrancelha.ativo = False
        self.sobrancelha.save()
        resp = self.api.patch(
            f"/api/servicos/{self.sobrancelha.pk}/", {"ativo": True}, format="json"
        )
        self.assertEqual(resp.status_code, 200)
        self.sobrancelha.refresh_from_db()
        self.assertTrue(self.sobrancelha.ativo)


class FuncionamentoCrudTests(BarbeiroBase):
    def test_cria_lista_edita_e_remove_dia(self):
        resp = self.api.post(
            "/api/funcionamento/",
            {"dia_semana": 1, "abre": "08:00", "fecha": "17:00"},
            format="json",
        )
        self.assertEqual(resp.status_code, 201)
        pk = resp.json()["id"]
        funcionamento = Funcionamento.objects.get(pk=pk)
        self.assertEqual(funcionamento.barbeiro, self.barbeiro)

        dias = [d["dia_semana"] for d in self.api.get("/api/funcionamento/").json()]
        self.assertEqual(dias, [0, 1])

        resp = self.api.patch(f"/api/funcionamento/{pk}/", {"fecha": "18:00"}, format="json")
        self.assertEqual(resp.status_code, 200)
        funcionamento.refresh_from_db()
        self.assertEqual(funcionamento.fecha, time(18))

        self.assertEqual(self.api.delete(f"/api/funcionamento/{pk}/").status_code, 204)
        self.assertFalse(Funcionamento.objects.filter(pk=pk).exists())

    def test_dia_repetido_e_recusado(self):
        resp = self.api.post(
            "/api/funcionamento/",
            {"dia_semana": 0, "abre": "08:00", "fecha": "17:00"},
            format="json",
        )
        self.assertEqual(resp.status_code, 400)

    def test_abre_depois_de_fechar_e_recusado(self):
        resp = self.api.post(
            "/api/funcionamento/",
            {"dia_semana": 2, "abre": "18:00", "fecha": "09:00"},
            format="json",
        )
        self.assertEqual(resp.status_code, 400)

    def test_ca15_dia_removido_fica_sem_horarios(self):
        domingo = Funcionamento.objects.create(
            barbeiro=self.barbeiro, dia_semana=6, abre=time(9), fecha=time(12)
        )
        self.api.delete(f"/api/funcionamento/{domingo.pk}/")
        resp = APIClient().get(
            "/api/disponibilidade/", {"data": "2026-12-20", "servicos": str(self.corte.pk)}
        )
        self.assertEqual(resp.json()["horarios"], [])


class BloqueioTests(BarbeiroBase):
    def corpo(self, inicio, fim, motivo="Almoço"):
        return {"inicio": iso(inicio), "fim": iso(fim), "motivo": motivo}

    def test_ca16_periodo_sem_agendamentos_e_bloqueado_e_some_da_consulta_do_cliente(self):
        consulta = {"data": "2026-12-14", "servicos": str(self.corte.pk)}
        antes = APIClient().get("/api/disponibilidade/", consulta).json()["horarios"]
        self.assertTrue(any(x.startswith("2026-12-14T12:00") for x in antes))

        resp = self.api.post("/api/bloqueios/", self.corpo(h(12), h(13)), format="json")

        self.assertEqual(resp.status_code, 201)
        self.assertEqual(Bloqueio.objects.count(), 1)
        self.assertEqual(Bloqueio.objects.get().barbeiro, self.barbeiro)
        depois = APIClient().get("/api/disponibilidade/", consulta).json()["horarios"]
        horas = [x[11:16] for x in depois]
        for oculto in ("11:45", "12:00", "12:30", "12:45"):
            self.assertNotIn(oculto, horas)
        self.assertIn("11:30", horas)  # corte de 30 min termina às 12h
        self.assertIn("13:00", horas)

    def test_ca17_bloqueio_sobre_agendamento_e_recusado_com_409_e_lista_os_conflitos(self):
        """TODO(duvida-6): suposição validada pelo estagiário; nada é cancelado automaticamente."""
        a1 = self.agendar(h(12, 15))
        a2 = self.agendar(h(12, 45))
        self.agendar(h(15))  # fora do bloqueio

        resp = self.api.post("/api/bloqueios/", self.corpo(h(12), h(13)), format="json")

        self.assertEqual(resp.status_code, 409)
        corpo = resp.json()
        self.assertEqual(corpo["motivo"], "conflito_com_agendamentos")
        self.assertEqual([c["id"] for c in corpo["conflitos"]], [a1.pk, a2.pk])
        self.assertEqual(corpo["conflitos"][0]["cliente"], "João")
        self.assertIn("detail", corpo)
        self.assertEqual(Bloqueio.objects.count(), 0)
        a1.refresh_from_db()
        a2.refresh_from_db()
        self.assertEqual(a1.status, "confirmado")
        self.assertEqual(a2.status, "confirmado")

    def test_ca17_conflitos_saem_no_fuso_da_barbearia(self):
        """RNF05: o front exibe a hora do próprio texto ISO, então ela não pode vir em UTC."""
        self.agendar(h(12, 15))
        resp = self.api.post("/api/bloqueios/", self.corpo(h(12), h(13)), format="json")
        conflito = resp.json()["conflitos"][0]
        self.assertEqual(conflito["inicio"], "2026-12-14T12:15:00-03:00")
        self.assertEqual(conflito["fim"], "2026-12-14T12:45:00-03:00")

    def test_ca17_agendamento_cancelado_nao_conflita(self):
        a = self.agendar(h(12, 15))
        Agendamento.objects.filter(pk=a.pk).update(status="cancelado")
        resp = self.api.post("/api/bloqueios/", self.corpo(h(12), h(13)), format="json")
        self.assertEqual(resp.status_code, 201)

    def test_agendamento_que_termina_na_hora_do_bloqueio_nao_conflita(self):
        self.agendar(h(11, 30))  # 11h30 às 12h
        resp = self.api.post("/api/bloqueios/", self.corpo(h(12), h(13)), format="json")
        self.assertEqual(resp.status_code, 201)

    def test_bloqueio_com_fim_antes_do_inicio_e_recusado(self):
        resp = self.api.post("/api/bloqueios/", self.corpo(h(13), h(12)), format="json")
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(Bloqueio.objects.count(), 0)

    def test_edicao_do_periodo_revalida_conflito(self):
        bloqueio = Bloqueio.objects.create(
            barbeiro=self.barbeiro, inicio=h(12), fim=h(13), motivo="Almoço"
        )
        self.agendar(h(13, 15))
        resp = self.api.patch(
            f"/api/bloqueios/{bloqueio.pk}/",
            {"fim": iso(h(14))},
            format="json",
        )
        self.assertEqual(resp.status_code, 409)
        bloqueio.refresh_from_db()
        self.assertEqual(bloqueio.fim, h(13))

    def test_edita_motivo_e_remove_bloqueio(self):
        bloqueio = Bloqueio.objects.create(
            barbeiro=self.barbeiro, inicio=h(12), fim=h(13), motivo="Almoço"
        )
        resp = self.api.patch(
            f"/api/bloqueios/{bloqueio.pk}/", {"motivo": "Dentista"}, format="json"
        )
        self.assertEqual(resp.status_code, 200)
        bloqueio.refresh_from_db()
        self.assertEqual(bloqueio.motivo, "Dentista")
        self.assertEqual(self.api.delete(f"/api/bloqueios/{bloqueio.pk}/").status_code, 204)
        self.assertEqual(Bloqueio.objects.count(), 0)

    def test_nao_acessa_bloqueio_de_outro_barbeiro(self):
        from agenda.models import Barbeiro

        outro = Barbeiro.objects.create(
            usuario=get_user_model().objects.create_user("outro", password="x"), nome="Outro"
        )
        alheio = Bloqueio.objects.create(barbeiro=outro, inicio=h(12), fim=h(13))
        self.assertEqual(self.api.get(f"/api/bloqueios/{alheio.pk}/").status_code, 404)
        self.assertEqual(self.api.delete(f"/api/bloqueios/{alheio.pk}/").status_code, 404)
        self.assertEqual(self.api.get("/api/bloqueios/").json(), [])


class AjustarAgendamentoTests(BarbeiroBase):
    def patch(self, agendamento, corpo):
        return self.api.patch(f"/api/agendamentos/{agendamento.pk}/", corpo, format="json")

    def test_ca18_ajuste_que_cabe_e_gravado(self):
        """14h às 14h40, próximo às 15h30: ajustar para 60 min ocupa até 15h."""
        a = self.agendar(h(14), [self.sobrancelha])  # 40 min
        self.agendar(h(15, 30))

        resp = self.patch(a, {"duracao_min": 60})

        self.assertEqual(resp.status_code, 200)
        a.refresh_from_db()
        self.assertEqual(a.duracao_min, 60)
        self.assertEqual(a.fim, h(15))
        self.assertEqual(resp.json()["duracao_min"], 60)
        self.assertTrue(resp.json()["fim"].startswith("2026-12-14T15:00"))

    def test_ca18_ajuste_que_termina_exatamente_no_proximo_agendamento_cabe(self):
        a = self.agendar(h(14), [self.sobrancelha])
        self.agendar(h(15))
        self.assertEqual(self.patch(a, {"duracao_min": 60}).status_code, 200)

    def test_ca19_ajuste_que_colide_e_recusado_com_409_sem_mover_o_proximo(self):
        """TODO(duvida-3): suposição validada pelo estagiário; o próximo cliente não é movido."""
        a = self.agendar(h(14), [self.sobrancelha])  # 14h às 14h40
        proximo = self.agendar(h(15))

        resp = self.patch(a, {"duracao_min": 70})

        self.assertEqual(resp.status_code, 409)
        corpo = resp.json()
        self.assertEqual(corpo["motivo"], "conflito_com_agendamento")
        self.assertEqual(corpo["conflitos"][0]["id"], proximo.pk)
        self.assertIn("detail", corpo)
        a.refresh_from_db()
        proximo.refresh_from_db()
        self.assertEqual(a.duracao_min, 40)
        self.assertEqual(proximo.inicio, h(15))
        self.assertEqual(proximo.fim, h(15, 30))

    def test_ajuste_que_invade_bloqueio_e_recusado(self):
        a = self.agendar(h(14), [self.sobrancelha])
        Bloqueio.objects.create(barbeiro=self.barbeiro, inicio=h(14, 50), fim=h(16))
        resp = self.patch(a, {"duracao_min": 60})
        self.assertEqual(resp.status_code, 409)
        self.assertEqual(resp.json()["motivo"], "fora_do_horario")
        a.refresh_from_db()
        self.assertEqual(a.duracao_min, 40)

    def test_reduzir_duracao_e_permitido(self):
        a = self.agendar(h(14), [self.sobrancelha])
        self.assertEqual(self.patch(a, {"duracao_min": 15}).status_code, 200)
        a.refresh_from_db()
        self.assertEqual(a.fim, h(14, 15))

    def test_duracao_invalida_e_recusada(self):
        a = self.agendar(h(14))
        for valor in (0, -5, "abc", None):
            with self.subTest(valor=valor):
                self.assertEqual(self.patch(a, {"duracao_min": valor}).status_code, 400)
        self.assertEqual(self.patch(a, {}).status_code, 400)
        a.refresh_from_db()
        self.assertEqual(a.duracao_min, 30)

    def test_status_invalido_e_recusado(self):
        a = self.agendar(h(14))
        self.assertEqual(self.patch(a, {"status": "pendente"}).status_code, 400)

    def test_barbeiro_cancela_a_qualquer_hora_e_o_horario_volta_a_ficar_livre(self):
        """CA21: o prazo de cancelamento vale só para o cliente."""
        a = self.agendar(h(13))
        fixar_agora(self, h(12, 30))  # falta menos de 2h
        resp = self.patch(a, {"status": "cancelado"})
        self.assertEqual(resp.status_code, 200)
        a.refresh_from_db()
        self.assertEqual(a.status, "cancelado")
        fixar_agora(self, h(8))
        livres = APIClient().get(
            "/api/disponibilidade/", {"data": "2026-12-14", "servicos": str(self.corte.pk)}
        ).json()["horarios"]
        self.assertTrue(any(x.startswith("2026-12-14T13:00") for x in livres))

    def test_ca23_nao_compareceu_so_depois_do_inicio(self):
        """TODO(duvida-8): suposição validada pelo estagiário."""
        a = self.agendar(h(14))
        fixar_agora(self, h(13, 59))
        resp = self.patch(a, {"status": "nao_compareceu"})
        self.assertEqual(resp.status_code, 409)
        a.refresh_from_db()
        self.assertEqual(a.status, "confirmado")

        fixar_agora(self, h(14, 1))
        resp = self.patch(a, {"status": "nao_compareceu"})
        self.assertEqual(resp.status_code, 200)
        a.refresh_from_db()
        self.assertEqual(a.status, "nao_compareceu")

    def test_concluido_so_depois_do_inicio(self):
        """Mesma regra do CA23. TODO(duvida-8): suposição validada pelo estagiário."""
        a = self.agendar(h(14))
        fixar_agora(self, h(13, 59))
        resp = self.patch(a, {"status": "concluido"})
        self.assertEqual(resp.status_code, 409)
        self.assertEqual(resp.json()["motivo"], "concluido_antes_do_inicio")
        a.refresh_from_db()
        self.assertEqual(a.status, "confirmado")

        fixar_agora(self, h(14, 1))
        self.assertEqual(self.patch(a, {"status": "concluido"}).status_code, 200)
        a.refresh_from_db()
        self.assertEqual(a.status, "concluido")

    def test_ajuste_que_passa_do_fechamento_e_recusado_com_fora_do_horario(self):
        a = self.agendar(h(17, 30))  # 17h30 às 18h, fecha às 18h
        resp = self.patch(a, {"duracao_min": 45})
        self.assertEqual(resp.status_code, 409)
        self.assertEqual(resp.json()["motivo"], "fora_do_horario")
        a.refresh_from_db()
        self.assertEqual(a.duracao_min, 30)

    def test_ajuste_ate_exatamente_o_fechamento_cabe(self):
        a = self.agendar(h(17))
        self.assertEqual(self.patch(a, {"duracao_min": 60}).status_code, 200)
        a.refresh_from_db()
        self.assertEqual(a.fim, h(18))

    def test_ajuste_de_atendimento_ja_iniciado_nao_cai_em_no_passado(self):
        a = self.agendar(h(14))
        fixar_agora(self, h(14, 10))
        self.assertEqual(self.patch(a, {"duracao_min": 50}).status_code, 200)

    def test_ajuste_ignora_a_grade_de_horarios(self):
        # A duração não precisa ser múltipla do passo; o início já foi validado ao agendar.
        a = self.agendar(h(14))
        self.assertEqual(self.patch(a, {"duracao_min": 37}).status_code, 200)

    def test_agendamento_que_nao_esta_confirmado_nao_muda(self):
        a = self.agendar(h(14))
        Agendamento.objects.filter(pk=a.pk).update(status="cancelado")
        for corpo in ({"status": "confirmado"}, {"duracao_min": 20}):
            with self.subTest(corpo=corpo):
                resp = self.patch(a, corpo)
                self.assertEqual(resp.status_code, 409)
                self.assertEqual(resp.json()["motivo"], "agendamento_nao_confirmado")
        a.refresh_from_db()
        self.assertEqual((a.status, a.duracao_min), ("cancelado", 30))

    def test_duracao_e_status_juntos_sao_atomicos(self):
        """Se um dos dois falha, nenhum é gravado."""
        a = self.agendar(h(14))  # no futuro: nao_compareceu é recusado
        resp = self.patch(a, {"duracao_min": 45, "status": "nao_compareceu"})
        self.assertEqual(resp.status_code, 409)
        a.refresh_from_db()
        self.assertEqual((a.status, a.duracao_min), ("confirmado", 30))

    def test_agendamento_de_outro_barbeiro_ou_inexistente_da_404(self):
        self.assertEqual(self.api.patch("/api/agendamentos/9999/", {"duracao_min": 20}, format="json").status_code, 404)

    def test_so_patch_e_aceito_na_rota_do_barbeiro(self):
        a = self.agendar(h(14))
        self.assertEqual(self.api.put(f"/api/agendamentos/{a.pk}/", {}, format="json").status_code, 405)
        self.assertEqual(self.api.delete(f"/api/agendamentos/{a.pk}/").status_code, 405)

    def test_nada_alem_de_duracao_e_status_e_alterado(self):
        a = self.agendar(h(14))
        self.patch(a, {"duracao_min": 20, "inicio": iso(h(10)), "cliente": 999})
        a.refresh_from_db()
        self.assertEqual(a.inicio, h(14))
        self.assertEqual(a.cliente, self.cliente)


class FuncionamentoConflitoTests(BarbeiroBase):
    """Mudar o expediente não pode deixar agendamento confirmado fora dele. TODO(duvida-6):
    mesma lógica do CA17 (recusa, lista os conflitos e não cancela nada), por suposição
    validada pelo estagiário."""

    def setUp(self):
        super().setUp()
        self.segunda = Funcionamento.objects.get(barbeiro=self.barbeiro, dia_semana=0)

    def url(self, f=None):
        return f"/api/funcionamento/{(f or self.segunda).pk}/"

    def test_encurtar_expediente_sobre_agendamento_e_recusado_com_a_lista(self):
        dentro = self.agendar(h(10))
        a = self.agendar(h(17))  # 17h às 17h30
        b = self.agendar(h(17, 30))
        resp = self.api.patch(self.url(), {"fecha": "17:15"}, format="json")

        self.assertEqual(resp.status_code, 409)
        corpo = resp.json()
        self.assertEqual(corpo["motivo"], "agendamentos_fora_do_expediente")
        self.assertEqual([c["id"] for c in corpo["conflitos"]], [a.pk, b.pk])
        self.assertIn("detail", corpo)
        self.segunda.refresh_from_db()
        self.assertEqual(self.segunda.fecha, time(18))
        for x in (dentro, a, b):
            x.refresh_from_db()
            self.assertEqual(x.status, "confirmado")

    def test_encurtar_sem_agendamento_fora_do_novo_expediente_e_aceito(self):
        self.agendar(h(10))
        resp = self.api.patch(self.url(), {"fecha": "17:00", "abre": "09:30"}, format="json")
        self.assertEqual(resp.status_code, 200)
        self.segunda.refresh_from_db()
        self.assertEqual((self.segunda.abre, self.segunda.fecha), (time(9, 30), time(17)))

    def test_agendamento_que_termina_na_hora_do_fechamento_nao_conflita(self):
        self.agendar(h(17, 30))
        self.assertEqual(self.api.patch(self.url(), {"fecha": "18:00"}, format="json").status_code, 200)
        self.agendar(h(17))
        self.assertEqual(self.api.patch(self.url(), {"fecha": "17:30"}, format="json").status_code, 409)

    def test_abrir_mais_tarde_sobre_agendamento_e_recusado(self):
        self.agendar(h(9))
        resp = self.api.put(
            self.url(), {"dia_semana": 0, "abre": "09:30", "fecha": "18:00"}, format="json"
        )
        self.assertEqual(resp.status_code, 409)

    def test_cancelado_e_passado_nao_contam(self):
        cancelado = self.agendar(h(17))
        Agendamento.objects.filter(pk=cancelado.pk).update(status="cancelado")
        self.agendar(h(10))
        fixar_agora(self, h(11))  # o das 10h já passou
        resp = self.api.patch(self.url(), {"abre": "12:00", "fecha": "16:00"}, format="json")
        self.assertEqual(resp.status_code, 200)

    def test_remover_dia_com_agendamento_futuro_e_recusado(self):
        a = self.agendar(h(10))
        resp = self.api.delete(self.url())
        self.assertEqual(resp.status_code, 409)
        self.assertEqual(resp.json()["conflitos"][0]["id"], a.pk)
        self.assertTrue(Funcionamento.objects.filter(pk=self.segunda.pk).exists())

    def test_remover_dia_sem_agendamento_futuro_funciona(self):
        self.assertEqual(self.api.delete(self.url()).status_code, 204)
        self.assertFalse(Funcionamento.objects.filter(pk=self.segunda.pk).exists())

    def test_mover_o_dia_da_semana_fecha_o_dia_antigo(self):
        a = self.agendar(h(10))
        resp = self.api.patch(self.url(), {"dia_semana": 3}, format="json")
        self.assertEqual(resp.status_code, 409)
        self.assertEqual(resp.json()["conflitos"][0]["id"], a.pk)
        self.segunda.refresh_from_db()
        self.assertEqual(self.segunda.dia_semana, 0)

    def test_usa_o_dia_da_semana_no_fuso_local(self):
        # 21h de segunda em Brasília é 00h de terça em UTC: não pode contar como terça.
        self.segunda.fecha = time(23)
        self.segunda.save()
        a = self.agendar(h(21))
        terca = Funcionamento.objects.create(
            barbeiro=self.barbeiro, dia_semana=1, abre=time(9), fecha=time(23)
        )
        self.assertEqual(self.api.patch(self.url(terca), {"fecha": "20:00"}, format="json").status_code, 200)
        resp = self.api.patch(self.url(), {"fecha": "20:00"}, format="json")
        self.assertEqual(resp.status_code, 409)
        self.assertEqual(resp.json()["conflitos"][0]["id"], a.pk)

    def test_criar_dia_novo_nao_conflita(self):
        resp = self.api.post(
            "/api/funcionamento/", {"dia_semana": 5, "abre": "09:00", "fecha": "12:00"}, format="json"
        )
        self.assertEqual(resp.status_code, 201)
