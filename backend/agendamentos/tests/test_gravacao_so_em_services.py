"""Guarda da regra do CLAUDE.md: toda gravação de Agendamento passa por services.py (RN6).

Varre o código de produção atrás de escritas em Agendamento fora de services.py. É uma
checagem textual: não prova a regra, mas pega o deslize comum (view, serializer ou admin
gravando direto).
"""

import re
from pathlib import Path

from django.test import SimpleTestCase

from django.contrib import admin

from agendamentos.admin import AgendamentoAdmin
from agendamentos.models import Agendamento

RAIZ = Path(__file__).resolve().parents[2]
ESCRITA = re.compile(
    r"Agendamento\.objects\.(create|bulk_create|update_or_create|get_or_create)\b"
    r"|Agendamento\.objects\.[^\n]*\.(update|delete|bulk_update)\("
    r"|Agendamento\(",
)


class GravacaoSoEmServicesTests(SimpleTestCase):
    def test_nenhum_codigo_de_producao_grava_agendamento_fora_de_services(self):
        achados = []
        for arq in RAIZ.rglob("*.py"):
            partes = arq.relative_to(RAIZ).parts
            if (
                ".venv" in partes
                or "migrations" in partes
                or "tests" in partes
                or arq.name.startswith("test_")
                or arq.name == "tests.py"
                or arq.name == "models.py"  # a definição da classe
                or arq == RAIZ / "agendamentos" / "services.py"
            ):
                continue
            for n, linha in enumerate(arq.read_text().splitlines(), 1):
                if ESCRITA.search(linha) and not linha.lstrip().startswith(("#", "class ")):
                    achados.append(f"{arq.relative_to(RAIZ)}:{n}: {linha.strip()}")
        self.assertEqual(achados, [])

    def test_admin_de_agendamento_e_somente_leitura(self):
        adm = AgendamentoAdmin(Agendamento, admin.site)
        self.assertFalse(adm.has_add_permission(None))
        self.assertFalse(adm.has_change_permission(None))
        self.assertFalse(adm.has_delete_permission(None))
