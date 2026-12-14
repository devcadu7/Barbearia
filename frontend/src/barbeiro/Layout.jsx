import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from './AuthContext'

export default function Layout() {
  const { usuario, sair } = useAuth()
  const navigate = useNavigate()
  return (
    <>
      <nav className="menu-barbeiro" aria-label="Área do barbeiro">
        <NavLink to="/barbeiro" end>Agenda</NavLink>
        <NavLink to="/barbeiro/servicos">Serviços</NavLink>
        <NavLink to="/barbeiro/funcionamento">Funcionamento</NavLink>
        <NavLink to="/barbeiro/bloqueios">Bloqueios</NavLink>
        <span className="espaco" />
        <span className="dica">{usuario?.nome}</span>
        <button type="button" className="mini" onClick={async () => {
          await sair()
          navigate('/barbeiro/login', { replace: true })
        }}>Sair</button>
      </nav>
      <Outlet />
    </>
  )
}
