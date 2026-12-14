import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ApiError, cancelarAgendamento, listarMeusAgendamentos } from '../api'
import Alerta from '../components/Alerta'
import Selo from '../components/Selo'
import Vazio from '../components/Vazio'
import { dataDe, duracao, horaDe, preco } from '../format'
import { MSG_NAO_ENCONTRADO, MSG_REDE, mensagemDoMotivo } from '../mensagens'

// Área do cliente: UC05 (consultar) e UC06 (cancelar), só dos agendamentos do cliente logado.
// TODO(duvida-4): quem decide se ainda dá para cancelar é o back-end; a tela só mostra a resposta.

export default function MeusAgendamentos() {
  const [lista, setLista] = useState(null)
  const [erro, setErro] = useState(null) // { titulo, instrucao }
  const [aviso, setAviso] = useState('')
  const [confirmando, setConfirmando] = useState(null) // id
  const [cancelando, setCancelando] = useState(false)

  const carregar = useCallback(async () => {
    try {
      setLista(await listarMeusAgendamentos())
    } catch (e) {
      // 401 já leva ao login (AuthContext); aqui só falha de rede ou do servidor.
      if (!(e instanceof ApiError && e.status === 401)) setErro(MSG_REDE)
    }
  }, [])

  useEffect(() => { carregar() }, [carregar])

  const cancelar = async (id) => {
    setCancelando(true)
    setErro(null)
    setAviso('')
    try {
      const atualizado = await cancelarAgendamento(id)
      setLista((l) => l.map((a) => (a.id === id ? atualizado : a)))
      setAviso('Agendamento cancelado. O horário foi liberado.')
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) {
        // TODO(duvida-4): o prazo vem do back-end (detail); a tela não fixa número.
        const m = mensagemDoMotivo(e.corpo.motivo)
        setErro(e.corpo.detail
          ? { titulo: e.corpo.detail }
          : m ?? { titulo: 'Não foi possível cancelar este agendamento.' })
      } else if (e instanceof ApiError && e.status === 404) {
        setErro(MSG_NAO_ENCONTRADO)
        carregar()
      } else {
        setErro(MSG_REDE)
      }
    } finally {
      setCancelando(false)
      setConfirmando(null)
    }
  }

  return (
    <section>
      <h1>Meus agendamentos</h1>
      {erro && <Alerta titulo={erro.titulo}>{erro.instrucao && <p>{erro.instrucao}</p>}</Alerta>}
      {aviso && <Alerta tipo="ok" titulo={aviso} />}
      {lista === null && !erro && <p className="m1-estado">Carregando…</p>}
      {lista?.length === 0 && (
        <Vazio acao={<Link className="m1-btn m1-btn--secundario" to="/">Ver serviços</Link>}>
          Você ainda não tem agendamentos.
        </Vazio>
      )}

      <div className="m1-pilha">
        {lista?.map((ag) => {
          const total = ag.servicos.reduce((s, x) => s + Number(x.preco), 0)
          const linha = (rotulo, valor) => <div className="m1-card__linha"><dt>{rotulo}</dt><dd>{valor}</dd></div>
          return (
            <article key={ag.id} className="m1-card" aria-label={`Agendamento de ${dataDe(ag.inicio)}`}>
              <dl className="m1-detalhes">
                {linha('Status', <Selo status={ag.status} />)}
                {linha('Data', dataDe(ag.inicio))}
                {linha('Horário', `${horaDe(ag.inicio)} às ${horaDe(ag.fim)}`)}
                {linha('Duração', duracao(ag.duracao_min))}
                {linha('Serviços', ag.servicos.map((s) => s.nome).join(', '))}
                {linha('Total', <span className="m1-preco">{preco(total)}</span>)}
              </dl>

              {ag.status === 'confirmado' && confirmando !== ag.id && (
                <div className="m1-linha-acoes">
                  <button type="button" className="m1-btn m1-btn--perigo" onClick={() => setConfirmando(ag.id)}>
                    Cancelar agendamento
                  </button>
                </div>
              )}
              {ag.status === 'confirmado' && confirmando === ag.id && (
                <div className="m1-alerta m1-alerta--erro" role="alertdialog" aria-label="Confirmar cancelamento">
                  <strong>Cancelar o agendamento de {dataDe(ag.inicio)}, às {horaDe(ag.inicio)}?</strong>
                  <p>O horário volta a ficar livre para outros clientes.</p>
                  <div className="m1-linha-acoes">
                    <button type="button" className="m1-btn m1-btn--perigo" onClick={() => cancelar(ag.id)} disabled={cancelando}>
                      {cancelando ? 'Cancelando…' : 'Cancelar agendamento'}
                    </button>
                    <button type="button" className="m1-btn m1-btn--secundario" onClick={() => setConfirmando(null)} disabled={cancelando}>
                      Manter agendamento
                    </button>
                  </div>
                </div>
              )}
            </article>
          )
        })}
      </div>
      <p><Link className="m1-link" to="/">Novo agendamento</Link></p>
    </section>
  )
}
