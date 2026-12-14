import { ApiError } from '../api/http'
import { dataDe, horaDe, STATUS } from '../format'

// Textos de apoio por motivo. A mensagem do back-end (`detail`) tem prioridade.
const MOTIVOS = {
  conflito_com_agendamentos: 'Há agendamentos confirmados nesse período.',
  conflito_com_agendamento: 'A nova duração invade outro agendamento.',
  agendamentos_fora_do_expediente: 'Há agendamentos confirmados fora do novo expediente.',
  fora_do_horario: 'A nova duração passa do fechamento ou invade um período bloqueado.',
  nao_compareceu_antes_do_inicio: 'Não comparecimento só pode ser marcado depois do início.',
  concluido_antes_do_inicio: 'Só dá para concluir depois do horário de início.',
  agendamento_nao_confirmado: 'Só agendamento confirmado pode ser alterado.',
}

/** Mensagens de um campo (400 do DRF). */
export const msgsCampo = (erro, campo) => {
  const v = erro instanceof ApiError && erro.status === 400 ? erro.corpo[campo] : null
  return v ? [].concat(v) : []
}

/** Mostra o erro da API: 400 por campo, 409 com a lista de conflitos, 429, rede. */
export default function ErroApi({ erro, rotulos = {} }) {
  if (!erro) return null
  if (!(erro instanceof ApiError)) {
    return <div className="alerta erro" role="alert">Algo deu errado. Tente novamente.</div>
  }
  const { status, corpo } = erro

  if (status === 409) {
    const conflitos = corpo.conflitos ?? []
    return (
      <div className="alerta erro" role="alert">
        <strong>{corpo.detail ?? MOTIVOS[corpo.motivo] ?? 'Operação recusada.'}</strong>
        {conflitos.length > 0 && (
          <ul aria-label="Agendamentos em conflito">
            {conflitos.map((c) => (
              <li key={c.id}>
                {c.cliente}: {dataDe(c.inicio)} {horaDe(c.inicio)}–{horaDe(c.fim)} ({STATUS[c.status] ?? c.status})
              </li>
            ))}
          </ul>
        )}
      </div>
    )
  }

  if (status === 400) {
    const { detail, ...campos } = corpo
    const linhas = Object.entries(campos).flatMap(([campo, v]) =>
      [].concat(v).map((m) => (campo === 'non_field_errors' ? String(m) : `${rotulos[campo] ?? campo}: ${m}`)),
    )
    if (detail) linhas.unshift(String(detail))
    return (
      <div className="alerta erro" role="alert">
        {linhas.length ? (
          <ul>{linhas.map((l, i) => <li key={i}>{l}</li>)}</ul>
        ) : 'Dados inválidos.'}
      </div>
    )
  }

  const texto =
    status === 429 ? 'Muitas tentativas. Aguarde um minuto e tente de novo.'
      : status === 0 ? corpo.detail
        : status === 404 ? 'Não encontrado. Recarregue a página.'
          : status === 403 ? 'Sem permissão para esta operação. Recarregue a página e tente de novo.'
            : 'Erro no servidor. Tente novamente.'
  return <div className="alerta erro" role="alert">{texto}</div>
}
