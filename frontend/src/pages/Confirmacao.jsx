import { Link, useLocation } from 'react-router-dom'
import { dataDe, duracao, horaDe, preco } from '../format'

function lerSalvo() {
  try {
    return JSON.parse(sessionStorage.getItem('agendamento'))
  } catch {
    return null
  }
}

export default function Confirmacao() {
  const { state } = useLocation()
  const ag = state?.agendamento ?? lerSalvo()

  if (!ag) {
    return (
      <section>
        <p>Nenhum agendamento para mostrar.</p>
        <Link className="botao" to="/">Ver serviços</Link>
      </section>
    )
  }

  const total = ag.servicos.reduce((s, x) => s + Number(x.preco), 0)

  return (
    <section>
      <h1>Agendamento confirmado ✔</h1>
      <div className="cartao detalhes">
        <p><span>Cliente</span><strong>{ag.cliente}</strong></p>
        <p><span>Data</span><strong>{dataDe(ag.inicio)}</strong></p>
        <p><span>Horário</span><strong>{horaDe(ag.inicio)} às {horaDe(ag.fim)}</strong></p>
        <p><span>Duração</span><strong>{duracao(ag.duracao_min)}</strong></p>
        <p><span>Serviços</span><strong>{ag.servicos.map((s) => s.nome).join(', ')}</strong></p>
        <p><span>Total</span><strong>{preco(total)}</strong></p>
      </div>
      <div className="cartao codigo">
        <span>Seu código</span>
        <code>{ag.codigo}</code>
        <small>Guarde este código: é a única forma de consultar ou cancelar o agendamento.</small>
      </div>
      <Link className="botao secundario" to="/">Novo agendamento</Link>
    </section>
  )
}
