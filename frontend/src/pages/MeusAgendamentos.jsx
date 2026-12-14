import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ApiError, cancelarAgendamento, listarMeusAgendamentos } from '../api'
import { dataDe, duracao, horaDe, preco, STATUS } from '../format'

// Área do cliente: UC05 (consultar) e UC06 (cancelar), só dos agendamentos do cliente logado.
// TODO(duvida-4): quem decide se ainda dá para cancelar é o back-end; a tela só mostra a resposta.

export default function MeusAgendamentos() {
  const [lista, setLista] = useState(null)
  const [erro, setErro] = useState('')
  const [aviso, setAviso] = useState('')
  const [confirmando, setConfirmando] = useState(null) // id
  const [cancelando, setCancelando] = useState(false)

  const carregar = useCallback(async () => {
    try {
      setLista(await listarMeusAgendamentos())
    } catch (e) {
      // 401 já leva ao login (AuthContext); aqui só falha de rede ou do servidor.
      if (!(e instanceof ApiError && e.status === 401)) {
        setErro('Não foi possível carregar seus agendamentos. Tente novamente em instantes.')
      }
    }
  }, [])

  useEffect(() => { carregar() }, [carregar])

  const cancelar = async (id) => {
    setCancelando(true)
    setErro('')
    setAviso('')
    try {
      const atualizado = await cancelarAgendamento(id)
      setLista((l) => l.map((a) => (a.id === id ? atualizado : a)))
      setAviso('Agendamento cancelado. O horário foi liberado.')
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) {
        setErro(e.corpo.detail ?? 'Não foi possível cancelar este agendamento.')
      } else if (e instanceof ApiError && e.status === 404) {
        setErro('Agendamento não encontrado.')
        carregar()
      } else {
        setErro('Não foi possível falar com o servidor. Tente novamente em instantes.')
      }
    } finally {
      setCancelando(false)
      setConfirmando(null)
    }
  }

  return (
    <section>
      <h1>Meus agendamentos</h1>
      {erro && <p className="alerta erro" role="alert">{erro}</p>}
      {aviso && <p className="alerta" role="status">{aviso}</p>}
      {lista === null && !erro && <p>Carregando…</p>}
      {lista?.length === 0 && (
        <p>Você ainda não tem agendamentos. <Link to="/">Ver serviços</Link></p>
      )}

      {lista?.map((ag) => {
        const total = ag.servicos.reduce((s, x) => s + Number(x.preco), 0)
        return (
          <article key={ag.id} className="cartao detalhes" aria-label={`Agendamento de ${dataDe(ag.inicio)}`}>
            <p><span>Status</span><strong>{STATUS[ag.status] ?? ag.status}</strong></p>
            <p><span>Data</span><strong>{dataDe(ag.inicio)}</strong></p>
            <p><span>Horário</span><strong>{horaDe(ag.inicio)} às {horaDe(ag.fim)}</strong></p>
            <p><span>Duração</span><strong>{duracao(ag.duracao_min)}</strong></p>
            <p><span>Serviços</span><strong>{ag.servicos.map((s) => s.nome).join(', ')}</strong></p>
            <p><span>Total</span><strong>{preco(total)}</strong></p>

            {ag.status === 'confirmado' && confirmando !== ag.id && (
              <button className="botao secundario" onClick={() => setConfirmando(ag.id)}>
                Cancelar agendamento
              </button>
            )}
            {ag.status === 'confirmado' && confirmando === ag.id && (
              <div className="alerta" role="alertdialog" aria-label="Confirmar cancelamento">
                <p>Cancelar este agendamento? Essa ação não pode ser desfeita.</p>
                <button className="botao" onClick={() => cancelar(ag.id)} disabled={cancelando}>
                  {cancelando ? 'Cancelando…' : 'Sim, cancelar'}
                </button>
                <button className="botao secundario" onClick={() => setConfirmando(null)} disabled={cancelando}>
                  Voltar
                </button>
              </div>
            )}
          </article>
        )
      })}
      <p><Link to="/">Novo agendamento</Link></p>
    </section>
  )
}
