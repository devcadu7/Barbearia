import { renovarCsrf, request } from './http'

// --- Sessão única de barbeiro e cliente (RNF04). `papel` vem de /api/auth/me/ e do login ---
export const me = () => request('/api/auth/me/')
export const login = async (username, password) => {
  await renovarCsrf()
  const usuario = await request('/api/auth/login/', { method: 'POST', body: { username, password } })
  await renovarCsrf() // o login troca o token CSRF
  return usuario
}
export const logout = () => request('/api/auth/logout/', { method: 'POST' })
