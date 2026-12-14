// Mensagens de erro centralizadas, indexadas pelo `motivo` devolvido pela API (docs/design.md).
// Cada entrada: { titulo, instrucao }. Placeholders só são preenchidos com dado que a API enviou;
// sem o dado, a frase correspondente fica de fora (nada é inventado no front).

export const MENSAGENS = {
  // 409 do cliente ao agendar
  ocupado: { titulo: 'Esse horário acabou de ser reservado.', instrucao: 'Escolha outro horário livre abaixo.' },
  fora_do_horario: {
    titulo: 'A barbearia está fechada nesse horário.',
    instrucao: 'Escolha outro dia ou horário.',
  },
  tempo_insuficiente: {
    titulo: 'Os serviços passam do horário disponível.',
    instrucao: 'Escolha um horário mais cedo ou menos serviços.',
  },
  no_passado: { titulo: 'Esse horário já passou.', instrucao: 'Escolha um horário futuro.' },
  fora_da_grade: {
    titulo: 'Esse horário não está na grade da barbearia.',
    instrucao: 'Escolha um dos horários livres abaixo.',
  },
  // 409 do cliente ao cancelar. TODO(duvida-4): o prazo exato vem do back-end (detail); não fixar número aqui.
  prazo_cancelamento_vencido: {
    titulo: 'O cancelamento online já fechou para esse horário.',
    instrucao: 'Fale com a barbearia para cancelar.',
  },
  // 409 do barbeiro
  conflito_com_agendamentos: {
    titulo: ((c) => (c.n ? `Há ${c.n} agendamento${c.n > 1 ? 's' : ''} confirmado${c.n > 1 ? 's' : ''} nesse período.` : 'Há agendamentos confirmados nesse período.')),
    instrucao: 'Cancele-os na agenda e bloqueie de novo.',
  },
  agendamentos_fora_do_expediente: {
    titulo: ((c) => (c.n ? `Há ${c.n} agendamento${c.n > 1 ? 's' : ''} confirmado${c.n > 1 ? 's' : ''} fora do novo expediente.` : 'Há agendamentos confirmados fora do novo expediente.')),
    instrucao: 'Cancele-os na agenda e altere o horário de novo.',
  },
  conflito_com_agendamento: {
    titulo: 'A nova duração invade outro agendamento.',
    instrucao: 'Nada foi alterado.',
  },
  fora_do_horario_ajuste: {
    titulo: 'A nova duração passa do fechamento ou invade um período bloqueado.',
    instrucao: 'Nada foi alterado.',
  },
  nao_compareceu_antes_do_inicio: {
    titulo: 'Não comparecimento só pode ser marcado depois do início.',
    instrucao: '',
  },
  concluido_antes_do_inicio: { titulo: 'Só dá para concluir depois do horário de início.', instrucao: '' },
  agendamento_nao_confirmado: { titulo: 'Só agendamento confirmado pode ser alterado.', instrucao: '' },
}

export const MSG_REDE = {
  titulo: 'Não foi possível falar com a barbearia agora.',
  instrucao: 'Verifique a internet e tente de novo.',
}
export const MSG_NAO_ENCONTRADO = { titulo: 'Agendamento não encontrado.', instrucao: 'Recarregue a página.' }
export const MSG_GENERICA = { titulo: 'Algo deu errado.', instrucao: 'Tente de novo.' }

/**
 * Mensagem para um motivo da API. `contexto` pode ter `n` (quantidade de conflitos), vindo da própria resposta.
 * Retorna { titulo, instrucao } ou null se o motivo não for conhecido.
 */
export function mensagemDoMotivo(motivo, contexto = {}) {
  const m = MENSAGENS[motivo]
  if (!m) return null
  return {
    titulo: typeof m.titulo === 'function' ? m.titulo(contexto) : m.titulo,
    instrucao: m.instrucao ?? '',
  }
}
