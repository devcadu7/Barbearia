import { useCallback, useEffect, useState } from 'react'
import * as api from '../../api'
import ErroApi from '../../barbeiro/ErroApi'
import {
  DIAS_SEMANA, STATUS, dataDe, deISO, duracao, horaDe, hojeISO, nomeDoDia, nomeDoMes,
  primeiroDoMes, segundaDe, somarDias, somarMeses,
} from '../../format'

// Intervalo [inicio, fim) pedido à API para cada visão (UC07).
function intervalo(modo, data) {
  if (modo === 'dia') return [data, somarDias(data, 1)]
  if (modo === 'semana') { const s = segundaDe(data); return [s, somarDias(s, 7)] }
  const m = primeiroDoMes(data)
  return [m, somarMeses(m, 1)]
}

function titulo(modo, data) {
  if (modo === 'dia') return `${nomeDoDia(data)}, ${dataDe(data)}`
  if (modo === 'semana') {
    const s = segundaDe(data)
    return `${dataDe(s)} a ${dataDe(somarDias(s, 6))}`
  }
  return nomeDoMes(data)
}

const passo = (modo, data, n) =>
  modo === 'dia' ? somarDias(data, n) : modo === 'semana' ? somarDias(data, 7 * n) : somarMeses(data, n)

export default function Agenda() {
  const [modo, setModo] = useState('dia')
  const [data, setData] = useState(hojeISO())
  const [lista, setLista] = useState(null)
  const [erro, setErro] = useState(null)

  const carregar = useCallback(async () => {
    const [ini, fim] = intervalo(modo, data)
    setErro(null)
    try {
      setLista(await api.listarAgenda(ini, fim))
    } catch (e) {
      setLista(null)
      setErro(e)
    }
  }, [modo, data])

  useEffect(() => { carregar() }, [carregar])

  const irParaDia = (iso) => { setData(iso); setModo('dia') }

  return (
    <section>
      <h1>Agenda</h1>
      <div className="barra-agenda">
        <div role="group" aria-label="Visão">
          {[['dia', 'Dia'], ['semana', 'Semana'], ['mes', 'Mês']].map(([m, nome]) => (
            <button key={m} type="button" className={`mini ${modo === m ? 'ativo' : ''}`}
              aria-pressed={modo === m} onClick={() => setModo(m)}>{nome}</button>
          ))}
        </div>
        <div className="navegar">
          <button type="button" className="mini" aria-label="Anterior"
            onClick={() => setData(passo(modo, data, -1))}>‹</button>
          <button type="button" className="mini" onClick={() => setData(hojeISO())}>Hoje</button>
          <button type="button" className="mini" aria-label="Próximo"
            onClick={() => setData(passo(modo, data, 1))}>›</button>
        </div>
      </div>
      <h2 aria-live="polite">{titulo(modo, data)}</h2>

      <ErroApi erro={erro} />
      {!erro && lista === null && <p className="dica">Carregando…</p>}
      {lista && modo === 'mes' && <Mes data={data} lista={lista} aoEscolher={irParaDia} />}
      {lista && modo !== 'mes' && (
        <Dias modo={modo} data={data} lista={lista} aoMudar={carregar} />
      )}
    </section>
  )
}

const diaDe = (iso) => iso.slice(0, 10)

function Dias({ modo, data, lista, aoMudar }) {
  const inicio = modo === 'dia' ? data : segundaDe(data)
  const dias = Array.from({ length: modo === 'dia' ? 1 : 7 }, (_, i) => somarDias(inicio, i))
  if (!lista.length) return <p className="dica">Nenhum agendamento neste período.</p>
  return dias.map((d) => {
    const doDia = lista.filter((a) => diaDe(a.inicio) === d)
    if (modo === 'semana' && !doDia.length) return null
    return (
      <div key={d}>
        {modo === 'semana' && <h3>{nomeDoDia(d)}, {dataDe(d)}</h3>}
        {!doDia.length && <p className="dica">Nenhum agendamento neste dia.</p>}
        <ul className="lista">
          {doDia.map((a) => <Item key={a.id} a={a} aoMudar={aoMudar} />)}
        </ul>
      </div>
    )
  })
}

