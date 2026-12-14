import Icone from './Icone'

/** Estado vazio do manual: ícone, texto e (opcional) uma ação. */
export default function Vazio({ children, acao }) {
  return (
    <div className="m1-vazio" role="status">
      <Icone />
      <p>{children}</p>
      {acao}
    </div>
  )
}
