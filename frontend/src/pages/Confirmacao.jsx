import { Link, useLocation } from 'react-router-dom'
import Alerta from '../components/Alerta'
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
        <Link className="m1-btn m1-btn--primario" to="/">Ver serviços</Link>
      </section>
    )
  }

  const total = ag.servicos.reduce((s, x) => s + Number(x.preco), 0)
  const linha = (rotulo, valor) => (
    <div className="m1-card__linha"><dt>{rotulo}</dt><dd>{valor}</dd></div>
  )

  return (
    <section>
      <h1>Agendamento confirmado.</h1>
      <p className="m1-subtitulo">Você acompanha e cancela em Meus agendamentos.</p>
      <Alerta tipo="ok" titulo={`${dataDe(ag.inicio)}, às ${horaDe(ag.inicio)}`} />
      <dl className="m1-card m1-detalhes">
        {linha('Cliente', ag.cliente)}
        {linha('Data', dataDe(ag.inicio))}
        {linha('Horário', `${horaDe(ag.inicio)} às ${horaDe(ag.fim)}`)}
        {linha('Duração', duracao(ag.duracao_min))}
        {linha('Serviços', ag.servicos.map((s) => s.nome).join(', '))}
        {linha('Total', <span className="m1-preco">{preco(total)}</span>)}
      </dl>
      <div className="m1-linha-acoes">
        <Link className="m1-btn m1-btn--primario" to="/cliente">Meus agendamentos</Link>
        <Link className="m1-btn m1-btn--secundario" to="/">Novo agendamento</Link>
      </div>
    </section>
  )
}
