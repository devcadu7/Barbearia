import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from './AuthContext'

export const casaDoPapel = (papel) => (papel === 'barbeiro' ? '/barbeiro' : '/cliente')

/**
 * CA20: sem sessão, nenhuma tela protegida aparece; vai para o login (e volta depois).
 * Com `papel`, quem tem o outro papel é mandado para a própria área (o back-end responde 403).
 */
export default function RequireAuth({ papel }) {
  const { estado, usuario } = useAuth()
  const local = useLocation()
  if (estado === 'carregando') return <p className="m1-estado">Carregando…</p>
  if (estado === 'anonimo') {
    return <Navigate to="/login" replace state={{ de: local.pathname + local.search }} />
  }
  if (papel && usuario?.papel !== papel) {
    return <Navigate to={casaDoPapel(usuario?.papel)} replace />
  }
  return <Outlet />
}
