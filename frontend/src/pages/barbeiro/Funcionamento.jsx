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
      <p className="m1-subtitulo">Dia sem horário fica fechado: o cliente não vê horários nele.</p>
      <ErroApi erro={erro} />
      {linhas === null && !erro && <p className="m1-estado">Carregando…</p>}
      {linhas && (
        <ul className="m1-lista">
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

  const id = `func-${dia}`
  return (
    <li className="m1-card">
      <form onSubmit={salvar} aria-label={nome}>
        <div className="m1-card__linha">
          <strong className="m1-card__nome">{nome}</strong>
          <span className={`m1-selo ${atual ? 'm1-selo--aberto' : 'm1-selo--fechado'}`}>{atual ? 'Aberto' : 'Fechado'}</span>
        </div>
        <div className="m1-linha-acoes">
          <div className="m1-campo">
            <label htmlFor={`${id}-abre`}>Abre</label>
            <input id={`${id}-abre`} className="m1-input" type="time" value={abre}
              aria-label={`${nome}: abre`} onChange={(e) => setAbre(e.target.value)} />
          </div>
          <div className="m1-campo">
            <label htmlFor={`${id}-fecha`}>Fecha</label>
            <input id={`${id}-fecha`} className="m1-input" type="time" value={fecha}
              aria-label={`${nome}: fecha`} onChange={(e) => setFecha(e.target.value)} />
          </div>
          <button className="m1-btn m1-btn--primario" disabled={ocupado}>{atual ? 'Salvar horário' : 'Abrir o dia'}</button>
          {atual && (
            <button type="button" className="m1-btn m1-btn--perigo" disabled={ocupado}
              onClick={() => executar(() => api.removerFuncionamento(atual.id))}>Fechar o dia</button>
          )}
        </div>
        <ErroApi erro={erro} rotulos={{ abre: 'Abre', fecha: 'Fecha', dia_semana: 'Dia' }} />
      </form>
    </li>
  )
}
