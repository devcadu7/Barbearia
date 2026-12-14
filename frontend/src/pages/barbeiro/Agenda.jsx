import { useCallback, useEffect, useState } from 'react'
import * as api from '../../api'
import ErroApi from '../../barbeiro/ErroApi'
import Selo from '../../components/Selo'
import Vazio from '../../components/Vazio'
import {
  DIAS_SEMANA, dataDe, deISO, duracao, horaDe, hojeISO, nomeDoDia, nomeDoMes,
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
      <div className="m1-barra">
        <div className="m1-segmento" role="group" aria-label="Visão">
          {[['dia', 'Dia'], ['semana', 'Semana'], ['mes', 'Mês']].map(([m, nome]) => (
            <button key={m} type="button" aria-pressed={modo === m} onClick={() => setModo(m)}>{nome}</button>
          ))}
        </div>
        <div className="m1-segmento" role="group" aria-label="Navegar">
          <button type="button" aria-label="Anterior" onClick={() => setData(passo(modo, data, -1))}>‹</button>
          <button type="button" onClick={() => setData(hojeISO())}>Hoje</button>
          <button type="button" aria-label="Próximo" onClick={() => setData(passo(modo, data, 1))}>›</button>
        </div>
      </div>
      <h2 aria-live="polite">{titulo(modo, data)}</h2>

      <ErroApi erro={erro} />
      {!erro && lista === null && <p className="m1-estado">Carregando…</p>}
      {lista && modo === 'mes' && <Mes data={data} lista={lista} aoEscolher={irParaDia} />}
      {lista && modo !== 'mes' && (
        <Dias modo={modo} data={data} lista={lista} aoMudar={carregar}
          aoVerSemana={() => setModo('semana')} />
      )}
    </section>
  )
}

const diaDe = (iso) => iso.slice(0, 10)

function Dias({ modo, data, lista, aoMudar, aoVerSemana }) {
  const inicio = modo === 'dia' ? data : segundaDe(data)
  const dias = Array.from({ length: modo === 'dia' ? 1 : 7 }, (_, i) => somarDias(inicio, i))
  if (!lista.length) {
    return (
      <Vazio acao={modo === 'dia'
        ? <button type="button" className="m1-btn m1-btn--secundario" onClick={aoVerSemana}>Ver semana</button>
        : null}>
        Nenhum agendamento {modo === 'dia' ? `em ${dataDe(data)}` : 'nesta semana'}.
      </Vazio>
    )
  }
  return dias.map((d) => {
    const doDia = lista.filter((a) => diaDe(a.inicio) === d)
    if (modo === 'semana' && !doDia.length) return null
    return (
      <div key={d}>
        {modo === 'semana' && <h2>{nomeDoDia(d)}, {dataDe(d)}</h2>}
        {!doDia.length && <Vazio>Nenhum agendamento em {dataDe(d)}.</Vazio>}
        <ul className="m1-lista">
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
    <div className="m1-mes">
      {DIAS_SEMANA.map((n) => <strong key={n} className="m1-mes__cab">{n.slice(0, 3)}</strong>)}
      {Array.from({ length: vazios }, (_, i) => <span key={`v${i}`} />)}
      {Array.from({ length: dias }, (_, i) => {
        const iso = somarDias(primeiro, i)
        const n = contagem[iso] ?? 0
        return (
          <button key={iso} type="button" className={`m1-mes__dia ${n ? 'm1-mes__dia--com' : ''}`}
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

  const dados = `${a.cliente.nome} · ${a.cliente.telefone}`
  return (
    <li className={`m1-card m1-item m1-item--${a.status}`}>
      <span className="m1-item__hora">{horaDe(a.inicio)}–{horaDe(a.fim)}</span>
      <div>
        <div className="m1-card__nome">{a.servicos.map((s) => s.nome).join(' + ')} · {duracao(a.duracao_min)}</div>
        <div className="m1-card__meta">{dados}</div>
      </div>
      <Selo status={a.status} />

      {confirmado && (
        <div className="m1-item__acoes">
          <form onSubmit={(e) => { e.preventDefault(); enviar({ duracao_min: Number(minutos) }) }}>
            <div className="m1-campo">
              <label htmlFor={`dur-${a.id}`}>Duração (min)</label>
              <input id={`dur-${a.id}`} className="m1-input" type="number" min="1" value={minutos}
                aria-label={`Duração em minutos de ${a.cliente.nome}`}
                onChange={(e) => setMinutos(e.target.value)} />
            </div>
            <button className="m1-btn m1-btn--secundario m1-btn--pequeno" disabled={ocupado}>Ajustar duração</button>
          </form>
          <div className="m1-linha-acoes">
            <button type="button" className="m1-btn m1-btn--primario m1-btn--pequeno" disabled={ocupado}
              onClick={() => enviar({ status: 'concluido' })}>Marcar como concluído</button>
            <button type="button" className="m1-btn m1-btn--secundario m1-btn--pequeno" disabled={ocupado}
              onClick={() => enviar({ status: 'nao_compareceu' })}>Marcar não compareceu</button>
            {!confirmando
              ? <button type="button" className="m1-btn m1-btn--perigo m1-btn--pequeno" disabled={ocupado}
                onClick={() => setConfirmando(true)}>Cancelar agendamento</button>
              : (
                <>
                  <button type="button" className="m1-btn m1-btn--perigo m1-btn--pequeno" disabled={ocupado}
                    onClick={() => enviar({ status: 'cancelado' })}>Confirmar cancelamento</button>
                  <button type="button" className="m1-btn m1-btn--secundario m1-btn--pequeno"
                    onClick={() => setConfirmando(false)}>Manter agendamento</button>
                </>
              )}
          </div>
        </div>
      )}
      <div className="m1-item__erro">
        <ErroApi erro={erro} rotulos={{ duracao_min: 'Duração', status: 'Status' }} />
      </div>
    </li>
  )
}
