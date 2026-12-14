import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from './AuthContext'

/** CA20: sem sessão, nenhuma tela do barbeiro aparece; vai para o login. */
export default function RequireAuth() {
  const { estado } = useAuth()
  const local = useLocation()
  if (estado === 'carregando') return <p className="dica">Carregando…</p>
  if (estado === 'anonimo') {
    return <Navigate to="/barbeiro/login" replace state={{ de: local.pathname }} />
  }
  return <Outlet />
}
