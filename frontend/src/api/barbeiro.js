import { renovarCsrf, request } from './http'

// --- Sessão (RNF04) ---
export const me = () => request('/api/auth/me/')
export const login = async (username, password) => {
  await renovarCsrf()
  const usuario = await request('/api/auth/login/', { method: 'POST', body: { username, password } })
  await renovarCsrf() // o login troca o token CSRF
  return usuario
}
export const logout = () => request('/api/auth/logout/', { method: 'POST' })

// --- UC07: agenda. `inicio` e `fim` são datas AAAA-MM-DD, intervalo [inicio, fim) ---
export const listarAgenda = (inicio, fim) => request('/api/agenda/', { params: { inicio, fim } })

// --- UC11, UC12: só duração e/ou status. A API decide se pode (409) ---
export const ajustarAgendamento = (id, mudancas) =>
  request(`/api/agendamentos/${id}/`, { method: 'PATCH', body: mudancas })

// --- UC08: serviços (inclui inativos, para reativar) ---
export const listarServicosGestao = () =>
  request('/api/servicos/', { params: { incluir_inativos: 'true' } })
export const criarServico = (dados) => request('/api/servicos/', { method: 'POST', body: dados })
export const editarServico = (id, dados) =>
  request(`/api/servicos/${id}/`, { method: 'PATCH', body: dados })
export const desativarServico = (id) => request(`/api/servicos/${id}/`, { method: 'DELETE' })

// --- UC09: funcionamento ---
export const listarFuncionamento = () => request('/api/funcionamento/')
export const criarFuncionamento = (dados) =>
  request('/api/funcionamento/', { method: 'POST', body: dados })
export const editarFuncionamento = (id, dados) =>
  request(`/api/funcionamento/${id}/`, { method: 'PATCH', body: dados })
export const removerFuncionamento = (id) =>
  request(`/api/funcionamento/${id}/`, { method: 'DELETE' })

// --- UC10: bloqueios ---
export const listarBloqueios = () => request('/api/bloqueios/')
export const criarBloqueio = (dados) => request('/api/bloqueios/', { method: 'POST', body: dados })
export const removerBloqueio = (id) => request(`/api/bloqueios/${id}/`, { method: 'DELETE' })
