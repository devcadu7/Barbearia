"""Testes de agenda.disponibilidade (função pura, sem banco).

Grade de 15 min (dúvida 9, suposição validada pelo estagiário). Intervalo
ocupado é [inicio, fim): quem termina às 15h libera as 15h.
"""

from datetime import date, datetime, time, timedelta
from unittest import TestCase

from agenda.disponibilidade import horarios_livres, verificar

SEGUNDA = date(2026, 12, 14)
DOMINGO = date(2026, 12, 13)
PASSO = 15
# Relógio bem no passado: os testes de grade não são afetados pelo filtro de passado.
ANTES = datetime(2000, 1, 1)


def h(hora, minuto=0, dia=SEGUNDA):
    return datetime.combine(dia, time(hora, minuto))


def horas(lista):
    return [(d.hour, d.minute) for d in lista]


class HorariosLivresTest(TestCase):
    def consultar(self, *, agendamentos=(), bloqueios=(), duracao=40, funcionamento=(time(9), time(18)), dia=SEGUNDA):
        return horarios_livres(
            dia=dia,
            funcionamento=funcionamento,
            bloqueios=bloqueios,
            agendamentos=agendamentos,
            duracao_min=duracao,
            passo_min=PASSO,
            agora=ANTES,
        )

    def test_ca02_agendamento_ocupa_14h_as_15h_para_servico_de_40min(self):
        livres = horas(self.consultar(agendamentos=[(h(14), h(15))], duracao=40))
        # 13h30, 14h e 14h30 somem, como no critério.
        for ocupado in [(13, 30), (14, 0), (14, 30)]:
            self.assertNotIn(ocupado, livres)
        # Intermediários da grade de 15 min.
        for ocupado in [(13, 45), (14, 15), (14, 45)]:
            self.assertNotIn(ocupado, livres)
        # 13h e 15h aparecem; 13h15 termina às 13h55 e também cabe.
        for livre in [(13, 0), (13, 15), (15, 0)]:
            self.assertIn(livre, livres)

    def test_ca03_bloqueio_12h_as_13h_remove_horarios_que_se_sobrepoem(self):
        livres = horas(self.consultar(bloqueios=[(h(12), h(13))], duracao=40))
        for ocupado in [(11, 30), (11, 45), (12, 0), (12, 15), (12, 30), (12, 45)]:
            self.assertNotIn(ocupado, livres)
        # 11h15 termina às 11h55; 13h começa quando o bloqueio acaba.
        for livre in [(11, 15), (13, 0)]:
            self.assertIn(livre, livres)

    def test_ca07_servico_que_ultrapassa_o_fechamento_nao_aparece(self):
        # Fecha às 18h. 17h40 + 40 min termina às 18h20, depois do fechamento (CA07).
        # Limite exato: 17h20 + 40 min termina às 18h e caberia, mas 17h20 não está
        # na grade de 15 min; o último início da grade é 17h15 (termina às 17h55).
        livres = horas(self.consultar(duracao=40))
        for fora in [(17, 30), (17, 45)]:
            self.assertNotIn(fora, livres)
        self.assertIn((17, 15), livres)
        self.assertEqual(livres[-1], (17, 15))

    def test_ca07_servico_que_termina_exatamente_no_fechamento_cabe(self):
        livres = horas(self.consultar(duracao=30))
        self.assertIn((17, 30), livres)
        self.assertNotIn((17, 45), livres)

    def test_ca08_duracao_nao_cabe_antes_do_proximo_agendamento(self):
        livres = horas(self.consultar(agendamentos=[(h(15), h(16))], duracao=40))
        # 14h30 + 40 min invade o agendamento das 15h.
        self.assertNotIn((14, 30), livres)
        self.assertNotIn((14, 45), livres)
        # 14h15 termina às 14h55 e cabe.
        self.assertIn((14, 15), livres)
        # Fim do atendimento anterior libera o início do seguinte.
        self.assertIn((16, 0), livres)

    def test_ca08_atendimento_que_termina_as_15h_cabe_antes_do_proximo(self):
        livres = horas(self.consultar(agendamentos=[(h(15), h(16))], duracao=30))
        self.assertIn((14, 30), livres)

    def test_ca15_dia_fechado_nao_tem_horarios(self):
        self.assertEqual(self.consultar(funcionamento=None, dia=DOMINGO), [])

    def test_ca15_dia_fechado_ignora_bloqueios_e_agendamentos(self):
        resultado = self.consultar(
            funcionamento=None,
            dia=DOMINGO,
            agendamentos=[(h(14, dia=DOMINGO), h(15, dia=DOMINGO))],
        )
        self.assertEqual(resultado, [])

    def test_dia_sem_nada_ocupado_devolve_a_grade_inteira(self):
        livres = horas(self.consultar(duracao=60))
        self.assertEqual(livres[0], (9, 0))
        self.assertEqual(livres[-1], (17, 0))
        self.assertEqual(len(livres), 33)

    def test_passo_da_grade_e_parametro(self):
        livres = horarios_livres(
            dia=SEGUNDA,
            funcionamento=(time(9), time(11)),
            bloqueios=[],
            agendamentos=[],
            duracao_min=30,
            passo_min=30,
            agora=ANTES,
        )
        self.assertEqual(horas(livres), [(9, 0), (9, 30), (10, 0), (10, 30)])

    def test_nao_altera_as_listas_recebidas(self):
        ags = [(h(14), h(15))]
        bls = [(h(12), h(13))]
        self.consultar(agendamentos=ags, bloqueios=bls)
        self.assertEqual(ags, [(h(14), h(15))])
        self.assertEqual(bls, [(h(12), h(13))])


