import { duracao, preco } from '../format'

/** Lista de serviços com seleção múltipla (UC01 e passo 1 do UC04). */
export default function Servicos({ servicos, selecionados, onAlternar }) {
  return (
    <ul className="m1-lista">
      {servicos.map((s) => (
        <li key={s.id}>
          <label className="m1-card m1-opcao">
            <input type="checkbox" checked={selecionados.includes(s.id)} onChange={() => onAlternar(s.id)} />
            <span className="m1-opcao__texto">
              <strong className="m1-card__nome">{s.nome}</strong>
              {s.descricao && <span className="m1-card__meta">{s.descricao}</span>}
              <span className="m1-card__meta">{duracao(s.duracao_padrao_min)}</span>
            </span>
            <span className="m1-preco">{preco(s.preco)}</span>
          </label>
        </li>
      ))}
    </ul>
  )
}
