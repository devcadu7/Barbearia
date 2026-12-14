import { ApiError } from '../api/http'
import Selo from '../components/Selo'
import { dataDe, horaDe } from '../format'
import { MSG_GENERICA, MSG_NAO_ENCONTRADO, MSG_REDE, mensagemDoMotivo } from '../mensagens'

/** Mensagens de um campo (400 do DRF). */
export const msgsCampo = (erro, campo) => {
  const v = erro instanceof ApiError && erro.status === 400 ? erro.corpo[campo] : null
  return v ? [].concat(v) : []
}

function Bloco({ titulo, instrucao, children }) {
  return (
    <div className="m1-alerta m1-alerta--erro" role="alert">
      <strong>{titulo}</strong>
      {instrucao && <p>{instrucao}</p>}
      {children}
    </div>
  )
}

/** Mostra o erro da API: 400 por campo, 409 com a lista de conflitos, 429, rede. Textos em mensagens.js. */
export default function ErroApi({ erro, rotulos = {} }) {
  if (!erro) return null
  if (!(erro instanceof ApiError)) return <Bloco {...MSG_GENERICA} />
  const { status, corpo } = erro

  if (status === 409) {
    const conflitos = corpo.conflitos ?? []
    // No barbeiro, "fora_do_horario" é o ajuste de duração.
    const motivo = corpo.motivo === 'fora_do_horario' ? 'fora_do_horario_ajuste' : corpo.motivo
    const msg = mensagemDoMotivo(motivo, { n: conflitos.length })
    return (
      <Bloco titulo={msg?.titulo ?? corpo.detail ?? 'Operação recusada.'} instrucao={msg?.instrucao}>
        {conflitos.length > 0 && (
          <ul aria-label="Agendamentos em conflito">
            {conflitos.map((c) => (
              <li key={c.id}>
                {c.cliente}: {dataDe(c.inicio)} {horaDe(c.inicio)}–{horaDe(c.fim)} <Selo status={c.status} />
              </li>
            ))}
          </ul>
        )}
      </Bloco>
    )
  }

  if (status === 400) {
    const { detail, ...campos } = corpo
    const linhas = Object.entries(campos).flatMap(([campo, v]) =>
      [].concat(v).map((m) => (campo === 'non_field_errors' ? String(m) : `${rotulos[campo] ?? campo}: ${m}`)),
    )
    if (detail) linhas.unshift(String(detail))
    return (
      <div className="m1-alerta m1-alerta--erro" role="alert">
        {linhas.length ? <ul>{linhas.map((l, i) => <li key={i}>{l}</li>)}</ul> : <strong>Confira os dados informados.</strong>}
      </div>
    )
  }

  if (status === 429) return <Bloco titulo="Muitas tentativas." instrucao="Aguarde um minuto e tente de novo." />
  if (status === 404) return <Bloco {...MSG_NAO_ENCONTRADO} />
  if (status === 403) {
    return <Bloco titulo="Sem permissão para esta operação." instrucao="Recarregue a página e tente de novo." />
  }
  return <Bloco {...MSG_REDE} />
}