class PassadoTest(TestCase):
    """Início no passado não é oferecido (horarios_livres) nem aceito (verificar)."""

    FUNC = (time(9), time(18))

    def livres(self, agora):
        return horarios_livres(
            dia=SEGUNDA, funcionamento=self.FUNC, bloqueios=[], agendamentos=[],
            duracao_min=30, passo_min=PASSO, agora=agora,
        )

    def checar(self, inicio, agora):
        return verificar(
            inicio=inicio, fim=inicio + timedelta(minutes=30), funcionamento=self.FUNC,
            bloqueios=[], agendamentos=[], passo_min=PASSO, agora=agora,
        )

    def test_ca24_horarios_livres_omite_inicios_ate_agora_inclusive(self):
        livres = horas(self.livres(h(14, 0)))
        self.assertNotIn((9, 0), livres)
        self.assertNotIn((14, 0), livres)
        self.assertEqual(livres[0], (14, 15))

    def test_horarios_livres_dia_inteiro_passado_fica_vazio(self):
        self.assertEqual(self.livres(h(9, 0, dia=date(2026, 12, 15))), [])

    def test_verificar_recusa_inicio_antes_de_agora(self):
        self.assertEqual(self.checar(h(13, 45), h(14, 0)), "no_passado")

    def test_verificar_recusa_inicio_igual_a_agora(self):
        self.assertEqual(self.checar(h(14, 0), h(14, 0)), "no_passado")

    def test_verificar_aceita_inicio_depois_de_agora(self):
        self.assertIsNone(self.checar(h(14, 15), h(14, 0)))

    def test_verificar_ignorar_passado_valida_agendamento_ja_iniciado(self):
        # Ajuste de duração de um atendimento em andamento: o início já passou.
        resultado = verificar(
            inicio=h(14, 0), fim=h(14, 30), funcionamento=self.FUNC, bloqueios=[],
            agendamentos=[], passo_min=PASSO, agora=h(14, 10), ignorar_passado=True,
        )
        self.assertIsNone(resultado)

    def test_verificar_ignorar_passado_ainda_recusa_fora_do_horario(self):
        resultado = verificar(
            inicio=h(17, 45), fim=h(18, 15), funcionamento=self.FUNC, bloqueios=[],
            agendamentos=[], passo_min=PASSO, agora=h(17, 50), ignorar_passado=True,
        )
        self.assertEqual(resultado, "fora_do_horario")

    def test_verificar_no_passado_vem_antes_de_fora_do_horario(self):
        self.assertEqual(self.checar(h(8, 0), h(10, 0)), "no_passado")
