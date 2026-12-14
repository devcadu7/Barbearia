"""Testes da área do cliente por sessão (UC03 a UC06): agendar, consultar e cancelar.

Login único: o papel vem do perfil do usuário. O agendamento usa o cliente da sessão.
TODO(duvida-7): login único é mudança de requisito pedida pelo estagiário (2026-12-13).
TODO(duvida-4): prazo de 2h em settings.PRAZO_CANCELAMENTO_MIN, suposição validada pelo estagiário.

2026-12-14 é segunda-feira. AGORA (domingo 12h) deixa o agendamento das 14h a mais de 2h.
"""

from django.test import TestCase
from rest_framework.test import APIClient

from agendamentos.models import Agendamento, Cliente
from agendamentos.services import criar_agendamento
from agendamentos.tests.test_services import fixar_agora, h, montar_cenario, novo_cliente


def iso(dt):
    return dt.isoformat()


class ClienteBase(TestCase):
    def setUp(self):
        montar_cenario(self)
        self.api = APIClient()
        self.api.force_login(self.cliente.usuario)

    def agendar(self, inicio=None, cliente=None):
        return criar_agendamento(
            self.barbeiro, [self.corte], inicio or h(14), cliente or self.cliente
        )

    def post(self, **extra):
        corpo = {"servicos": [self.corte.pk], "inicio": iso(h(14))}
        corpo.update(extra)
        return self.api.post("/api/agendamentos/", corpo, format="json")

    def cancelar(self, pk):
        return self.api.post(f"/api/meus-agendamentos/{pk}/cancelar/")

    def horarios_do_dia(self):
        resp = APIClient().get(
            "/api/disponibilidade/", {"data": "2026-12-14", "servicos": str(self.corte.pk)}
        )
        return resp.json()["horarios"]


class AgendarTests(ClienteBase):
    def test_ca26_agendar_usa_o_cliente_da_sessao_e_ignora_nome_e_telefone_do_corpo(self):
        resp = self.post(nome="Intruso", telefone="000", cliente=999)

        self.assertEqual(resp.status_code, 201)
        corpo = resp.json()
        self.assertEqual(corpo["cliente"], "João")
        self.assertNotIn("codigo", corpo)
        self.assertNotIn("telefone", corpo)
        ag = Agendamento.objects.get()
        self.assertEqual(ag.cliente, self.cliente)
        self.assertEqual(ag.cliente.telefone, "11999999999")
        self.assertEqual(Cliente.objects.count(), 1)

    def test_ca26_sem_login_recebe_401_e_nada_e_gravado(self):
        resp = APIClient().post(
            "/api/agendamentos/",
            {"servicos": [self.corte.pk], "inicio": iso(h(14))},
            format="json",
        )
        self.assertEqual(resp.status_code, 401)
        self.assertEqual(Agendamento.objects.count(), 0)

    def test_ca26_exige_csrf_com_sessao(self):
        api = APIClient(enforce_csrf_checks=True)
        api.force_login(self.cliente.usuario)
        resp = api.post(
            "/api/agendamentos/",
            {"servicos": [self.corte.pk], "inicio": iso(h(14))},
            format="json",
        )
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(Agendamento.objects.count(), 0)

    def test_ca05_sem_servico_ou_horario_nao_grava_e_aponta_os_campos(self):
        resp = self.api.post("/api/agendamentos/", {}, format="json")
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(set(resp.json()), {"servicos", "inicio"})
        resp = self.post(servicos=[])
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(set(resp.json()), {"servicos"})
        self.assertEqual(Agendamento.objects.count(), 0)

    def test_ca05_perfil_sem_telefone_nao_grava_e_aponta_o_campo(self):
        self.cliente.telefone = ""
        self.cliente.save()
        resp = self.post()
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(set(resp.json()), {"telefone"})
        self.assertEqual(Agendamento.objects.count(), 0)

    def test_agendar_horario_ocupado_da_409(self):
        self.agendar(h(14), cliente=novo_cliente("Maria"))
        resp = self.post()
        self.assertEqual(resp.status_code, 409)
        self.assertEqual(resp.json()["motivo"], "ocupado")


