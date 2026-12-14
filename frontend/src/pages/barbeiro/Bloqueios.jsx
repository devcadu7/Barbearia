import { useCallback, useEffect, useState } from 'react'
import * as api from '../../api'
import Campo from '../../barbeiro/Campo'
import ErroApi from '../../barbeiro/ErroApi'
import { dataDe, horaDe } from '../../format'

const ROTULOS = { inicio: 'Início', fim: 'Fim', motivo: 'Motivo' }

export default function Bloqueios() {
  const [lista, setLista] = useState(null)
  const [erroLista, setErroLista] = useState(null)
  const [erroAcao, setErroAcao] = useState(null)
  const [dados, setDados] = useState({ inicio: '', fim: '', motivo: '' })
  const [erro, setErro] = useState(null)
  const [enviando, setEnviando] = useState(false)

  const carregar = useCallback(async () => {
    try {
      setLista(await api.listarBloqueios())
      setErroLista(null)
    } catch (e) {
      setErroLista(e)
    }
  }, [])
  useEffect(() => { carregar() }, [carregar])

  const mudar = (campo) => (e) => setDados({ ...dados, [campo]: e.target.value })

  const criar = async (e) => {
    e.preventDefault()
    setEnviando(true)
    setErro(null)
    try {
      // datetime-local manda "AAAA-MM-DDTHH:MM", sem fuso: a API usa o fuso da barbearia.
      await api.criarBloqueio({ inicio: dados.inicio, fim: dados.fim, motivo: dados.motivo })
      setDados({ inicio: '', fim: '', motivo: '' })
      await carregar()
    } catch (err) {
      setErro(err) // 409 (CA17): lista os agendamentos em conflito; nada é cancelado
    } finally {
      setEnviando(false)
    }
  }

  const remover = async (id) => {
    setErroAcao(null)
    try {
      await api.removerBloqueio(id)
      await carregar()
    } catch (e) {
      setErroAcao(e)
    }
  }

  return (
    <section>
      <h1>Bloqueios</h1>
      <form className="cartao" onSubmit={criar} noValidate aria-label="Novo bloqueio">
        <h2>Bloquear período</h2>
        <Campo rotulo="Início" nome="inicio" erro={erro} type="datetime-local" value={dados.inicio}
          onChange={mudar('inicio')} />
        <Campo rotulo="Fim" nome="fim" erro={erro} type="datetime-local" value={dados.fim} onChange={mudar('fim')} />
        <Campo rotulo="Motivo (opcional)" nome="motivo" erro={erro} type="text" value={dados.motivo}
          onChange={mudar('motivo')} />
        <p className="dica">
          Se houver agendamento confirmado no período, o bloqueio é recusado. Cancele os agendamentos na
          agenda e bloqueie de novo.
        </p>
        <ErroApi erro={erro} rotulos={ROTULOS} />
        <button className="mini ativo" disabled={enviando}>Bloquear</button>
      </form>

      <h2>Períodos bloqueados</h2>
      <ErroApi erro={erroLista} />
      <ErroApi erro={erroAcao} />
      {lista === null && !erroLista && <p className="dica">Carregando…</p>}
      {lista?.length === 0 && <p className="dica">Nenhum bloqueio cadastrado.</p>}
      <ul className="lista">
        {lista?.map((b) => (
          <li key={b.id} className="cartao">
            <div className="agendamento-topo">
              <strong>{dataDe(b.inicio)} {horaDe(b.inicio)} → {dataDe(b.fim)} {horaDe(b.fim)}</strong>
              <button type="button" className="mini perigo" onClick={() => remover(b.id)}
                aria-label={`Remover bloqueio de ${dataDe(b.inicio)} ${horaDe(b.inicio)}`}>Remover</button>
            </div>
            {b.motivo && <div className="dica">{b.motivo}</div>}
          </li>
        ))}
      </ul>
    </section>
  )
}
