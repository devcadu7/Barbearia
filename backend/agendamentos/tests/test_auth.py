"""Login único de barbeiro e cliente, por sessão do Django (RNF04): /api/auth/.

TODO(duvida-7): login único é mudança de requisito pedida pelo estagiário (2026-12-13)."""

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from agendamentos.tests.test_services import montar_cenario, novo_cliente  # cria o barbeiro "barbeiro" e o cliente "joão"

SENHA = "senha-forte-123"


class AuthBase(TestCase):
    def setUp(self):
        montar_cenario(self)
        # O limite de tentativas vive no cache: sem limpar, um teste gasta a cota do outro.
        cache.clear()
        self.addCleanup(cache.clear)
        self.user = self.barbeiro.usuario
        self.user.set_password(SENHA)
        self.user.save()
        # CSRF valendo de verdade, como no navegador.
        self.api = APIClient(enforce_csrf_checks=True)

    def csrf(self):
        resp = self.api.get("/api/auth/csrf/")
        self.assertEqual(resp.status_code, 200)
        return resp.json()["csrfToken"]

    def login(self, username="barbeiro", password=SENHA, token=None):
        token = token or self.csrf()
        return self.api.post(
            "/api/auth/login/",
            {"username": username, "password": password},
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )


class CsrfTests(AuthBase):
    def test_csrf_entrega_cookie_e_token(self):
        resp = self.api.get("/api/auth/csrf/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("csrftoken", resp.cookies)
        self.assertTrue(resp.json()["csrfToken"])


class LoginTests(AuthBase):
    def test_login_valido_abre_sessao_e_me_responde(self):
        resp = self.login()
        self.assertEqual(resp.status_code, 200)
        esperado = {"username": "barbeiro", "nome": "Zé", "papel": "barbeiro"}
        self.assertEqual(resp.json(), esperado)
        me = self.api.get("/api/auth/me/")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json(), esperado)
        # A sessão vale para as rotas do barbeiro.
        self.assertEqual(self.api.get("/api/bloqueios/").status_code, 200)

    def test_ca25_cliente_entra_pelo_mesmo_login_e_o_papel_vem_do_perfil(self):
        self.cliente.usuario.set_password(SENHA)
        self.cliente.usuario.save()

        resp = self.login(username="joão", password=SENHA)

        esperado = {"username": "joão", "nome": "João", "papel": "cliente"}
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), esperado)
        self.assertEqual(self.api.get("/api/auth/me/").json(), esperado)
        # A sessão do cliente vale na área do cliente e não abre a do barbeiro.
        self.assertEqual(self.api.get("/api/meus-agendamentos/").status_code, 200)
        self.assertEqual(self.api.get("/api/bloqueios/").status_code, 403)

    def test_ca25_barbeiro_logado_nao_abre_a_area_do_cliente(self):
        self.login()
        self.assertEqual(self.api.get("/api/meus-agendamentos/").status_code, 403)

    def test_login_sem_csrf_e_recusado(self):
        resp = self.api.post(
            "/api/auth/login/", {"username": "barbeiro", "password": SENHA}, format="json"
        )
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(self.api.get("/api/auth/me/").status_code, 401)

    def test_login_invalido_da_400_igual_para_usuario_inexistente_e_senha_errada(self):
        token = self.csrf()
        errada = self.login(password="outra-senha", token=token)
        inexistente = self.login(username="ninguem", password="outra-senha", token=token)

        self.assertEqual(errada.status_code, 400)
        self.assertEqual(inexistente.status_code, 400)
        # Mesmo corpo: nada revela se o usuário existe.
        self.assertEqual(errada.json(), inexistente.json())
        self.assertNotIn("barbeiro", str(errada.json()))
        self.assertEqual(self.api.get("/api/auth/me/").status_code, 401)

    def test_usuario_inativo_recebe_o_mesmo_400(self):
        self.user.is_active = False
        self.user.save()
        token = self.csrf()
        inativo = self.login(token=token)
        inexistente = self.login(username="ninguem", token=token)
        self.assertEqual(inativo.status_code, 400)
        self.assertEqual(inativo.json(), inexistente.json())

    def test_usuario_valido_sem_perfil_de_barbeiro_nem_de_cliente_recebe_o_mesmo_400(self):
        get_user_model().objects.create_user("semperfil", password=SENHA)
        token = self.csrf()
        sem_perfil = self.login(username="semperfil", token=token)
        inexistente = self.login(username="ninguem", token=token)
        self.assertEqual(sem_perfil.status_code, 400)
        self.assertEqual(sem_perfil.json(), inexistente.json())
        self.assertEqual(self.api.get("/api/auth/me/").status_code, 401)

    def test_login_sem_campos_aponta_os_campos(self):
        resp = self.api.post(
            "/api/auth/login/", {}, format="json", HTTP_X_CSRFTOKEN=self.csrf()
        )
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(set(resp.json()), {"username", "password"})

    def test_login_troca_o_csrf_token(self):
        antes = self.csrf()
        self.login(token=antes)
        depois = self.csrf()
        self.assertNotEqual(antes, depois)


