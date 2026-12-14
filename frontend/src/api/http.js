const BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

/** Erro HTTP da API: guarda o status e o corpo JSON para as telas tratarem. */
export class ApiError extends Error {
  constructor(status, corpo) {
    super(`HTTP ${status}`)
    this.status = status
    this.corpo = corpo ?? {}
  }
}

export async function request(caminho, { method = 'GET', params, body } = {}) {
  const url = new URL(BASE_URL + caminho)
  if (params) {
    Object.entries(params).forEach(([k, v]) => url.searchParams.set(k, v))
  }

  let resposta
  try {
    resposta = await fetch(url, {
      method,
      headers: body ? { 'Content-Type': 'application/json' } : undefined,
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