class ConsultarTests(ClienteBase):
    def test_ca10_lista_so_os_agendamentos_do_cliente_logado(self):
        meu1 = self.agendar(h(14))
        meu2 = self.agendar(h(10))
        maria = novo_cliente("Maria", "11888888888")
        alheio = self.agendar(h(16), cliente=maria)

        resp = self.api.get("/api/meus-agendamentos/")

        self.assertEqual(resp.status_code, 200)
        ids = [a["id"] for a in resp.json()]
        self.assertCountEqual(ids, [meu1.pk, meu2.pk])
        self.assertNotIn(alheio.pk, ids)
        texto = resp.content.decode()
        self.assertNotIn("Maria", texto)
        self.assertNotIn("11888888888", texto)

    def test_ca10_cada_cliente_ve_so_o_seu(self):
        meu = self.agendar(h(14))
        maria = novo_cliente("Maria", "11888888888")
        dela = self.agendar(h(16), cliente=maria)
        api_maria = APIClient()
        api_maria.force_login(maria.usuario)

        ids = [a["id"] for a in api_maria.get("/api/meus-agendamentos/").json()]

        self.assertEqual(ids, [dela.pk])
        self.assertNotIn(meu.pk, ids)

    def test_ca10_campos_do_agendamento(self):
        ag = self.agendar(h(14))
        [corpo] = self.api.get("/api/meus-agendamentos/").json()
        self.assertEqual(corpo["id"], ag.pk)
        self.assertEqual(corpo["cliente"], "João")
        self.assertEqual(corpo["inicio"], "2026-12-14T14:00:00-03:00")
        self.assertEqual(corpo["fim"], "2026-12-14T14:30:00-03:00")
        self.assertEqual(corpo["duracao_min"], 30)
        self.assertEqual(corpo["status"], "confirmado")
        self.assertEqual([s["nome"] for s in corpo["servicos"]], ["Corte"])
        self.assertNotIn("telefone", corpo)
        self.assertNotIn("codigo", corpo)

    def test_ca10_sem_agendamentos_devolve_lista_vazia(self):
        self.assertEqual(self.api.get("/api/meus-agendamentos/").json(), [])

    def test_ca10_nao_existe_consulta_por_telefone_nem_por_codigo(self):
        ag = self.agendar()
        for rota in (
            "/api/agendamentos/?telefone=11999999999",
            f"/api/agendamentos/{ag.pk}/",  # rota do barbeiro: PATCH, não GET
            "/api/meus-agendamentos/?telefone=11888888888",
        ):
            resp = self.api.get(rota)
            if rota.startswith("/api/meus-agendamentos/"):
                # O filtro é ignorado: só vêm os do cliente da sessão.
                self.assertEqual(resp.status_code, 200)
                self.assertEqual([a["id"] for a in resp.json()], [ag.pk])
            else:
                self.assertIn(resp.status_code, (403, 404, 405))


class CancelarTests(ClienteBase):
    def test_ca11_cancela_com_mais_de_2h_e_libera_o_horario(self):
        ag = self.agendar(h(14))
        self.assertNotIn("2026-12-14T14:00:00-03:00", self.horarios_do_dia())

        resp = self.cancelar(ag.pk)

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "cancelado")
        ag.refresh_from_db()
        self.assertEqual(ag.status, Agendamento.Status.CANCELADO)
        self.assertIn("2026-12-14T14:00:00-03:00", self.horarios_do_dia())

    def test_ca11_horario_liberado_aceita_novo_agendamento(self):
        ag = self.agendar(h(14))
        self.cancelar(ag.pk)
        self.assertEqual(self.post().status_code, 201)

    def test_ca11_exatamente_no_prazo_ainda_cancela(self):
        ag = self.agendar(h(14))
        fixar_agora(self, h(12))  # faltam exatamente 120 min
        self.assertEqual(self.cancelar(ag.pk).status_code, 200)

    def test_ca11_cancelar_nao_mexe_em_outro_agendamento(self):
        ag = self.agendar(h(14))
        outro = self.agendar(h(16))
        self.cancelar(ag.pk)
        outro.refresh_from_db()
        self.assertEqual(outro.status, Agendamento.Status.CONFIRMADO)

    def test_ca11_ja_cancelado_recusa_com_409(self):
        ag = self.agendar(h(14))
        self.cancelar(ag.pk)
        resp = self.cancelar(ag.pk)
        self.assertEqual(resp.status_code, 409)
        self.assertEqual(resp.json()["motivo"], "agendamento_nao_confirmado")

    def test_ca11_get_na_rota_de_cancelar_nao_cancela(self):
        ag = self.agendar(h(14))
        resp = self.api.get(f"/api/meus-agendamentos/{ag.pk}/cancelar/")
        self.assertEqual(resp.status_code, 405)
        ag.refresh_from_db()
        self.assertEqual(ag.status, Agendamento.Status.CONFIRMADO)

    def test_ca11_cancelar_exige_csrf_com_sessao(self):
        ag = self.agendar(h(14))
        api = APIClient(enforce_csrf_checks=True)
        api.force_login(self.cliente.usuario)
        resp = api.post(f"/api/meus-agendamentos/{ag.pk}/cancelar/")
        self.assertEqual(resp.status_code, 403)
        ag.refresh_from_db()
        self.assertEqual(ag.status, Agendamento.Status.CONFIRMADO)

    def test_ca21_menos_de_2h_cliente_e_recusado_e_barbeiro_cancela(self):
        ag = self.agendar(h(14))
        fixar_agora(self, h(12, 1))  # faltam 119 min

        resp = self.cancelar(ag.pk)

        self.assertEqual(resp.status_code, 409)
        self.assertEqual(resp.json()["motivo"], "prazo_cancelamento_vencido")
        ag.refresh_from_db()
        self.assertEqual(ag.status, Agendamento.Status.CONFIRMADO)

        # O barbeiro autenticado cancela o mesmo agendamento (UC11).
        barbeiro = APIClient()
        barbeiro.force_login(self.barbeiro.usuario)
        resp = barbeiro.patch(
            f"/api/agendamentos/{ag.pk}/", {"status": "cancelado"}, format="json"
        )
        self.assertEqual(resp.status_code, 200)
        ag.refresh_from_db()
        self.assertEqual(ag.status, Agendamento.Status.CANCELADO)

    def test_ca21_depois_do_inicio_cliente_tambem_e_recusado(self):
        ag = self.agendar(h(14))
        fixar_agora(self, h(14, 30))
        resp = self.cancelar(ag.pk)
        self.assertEqual(resp.status_code, 409)
        ag.refresh_from_db()
        self.assertEqual(ag.status, Agendamento.Status.CONFIRMADO)

    def test_ca21_prazo_vem_de_settings(self):
        ag = self.agendar(h(14))
        fixar_agora(self, h(12, 1))
        with self.settings(PRAZO_CANCELAMENTO_MIN=60):
            self.assertEqual(self.cancelar(ag.pk).status_code, 200)


