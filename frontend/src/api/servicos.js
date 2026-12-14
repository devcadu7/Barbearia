import { request } from './http'

// UC01
export const listarServicos = () => request('/api/servicos/')
