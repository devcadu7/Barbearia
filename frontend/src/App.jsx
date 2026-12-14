import { Link, Route, Routes } from 'react-router-dom'
import Catalogo from './pages/Catalogo'
import Agendar from './pages/Agendar'
import Confirmacao from './pages/Confirmacao'

export default function App() {
  return (
    <>
      <header className="topo">
        <Link to="/" className="marca">Barbearia</Link>
      </header>
      <main className="conteudo">
        <Routes>
          <Route path="/" element={<Catalogo />} />
          <Route path="/agendar" element={<Agendar />} />
          <Route path="/confirmacao" element={<Confirmacao />} />
          <Route
            path="*"
            element={<p>Página não encontrada. <Link to="/">Voltar ao catálogo</Link></p>}
          />
        </Routes>
      </main>
    </>
  )
}