class AgendamentoDeOutroTests(ClienteBase):
    """CA22: agendamento de outro cliente e agendamento inexistente têm a mesma resposta 404."""

    def setUp(self):
        super().setUp()
        self.maria = novo_cliente("Maria", "11888888888")
        self.dela = self.agendar(h(16), cliente=self.maria)

    def test_ca22_cancelar_o_de_outro_e_inexistente_sao_identicos_e_nada_muda(self):
        de_outro = self.cancelar(self.dela.pk)
        inexistente = self.cancelar(999999)

        self.assertEqual(de_outro.status_code, 404)
        self.assertEqual(inexistente.status_code, 404)
        self.assertEqual(de_outro.content, inexistente.content)
        self.dela.refresh_from_db()
        self.assertEqual(self.dela.status, Agendamento.Status.CONFIRMADO)
        self.assertNotIn("Maria", de_outro.content.decode())

    def test_ca22_mesmo_404_mesmo_depois_do_prazo(self):
        # O 409 de prazo só aparece para o dono: quem não é dono não descobre o horário.
        fixar_agora(self, h(15, 30))
        de_outro = self.cancelar(self.dela.pk)
        inexistente = self.cancelar(999999)
        self.assertEqual((de_outro.status_code, de_outro.content), (inexistente.status_code, inexistente.content))

    def test_ca22_cancelado_do_outro_tambem_e_404(self):
        Agendamento.objects.filter(pk=self.dela.pk).update(status="cancelado")
        self.assertEqual(self.cancelar(self.dela.pk).status_code, 404)


class PapeisTests(ClienteBase):
    """CA25: cada papel recebe 403 nas rotas do outro; sem login, 401."""

    ROTAS_DO_BARBEIRO = [
        ("get", "/api/agenda/?inicio=2026-12-14&fim=2026-12-15"),
        ("get", "/api/funcionamento/"),
        ("post", "/api/funcionamento/"),
        ("get", "/api/bloqueios/"),
        ("post", "/api/bloqueios/"),
        ("post", "/api/servicos/"),
        ("patch", "/api/agendamentos/1/"),
    ]
    ROTAS_DO_CLIENTE = [
        ("get", "/api/meus-agendamentos/"),
        ("post", "/api/meus-agendamentos/1/cancelar/"),
        ("post", "/api/agendamentos/"),
    ]

    def test_ca25_cliente_logado_recebe_403_nas_rotas_do_barbeiro(self):
        for metodo, rota in self.ROTAS_DO_BARBEIRO:
            with self.subTest(metodo=metodo, rota=rota):
                resp = getattr(self.api, metodo)(rota, {}, format="json")
                self.assertEqual(resp.status_code, 403)

    def test_ca25_barbeiro_logado_recebe_403_nas_rotas_do_cliente(self):
        barbeiro = APIClient()
        barbeiro.force_login(self.barbeiro.usuario)
        for metodo, rota in self.ROTAS_DO_CLIENTE:
            with self.subTest(metodo=metodo, rota=rota):
                resp = getattr(barbeiro, metodo)(rota, {}, format="json")
                self.assertEqual(resp.status_code, 403)
        self.assertEqual(Agendamento.objects.count(), 0)

    def test_ca25_sem_login_recebe_401_nas_rotas_do_cliente(self):
        anonimo = APIClient()
        for metodo, rota in self.ROTAS_DO_CLIENTE:
            with self.subTest(metodo=metodo, rota=rota):
                resp = getattr(anonimo, metodo)(rota, {}, format="json")
                self.assertEqual(resp.status_code, 401)

    def test_ca25_rotas_publicas_seguem_abertas_sem_login(self):
        anonimo = APIClient()
        self.assertEqual(anonimo.get("/api/servicos/").status_code, 200)  # CA01
        self.assertEqual(self.horarios_do_dia() != [], True)  # CA02
