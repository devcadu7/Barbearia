import { request } from './http'

// UC04. Exige cliente logado: o back-end usa o cliente da sessão (nome e telefone vêm do perfil).
export const criarAgendamento = ({ servicos, inicio }) =>
  request('/api/agendamentos/', { method: 'POST', body: { servicos, inicio } })

// UC05. Só os agendamentos do cliente logado.
export const listarMeusAgendamentos = () => request('/api/meus-agendamentos/')

// UC06. TODO(duvida-4): o back-end aplica o prazo de cancelamento; aqui só se exibe a resposta.
export const cancelarAgendamento = (id) =>
  request(`/api/meus-agendamentos/${id}/cancelar/`, { method: 'POST' })
