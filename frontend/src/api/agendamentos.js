import { request } from './http'

// UC04
export const criarAgendamento = ({ servicos, inicio, nome, telefone }) =>
  request('/api/agendamentos/', {
    method: 'POST',
    body: { servicos, inicio, nome, telefone },
  })
