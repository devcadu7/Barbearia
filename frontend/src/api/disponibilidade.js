import { request } from './http'

// UC02: o back-end calcula; o front só mostra o que vier em `horarios`.
export const buscarDisponibilidade = (data, idsServicos) =>
  request('/api/disponibilidade/', {
    params: { data, servicos: idsServicos.join(',') },
  })