function Mes({ data, lista, aoEscolher }) {
  const primeiro = primeiroDoMes(data)
  const vazios = (deISO(primeiro).getDay() + 6) % 7
  const total = deISO(somarMeses(primeiro, 1)) - deISO(primeiro)
  const dias = Math.round(total / 86400000)
  const contagem = {}
  lista.forEach((a) => {
    if (a.status === 'confirmado') contagem[diaDe(a.inicio)] = (contagem[diaDe(a.inicio)] ?? 0) + 1
  })
  return (
    <div className="mes">
      {DIAS_SEMANA.map((n) => <strong key={n} className="mes-cab">{n.slice(0, 3)}</strong>)}
      {Array.from({ length: vazios }, (_, i) => <span key={`v${i}`} />)}
      {Array.from({ length: dias }, (_, i) => {
        const iso = somarDias(primeiro, i)
        const n = contagem[iso] ?? 0
        return (
          <button key={iso} type="button" className={`mes-dia ${n ? 'com' : ''}`}
            aria-label={`${dataDe(iso)}: ${n} agendamento(s) confirmado(s)`}
            onClick={() => aoEscolher(iso)}>
            <span>{i + 1}</span>
            {n > 0 && <small>{n}</small>}
          </button>
        )
      })}
    </div>
  )
}

function Item({ a, aoMudar }) {
  const [minutos, setMinutos] = useState(String(a.duracao_min))
  const [erro, setErro] = useState(null)
  const [ocupado, setOcupado] = useState(false)
  const [confirmando, setConfirmando] = useState(false)
  const confirmado = a.status === 'confirmado'

  // A API decide se pode (CA18, CA19, CA23); aqui só envia e mostra a resposta.
  const enviar = async (mudancas) => {
    setOcupado(true)
    setErro(null)
    setConfirmando(false)
    try {
      await api.ajustarAgendamento(a.id, mudancas)
      await aoMudar()
    } catch (e) {
      setErro(e)
    } finally {
      setOcupado(false)
    }
  }

  return (
    <li className={`cartao agendamento ${a.status}`}>
      <div className="agendamento-topo">
        <strong>{horaDe(a.inicio)}–{horaDe(a.fim)}</strong>
        <span className={`selo ${a.status}`}>{STATUS[a.status] ?? a.status}</span>
      </div>
      <div>{a.cliente.nome} · {a.cliente.telefone}</div>
      <div className="dica">
        {a.servicos.map((s) => s.nome).join(' + ')} · {duracao(a.duracao_min)}
      </div>

      {confirmado && (
        <div className="acoes">
          <form onSubmit={(e) => { e.preventDefault(); enviar({ duracao_min: Number(minutos) }) }}>
            <label>
              <span className="dica">Duração (min)</span>
              <input type="number" min="1" value={minutos} aria-label={`Duração em minutos de ${a.cliente.nome}`}
                onChange={(e) => setMinutos(e.target.value)} />
            </label>
            <button className="mini" disabled={ocupado}>Ajustar duração</button>
          </form>
          <div className="linha">
            <button type="button" className="mini" disabled={ocupado}
              onClick={() => enviar({ status: 'concluido' })}>Concluído</button>
            <button type="button" className="mini" disabled={ocupado}
              onClick={() => enviar({ status: 'nao_compareceu' })}>Não compareceu</button>
            {!confirmando
              ? <button type="button" className="mini perigo" disabled={ocupado}
                onClick={() => setConfirmando(true)}>Cancelar agendamento</button>
              : (
                <>
                  <button type="button" className="mini perigo" disabled={ocupado}
                    onClick={() => enviar({ status: 'cancelado' })}>Confirmar cancelamento</button>
                  <button type="button" className="mini" onClick={() => setConfirmando(false)}>Voltar</button>
                </>
              )}
          </div>
        </div>
      )}
      <ErroApi erro={erro} rotulos={{ duracao_min: 'Duração', status: 'Status' }} />
    </li>
  )
}
