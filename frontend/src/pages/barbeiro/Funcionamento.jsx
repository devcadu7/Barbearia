import { useCallback, useEffect, useState } from 'react'
import * as api from '../../api'
import ErroApi from '../../barbeiro/ErroApi'
import { DIAS_SEMANA } from '../../format'

const hhmm = (t) => t.slice(0, 5)

export default function Funcionamento() {
  const [linhas, setLinhas] = useState(null)
  const [erro, setErro] = useState(null)

  const carregar = useCallback(async () => {
    try {
      setLinhas(await api.listarFuncionamento())
      setErro(null)
    } catch (e) {
      setErro(e)
    }
  }, [])
  useEffect(() => { carregar() }, [carregar])

  return (
    <section>
      <h1>Horário de funcionamento</h1>
      <p className="dica">Dia sem horário fica fechado: o cliente não vê horários nele.</p>
      <ErroApi erro={erro} />
      {linhas === null && !erro && <p className="dica">Carregando…</p>}
      {linhas && (
        <ul className="lista">
          {DIAS_SEMANA.map((nome, dia) => (
            <Dia key={dia} nome={nome} dia={dia}
              atual={linhas.find((l) => l.dia_semana === dia)} aoMudar={carregar} />
          ))}
        </ul>
      )}
    </section>
  )
}

function Dia({ nome, dia, atual, aoMudar }) {
  const [abre, setAbre] = useState(atual ? hhmm(atual.abre) : '09:00')
  const [fecha, setFecha] = useState(atual ? hhmm(atual.fecha) : '18:00')
  const [erro, setErro] = useState(null)
  const [ocupado, setOcupado] = useState(false)

  const executar = async (fn) => {
    setOcupado(true)
    setErro(null)
    try {
      await fn()
      await aoMudar()
    } catch (e) {
      setErro(e) // 409 agendamentos_fora_do_expediente traz a lista de conflitos
    } finally {
      setOcupado(false)
    }
  }

  const salvar = (e) => {
    e.preventDefault()
    const dados = { abre, fecha }
    return executar(() =>
      atual ? api.editarFuncionamento(atual.id, dados) : api.criarFuncionamento({ ...dados, dia_semana: dia }),
    )
  }

  return (
    <li className="cartao">
      <form onSubmit={salvar} aria-label={nome}>
        <div className="agendamento-topo">
          <strong>{nome}</strong>
          <span className={`selo ${atual ? 'confirmado' : 'cancelado'}`}>{atual ? 'Aberto' : 'Fechado'}</span>
        </div>
        <div className="linha">
          <label><span className="dica">Abre</span>
            <input type="time" value={abre} aria-label={`${nome}: abre`} onChange={(e) => setAbre(e.target.value)} />
          </label>
          <label><span className="dica">Fecha</span>
            <input type="time" value={fecha} aria-label={`${nome}: fecha`} onChange={(e) => setFecha(e.target.value)} />
          </label>
          <button className="mini ativo" disabled={ocupado}>{atual ? 'Salvar' : 'Abrir dia'}</button>
          {atual && (
            <button type="button" className="mini perigo" disabled={ocupado}
              onClick={() => executar(() => api.removerFuncionamento(atual.id))}>Fechar dia</button>
          )}
        </div>
        <ErroApi erro={erro} rotulos={{ abre: 'Abre', fecha: 'Fecha', dia_semana: 'Dia' }} />
      </form>
    </li>
  )
}
