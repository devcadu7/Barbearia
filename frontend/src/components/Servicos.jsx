import { duracao, preco } from '../format'

/** Lista de serviços com seleção múltipla (UC01 e passo 1 do UC04). */
export default function Servicos({ servicos, selecionados, onAlternar }) {
  return (
    <ul className="lista">
      {servicos.map((s) => {
        const marcado = selecionados.includes(s.id)
        return (
          <li key={s.id}>
            <label className={`cartao servico ${marcado ? 'marcado' : ''}`}>
              <input
                type="checkbox"
                checked={marcado}
                onChange={() => onAlternar(s.id)}
              />
              <span className="servico-info">
                <strong>{s.nome}</strong>
                {s.descricao && <small>{s.descricao}</small>}
                <small>{duracao(s.duracao_padrao_min)}</small>
              </span>
              <span className="preco">{preco(s.preco)}</span>
            </label>
          </li>
        )
      })}
    </ul>
  )
}
