"""Dados de demonstração para a área do barbeiro. Só roda com DEBUG=True.

    python manage.py popular_demo

Pode rodar de novo sem duplicar: usuário, perfil, serviços e funcionamento são
"get or create" (só a senha do usuário demo é refeita), e os agendamentos e o
bloqueio só são criados se ainda não existirem. Os clientes de demonstração são
reconhecidos pelo telefone (prefixo 11900000...). Todo agendamento é gravado por
agendamentos.services, como em produção (RN6). Entram dois logins: o do barbeiro e o do
cliente demo (cliente123).
"""

from datetime import datetime, time, timedelta
from decimal import Decimal
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from agenda.models import Barbeiro, Bloqueio, Funcionamento
from agendamentos.models import Agendamento, Cliente
from agendamentos.services import (
    ConflitoComAgendamentos,
    HorarioIndisponivel,
    criar_agendamento,
    criar_bloqueio,
)
from catalogo.models import Servico

USUARIO, SENHA = "barbeiro", "barbeiro123"
# Cliente de demonstração. A senha "123" não passa nos validadores do Django (AUTH_PASSWORD_VALIDATORS,
# que seguem ligados): set_password não valida, e este comando só roda com DEBUG=True.
USUARIO_CLIENTE, SENHA_CLIENTE = "cliente123", "123"
TEL_CLIENTE_DEMO = "11900000100"
MOTIVO_BLOQUEIO = "Almoço (demo)"

# (nome, descrição, preço, duração padrão em min). O combo é a soma, sem desconto (duvida-5).
SERVICOS = [
    ("Corte", "Corte de cabelo", Decimal("40.00"), 30),
    ("Barba", "Barba na navalha", Decimal("30.00"), 20),
    ("Corte + Barba", "Combo: corte e barba", Decimal("70.00"), 50),
    ("Hidratação", "Hidratação capilar", Decimal("50.00"), 45),
]

# 8 agendamentos futuros: (hora, minuto, nomes dos serviços). O i-ésimo cai no dia útil
# i % (dias úteis dos próximos 7), então os pares (0,6) e (1,7) dividem o dia: ficam
# longe um do outro e do bloqueio das 12h às 13h.
FUTUROS = [
    (10, 0, ["Corte"]),
    (14, 30, ["Barba"]),
    (9, 30, ["Corte + Barba"]),
    (15, 0, ["Hidratação"]),
    (11, 0, ["Corte"]),
    (16, 0, ["Corte", "Barba"]),
    (15, 0, ["Corte"]),
    (10, 0, ["Barba"]),
]
TEL_FUTURO = "119000000{:02d}"  # 11900000000 a 11900000007
TEL_PASSADO = "11900000099"
NOMES = ["Ana", "Bruno", "Carla", "Diego", "Elisa", "Fábio", "Gina", "Hugo"]


