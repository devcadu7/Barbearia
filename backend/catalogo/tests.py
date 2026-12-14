from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from catalogo.models import Servico


class ServicoCA14Tests(TestCase):
    """CA14 (UC08, RN3): serviço sem preço ou duração não é gravado."""

    def test_ca14_servico_valido_e_salvo(self):
        servico = Servico(nome="Corte", preco=Decimal("40.00"), duracao_padrao_min=30)
        servico.full_clean()
        servico.save()
        self.assertEqual(Servico.objects.count(), 1)
        self.assertTrue(servico.ativo)

    def test_ca14_sem_preco_nao_valida(self):
        servico = Servico(nome="Corte", duracao_padrao_min=30)
        with self.assertRaises(ValidationError) as ctx:
            servico.full_clean()
        self.assertIn("preco", ctx.exception.message_dict)

    def test_ca14_sem_duracao_nao_valida(self):
        servico = Servico(nome="Corte", preco=Decimal("40.00"))
        with self.assertRaises(ValidationError) as ctx:
            servico.full_clean()
        self.assertIn("duracao_padrao_min", ctx.exception.message_dict)

    def test_ca14_sem_preco_nao_grava_no_banco(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Servico.objects.create(nome="Corte", preco=None, duracao_padrao_min=30)
        self.assertEqual(Servico.objects.count(), 0)

    def test_ca14_sem_duracao_nao_grava_no_banco(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Servico.objects.create(
                nome="Corte", preco=Decimal("40.00"), duracao_padrao_min=None
            )
        self.assertEqual(Servico.objects.count(), 0)

    def test_ca14_duracao_zero_nao_valida_nem_grava(self):
        servico = Servico(nome="Corte", preco=Decimal("40.00"), duracao_padrao_min=0)
        with self.assertRaises(ValidationError):
            servico.full_clean()
        with self.assertRaises(IntegrityError), transaction.atomic():
            servico.save()
        self.assertEqual(Servico.objects.count(), 0)

    def test_ca14_preco_negativo_nao_valida_nem_grava(self):
        servico = Servico(nome="Corte", preco=Decimal("-1.00"), duracao_padrao_min=30)
        with self.assertRaises(ValidationError):
            servico.full_clean()
        with self.assertRaises(IntegrityError), transaction.atomic():
            servico.save()
        self.assertEqual(Servico.objects.count(), 0)
