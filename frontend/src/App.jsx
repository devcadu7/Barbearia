import { Link, Route, Routes, useLocation } from 'react-router-dom'
import Catalogo from './pages/Catalogo'
import Agendar from './pages/Agendar'
import Confirmacao from './pages/Confirmacao'
import RequireAuth from './barbeiro/RequireAuth'
import Layout from './barbeiro/Layout'
import Login from './pages/barbeiro/Login'
import Agenda from './pages/barbeiro/Agenda'
import ServicosGestao from './pages/barbeiro/ServicosGestao'
import Funcionamento from './pages/barbeiro/Funcionamento'
import Bloqueios from './pages/barbeiro/Bloqueios'

export default function App() {
  const { pathname } = useLocation()
  const areaBarbeiro = pathname.startsWith('/barbeiro')
  return (
    <>
      <header className="topo">
        <Link to="/" className="marca">Barbearia</Link>
        {!areaBarbeiro && <Link to="/barbeiro" className="link-topo">Área do barbeiro</Link>}
      </header>
      <main className={areaBarbeiro ? 'conteudo largo' : 'conteudo'}>
        <Routes>
          <Route path="/" element={<Catalogo />} />
          <Route path="/agendar" element={<Agendar />} />
          <Route path="/confirmacao" element={<Confirmacao />} />

          <Route path="/barbeiro/login" element={<Login />} />
          <Route element={<RequireAuth />}>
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
