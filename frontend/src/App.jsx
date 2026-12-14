import { Link, Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import Catalogo from './pages/Catalogo'
import Agendar from './pages/Agendar'
import Confirmacao from './pages/Confirmacao'
import MeusAgendamentos from './pages/MeusAgendamentos'
import Login from './pages/Login'
import { useAuth } from './auth/AuthContext'
import RequireAuth from './auth/RequireAuth'
import Layout from './barbeiro/Layout'
import Agenda from './pages/barbeiro/Agenda'
import ServicosGestao from './pages/barbeiro/ServicosGestao'
import Funcionamento from './pages/barbeiro/Funcionamento'
import Bloqueios from './pages/barbeiro/Bloqueios'

function Topo({ areaBarbeiro }) {
  const { estado, usuario, sair } = useAuth()
  const navigate = useNavigate()
  const papel = usuario?.papel
  return (
    <header className="topo">
      <Link to="/" className="marca">Barbearia</Link>
      {!areaBarbeiro && (
        <>
          {papel === 'cliente' && <Link to="/cliente" className="link-topo">Meus agendamentos</Link>}
          {papel === 'barbeiro' && <Link to="/barbeiro" className="link-topo">Área do barbeiro</Link>}
          {estado === 'anonimo' && <Link to="/login" className="link-topo">Entrar</Link>}
          {papel === 'cliente' && (
            <button type="button" className="mini" onClick={async () => { await sair(); navigate('/') }}>
              Sair
            </button>
          )}
        </>
      )}
    </header>
  )
}

export default function App() {
  const { pathname } = useLocation()
  const areaBarbeiro = pathname.startsWith('/barbeiro')
  return (
    <>
      <Topo areaBarbeiro={areaBarbeiro} />
      <main className={areaBarbeiro ? 'conteudo largo' : 'conteudo'}>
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
            element={<p>Página não encontrada. <Link to="/">Voltar ao catálogo</Link></p>}
          />
        </Routes>
      </main>
    </>
  )
}
