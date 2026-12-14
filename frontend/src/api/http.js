const BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

/** Erro HTTP da API: guarda o status e o corpo JSON para as telas tratarem. */
export class ApiError extends Error {
  constructor(status, corpo) {
    super(`HTTP ${status}`)
    this.status = status
    this.corpo = corpo ?? {}
  }
}

// --- Sessão do barbeiro: cookie de sessão + token CSRF (RNF04) ---------------

let csrfToken = null
let aoPerderSessao = () => {}

/** A tela de autenticação registra aqui o que fazer quando a API responde 401. */
export const definirAoPerderSessao = (fn) => { aoPerderSessao = fn }

/** Pede o token CSRF à API (e o cookie vem junto). Chamar de novo depois do login. */
export async function renovarCsrf() {
  const r = await requisitar('/api/auth/csrf/')
  csrfToken = r.csrfToken
  return csrfToken
}

const METODOS_SEGUROS = ['GET', 'HEAD', 'OPTIONS']

async function requisitar(caminho, { method = 'GET', params, body, csrf } = {}) {
  const url = new URL(BASE_URL + caminho)
  if (params) {
    Object.entries(params).forEach(([k, v]) => url.searchParams.set(k, v))
  }
  const headers = {}
  if (body) headers['Content-Type'] = 'application/json'
  if (csrf) headers['X-CSRFToken'] = csrf

  let resposta
  try {
    resposta = await fetch(url, {
      method,
      headers,
      credentials: 'include',
      body: body ? JSON.stringify(body) : undefined,
    })
  } catch {
    // fetch só rejeita quando não chegou ao servidor
    throw new ApiError(0, { detail: 'Não foi possível falar com o servidor.' })
  }

  let corpo = null
  try {
    corpo = await resposta.json()
  } catch {
    /* corpo vazio ou não JSON */
  }
  if (!resposta.ok) throw new ApiError(resposta.status, corpo)
  return corpo
}

export async function request(caminho, opcoes = {}) {
  const metodo = opcoes.method ?? 'GET'
  let csrf
  if (!METODOS_SEGUROS.includes(metodo)) {
    csrf = csrfToken ?? (await renovarCsrf())
  }
  try {
    try {
      return await requisitar(caminho, { ...opcoes, csrf })
    } catch (e) {
      // Token CSRF velho (a API recusa com 403): pega um novo e tenta uma vez só.
      if (csrf && e instanceof ApiError && e.status === 403 && /CSRF/i.test(e.corpo.detail ?? '')) {
        return await requisitar(caminho, { ...opcoes, csrf: await renovarCsrf() })
      }
      throw e
    }
  } catch (e) {
    // 401 em rota do barbeiro: a sessão acabou (CA20). /auth/me/ é só a consulta inicial.
    if (e instanceof ApiError && e.status === 401 && caminho !== '/api/auth/me/') {
      aoPerderSessao()
    }
    throw e
  }
}
