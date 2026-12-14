import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import * as api from '../api'
import { definirAoPerderSessao } from '../api/http'

const Ctx = createContext(null)
export const useAuth = () => useContext(Ctx)

/**
 * Estado da sessão (login único): 'carregando' | 'logado' | 'anonimo' (CA20, RNF04).
 * `usuario.papel` ('barbeiro' | 'cliente') vem do back-end e decide para onde ir.
 */
export function AuthProvider({ children }) {
  const [estado, setEstado] = useState('carregando')
  const [usuario, setUsuario] = useState(null)
  const [expirou, setExpirou] = useState(false)

  useEffect(() => {
    // 401 em qualquer rota protegida: a sessão acabou, volta ao login.
    definirAoPerderSessao(() => {
      setUsuario(null)
      setEstado((e) => {
        if (e === 'logado') setExpirou(true)
        return 'anonimo'
      })
    })
    let vivo = true
    api.me()
      .then((u) => { if (vivo) { setUsuario(u); setEstado('logado') } })
      .catch(() => { if (vivo) setEstado('anonimo') })
    return () => { vivo = false; definirAoPerderSessao(() => {}) }
  }, [])

  const entrar = useCallback(async (username, password) => {
    const u = await api.login(username, password) // erros sobem para a tela
    setUsuario(u)
    setExpirou(false)
    setEstado('logado')
    return u
  }, [])

  const sair = useCallback(async () => {
    try { await api.logout() } catch { /* sem sessão no servidor: segue para o login */ }
    setUsuario(null)
    setExpirou(false)
    setEstado('anonimo')
  }, [])

  const valor = useMemo(
    () => ({ estado, usuario, expirou, entrar, sair }),
    [estado, usuario, expirou, entrar, sair],
  )
  return <Ctx.Provider value={valor}>{children}</Ctx.Provider>
}