class MeELogoutTests(AuthBase):
    def test_me_sem_login_da_401(self):
        self.assertEqual(self.api.get("/api/auth/me/").status_code, 401)

    def test_logout_encerra_a_sessao(self):
        self.login()
        token = self.csrf()
        resp = self.api.post("/api/auth/logout/", {}, format="json", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(resp.status_code, 204)
        self.assertEqual(self.api.get("/api/auth/me/").status_code, 401)
        self.assertEqual(self.api.get("/api/bloqueios/").status_code, 401)

    def test_logout_sem_csrf_e_recusado_e_a_sessao_continua(self):
        self.login()
        resp = self.api.post("/api/auth/logout/", {}, format="json")
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(self.api.get("/api/auth/me/").status_code, 200)

    def test_logout_sem_sessao_nao_quebra(self):
        resp = self.api.post(
            "/api/auth/logout/", {}, format="json", HTTP_X_CSRFTOKEN=self.csrf()
        )
        self.assertEqual(resp.status_code, 204)


class LimiteDeTentativasTests(AuthBase):
    """Força bruta: 5 tentativas de login por minuto (ScopedRateThrottle, escopo "login")."""

    def test_sexta_tentativa_no_minuto_recebe_429(self):
        token = self.csrf()
        for _ in range(5):
            self.assertEqual(self.login(password="errada", token=token).status_code, 400)

        resp = self.login(password="errada", token=token)

        self.assertEqual(resp.status_code, 429)
        self.assertIn("Retry-After", resp.headers)
        self.assertGreater(int(resp.headers["Retry-After"]), 0)

    def test_com_o_limite_estourado_ate_a_senha_certa_e_recusada(self):
        token = self.csrf()
        for _ in range(5):
            self.login(password="errada", token=token)
        self.assertEqual(self.login(token=token).status_code, 429)
        self.assertEqual(self.api.get("/api/auth/me/").status_code, 401)

    def test_cinco_tentativas_ainda_passam_e_a_quinta_pode_entrar(self):
        token = self.csrf()
        for _ in range(4):
            self.login(password="errada", token=token)
        self.assertEqual(self.login(token=token).status_code, 200)

    def test_limite_nao_afeta_csrf_me_nem_logout(self):
        token = self.csrf()
        for _ in range(6):
            self.login(password="errada", token=token)
        self.assertEqual(self.api.get("/api/auth/csrf/").status_code, 200)
        self.assertEqual(self.api.get("/api/auth/me/").status_code, 401)
        resp = self.api.post("/api/auth/logout/", {}, format="json", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(resp.status_code, 204)

    def test_tentativa_sem_csrf_nao_gasta_a_cota(self):
        for _ in range(6):
            self.api.post("/api/auth/login/", {"username": "x", "password": "y"}, format="json")
        self.assertEqual(self.login().status_code, 200)