class Command(BaseCommand):
    help = "Cria dados de demonstração (barbeiro, serviços, funcionamento, agendamentos, bloqueio)."

    def handle(self, *args, **opcoes):
        if not settings.DEBUG:
            raise CommandError("popular_demo só roda com DEBUG=True.")

        barbeiro = self._barbeiro()
        self._cliente_demo()
        servicos = self._servicos()
        self._funcionamento(barbeiro)

        agora = timezone.localtime()
        dias = [
            agora.date() + timedelta(days=n)
            for n in range(1, 8)
            if (agora.date() + timedelta(days=n)).weekday() != 6  # domingo fechado
        ]
        self._bloqueio(barbeiro, dias[2], agora)
        self._futuros(barbeiro, servicos, dias, agora)
        self._passado(barbeiro, servicos, agora)

        self.stdout.write(
            self.style.SUCCESS(
                f"Pronto. Barbeiro: {USUARIO} / {SENHA}. Cliente: {USUARIO_CLIENTE} / {SENHA_CLIENTE}"
            )
        )

    def _barbeiro(self):
        user, _ = get_user_model().objects.get_or_create(username=USUARIO)
        user.set_password(SENHA)
        user.is_active = True
        user.save()
        barbeiro, _ = Barbeiro.objects.get_or_create(
            usuario=user, defaults={"nome": "Barbeiro"}
        )
        primeiro = Barbeiro.objects.order_by("pk").first()
        if primeiro.pk != barbeiro.pk:
            # TODO(duvida-1): o cliente usa o primeiro barbeiro cadastrado.
            self.stdout.write(
                self.style.WARNING(
                    "Já existia outro barbeiro: a área do cliente agenda com ele, não com o demo."
                )
            )
        return barbeiro

    def _cliente_demo(self):
        """O cliente que entra no mesmo login do barbeiro e cai na área do cliente."""
        user, _ = get_user_model().objects.get_or_create(username=USUARIO_CLIENTE)
        user.set_password(SENHA_CLIENTE)  # sem validadores: ver o comentário das constantes
        user.is_active = True
        user.save()
        Cliente.objects.get_or_create(
            usuario=user, defaults={"nome": "Cliente Demo", "telefone": TEL_CLIENTE_DEMO}
        )

    def _cliente_ficticio(self, nome, telefone):
        """Cliente dos agendamentos de demonstração: usuário sem senha, ninguém entra por ele."""
        user, criado = get_user_model().objects.get_or_create(username=f"demo-{telefone}")
        if criado:
            user.set_unusable_password()
            user.save()
        cliente, _ = Cliente.objects.get_or_create(
            usuario=user, defaults={"nome": nome, "telefone": telefone}
        )
        return cliente

    def _servicos(self):
        por_nome = {}
        for nome, descricao, preco, minutos in SERVICOS:
            por_nome[nome], _ = Servico.objects.get_or_create(
                nome=nome,
                defaults={"descricao": descricao, "preco": preco, "duracao_padrao_min": minutos},
            )
        return por_nome

    def _funcionamento(self, barbeiro):
        for dia in range(6):  # segunda (0) a sábado (5)
            Funcionamento.objects.get_or_create(
                barbeiro=barbeiro, dia_semana=dia, defaults={"abre": time(9), "fecha": time(18)}
            )

    def _bloqueio(self, barbeiro, dia, agora):
        if Bloqueio.objects.filter(motivo=MOTIVO_BLOQUEIO, fim__gt=agora).exists():
            return
        tz = timezone.get_current_timezone()
        try:
            criar_bloqueio(
                barbeiro,
                datetime.combine(dia, time(12), tzinfo=tz),
                datetime.combine(dia, time(13), tzinfo=tz),
                MOTIVO_BLOQUEIO,
            )
        except ConflitoComAgendamentos:
            self.stdout.write(self.style.WARNING("Bloqueio de demo não criado: há agendamentos no período."))

    def _futuros(self, barbeiro, servicos, dias, agora):
        telefones = [TEL_FUTURO.format(i) for i in range(len(FUTUROS))]
        if Agendamento.objects.filter(cliente__telefone__in=telefones, inicio__gt=agora).exists():
            return
        tz = timezone.get_current_timezone()
        for i, (hora, minuto, nomes) in enumerate(FUTUROS):
            inicio = datetime.combine(dias[i % len(dias)], time(hora, minuto), tzinfo=tz)
            self._agendar(barbeiro, servicos, nomes, inicio, NOMES[i], telefones[i])

    def _passado(self, barbeiro, servicos, agora):
        """Um agendamento confirmado que já começou, para o barbeiro marcar concluído ou
        não compareceu (CA23). Pelo serviço, só dá para agendá-lo com o relógio no passado."""
        if Agendamento.objects.filter(cliente__telefone=TEL_PASSADO).exists():
            return
        dia = agora.date() - timedelta(days=1)
        while dia.weekday() == 6:
            dia -= timedelta(days=1)
        tz = timezone.get_current_timezone()
        inicio = datetime.combine(dia, time(10), tzinfo=tz)
        antes = datetime.combine(dia, time(8), tzinfo=tz)
        with mock.patch("django.utils.timezone.now", return_value=antes):
            self._agendar(barbeiro, servicos, ["Corte"], inicio, "Igor", TEL_PASSADO)

    def _agendar(self, barbeiro, servicos, nomes, inicio, cliente, telefone):
        try:
            criar_agendamento(
                barbeiro,
                [servicos[n] for n in nomes],
                inicio,
                self._cliente_ficticio(cliente, telefone),
            )
        except HorarioIndisponivel as e:
            self.stdout.write(
                self.style.WARNING(f"Agendamento de {cliente} não criado ({e.motivo}).")
            )
