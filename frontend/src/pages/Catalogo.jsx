import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Alerta from '../components/Alerta'
import Servicos from '../components/Servicos'
import Vazio from '../components/Vazio'
import useServicos from '../components/useServicos'
import { duracao, preco } from '../format'
import { MSG_REDE } from '../mensagens'

export default function Catalogo() {
  const { servicos, estado } = useServicos()
  const [sel, setSel] = useState([])
  const navigate = useNavigate()

  const alternar = (id) =>
    setSel((s) => (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]))

  const escolhidos = (servicos ?? []).filter((s) => sel.includes(s.id))
  const total = escolhidos.reduce((t, s) => t + Number(s.preco), 0)
  const minutos = escolhidos.reduce((t, s) => t + s.duracao_padrao_min, 0)

  return (
    <section>
      <h1 className="m1-titulo-catalogo">Escolha os serviços</h1>
      {estado === 'carregando' && <p className="m1-estado">Carregando…</p>}
      {estado === 'erro' && <Alerta titulo={MSG_REDE.titulo}><p>{MSG_REDE.instrucao}</p></Alerta>}
      {estado === 'ok' && servicos.length === 0 && (
        <Vazio>A barbearia ainda não publicou serviços. Volte mais tarde.</Vazio>
      )}
      {estado === 'ok' && servicos.length > 0 && (
        <>
          <p className="m1-subtitulo">Marque um ou mais. A duração soma no horário que você escolher.</p>
          <Servicos servicos={servicos} selecionados={sel} onAlternar={alternar} />
          <div className="m1-resumo">
            <div className="m1-resumo__texto">
              <span className="m1-card__meta">
                {sel.length === 0
                  ? 'Nenhum serviço escolhido'
                  : `${sel.length} ${sel.length === 1 ? 'serviço' : 'serviços'}, ${duracao(minutos)}`}
              </span>
              <span className="m1-preco">{preco(total)}</span>
            </div>
            <button
              type="button"
              className="m1-btn m1-btn--primario"
              disabled={sel.length === 0}
              onClick={() => navigate(`/agendar?servicos=${sel.join(',')}`)}
            >
              Escolher horário
            </button>
          </div>
        </>
      )}
    </section>
  )
}
