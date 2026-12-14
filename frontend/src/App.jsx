import { Link, NavLink, Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import Catalogo from './pages/Catalogo'
import Agendar from './pages/Agendar'
import Confirmacao from './pages/Confirmacao'
import MeusAgendamentos from './pages/MeusAgendamentos'
import Login from './pages/Login'
import { useAuth } from './auth/AuthContext'
import RequireAuth from './auth/RequireAuth'
import Layout from './barbeiro/Layout'
import Icone from './components/Icone'
import Agenda from './pages/barbeiro/Agenda'
import ServicosGestao from './pages/barbeiro/ServicosGestao'
import Funcionamento from './pages/barbeiro/Funcionamento'
import Bloqueios from './pages/barbeiro/Bloqueios'

function Topo({ areaBarbeiro }) {
  const { estado, usuario, sair } = useAuth()
  const navigate = useNavigate()
  const papel = usuario?.papel
  const aoSair = async (destino) => { await sair(); navigate(destino, { replace: true }) }
  return (
    <header className="m1-topo">
      <Link to="/" className="m1-assinatura" aria-label="M1 Barbearia, ir ao início">
        <Icone />
        <span>BARBEARIA</span>
      </Link>
      <nav aria-label={areaBarbeiro ? 'Área do barbeiro' : 'Principal'}>
        {areaBarbeiro ? (
          <>
            <NavLink to="/barbeiro" end>Agenda</NavLink>
            <NavLink to="/barbeiro/servicos">Serviços</NavLink>
            <NavLink to="/barbeiro/funcionamento">Funcionamento</NavLink>
            <NavLink to="/barbeiro/bloqueios">Bloqueios</NavLink>
            <span className="m1-nav-usuario">{usuario?.nome}</span>
            <button type="button" className="m1-nav-sair" onClick={() => aoSair('/login')}>Sair</button>
          </>
        ) : (
          <>
            <NavLink to="/" end>Serviços</NavLink>
            {papel === 'cliente' && <NavLink to="/cliente">Meus agendamentos</NavLink>}
            {papel === 'barbeiro' && <NavLink to="/barbeiro">Área do barbeiro</NavLink>}
            {estado === 'anonimo' && <NavLink to="/login">Entrar</NavLink>}
            {papel === 'cliente' && (
              <button type="button" className="m1-nav-sair" onClick={() => aoSair('/')}>Sair</button>
            )}
          </>
        )}
      </nav>
    </header>
  )
}

export default function App() {
  const { pathname } = useLocation()
  const areaBarbeiro = pathname.startsWith('/barbeiro')
  return (
    <>
      <Topo areaBarbeiro={areaBarbeiro} />
      <main className={areaBarbeiro ? 'm1-pagina m1-pagina--larga' : 'm1-pagina'}>
        <Routes>
          <Route path="/" element={<Catalogo />} />
          <Route path="/login" element={<Login />} />
          <Route path="/barbeiro/login" element={<Navigate to="/login" replace />} />

          {/* Área do cliente: só perfil Cliente. Agendar exige login (o cliente vem da sessão). */}
          <Route element={<RequireAuth papel="cliente" />}>
            <Route path="/agendar" element={<Agendar />} />
            <Route path="/confirmacao" element={<Confirmacao />} />
            <Route path="/cliente" element={<MeusAgendamentos />} />
          </Route>

          {/* Área do barbeiro: só perfil Barbeiro. */}
          <Route element={<RequireAuth papel="barbeiro" />}>
            <Route element={<Layout />}>
              <Route path="/barbeiro" element={<Agenda />} />
              <Route path="/barbeiro/servicos" element={<ServicosGestao />} />
              <Route path="/barbeiro/funcionamento" element={<Funcionamento />} />
              <Route path="/barbeiro/bloqueios" element={<Bloqueios />} />
            </Route>
          </Route>

          <Route
            path="*"
            element={<p>Página não encontrada. <Link className="m1-link" to="/">Voltar ao catálogo</Link></p>}
          />
        </Routes>
      </main>
    </>
  )
}
