import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Servicos from '../components/Servicos'
import useServicos from '../components/useServicos'

export default function Catalogo() {
  const { servicos, estado } = useServicos()
  const [sel, setSel] = useState([])
  const navigate = useNavigate()

  const alternar = (id) =>
    setSel((s) => (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]))

  return (
    <section>
      <h1>Serviços</h1>
      {estado === 'carregando' && <p>Carregando…</p>}
      {estado === 'erro' && (
        <p className="alerta erro" role="alert">
          Não foi possível carregar os serviços. Tente novamente em instantes.
        </p>
      )}
      {estado === 'ok' && servicos.length === 0 && <p>Nenhum serviço disponível no momento.</p>}
      {estado === 'ok' && servicos.length > 0 && (
        <>
          <p className="dica">Marque um ou mais serviços e siga para o agendamento.</p>
          <Servicos servicos={servicos} selecionados={sel} onAlternar={alternar} />
          <div className="barra-fixa">
            <button
              className="botao"
              disabled={sel.length === 0}
              onClick={() => navigate(`/agendar?servicos=${sel.join(',')}`)}
            >
              Agendar {sel.length > 0 && `(${sel.length})`}
            </button>
          </div>
        </>
      )}
    </section>
  )
}
