import { useId } from 'react'
import { msgsCampo } from './ErroApi'

/** Rótulo + entrada + mensagens do campo vindas do 400 (E1). */
export default function Campo({ rotulo, nome, erro, ajuda, ...entrada }) {
  const id = useId()
  const msgs = msgsCampo(erro, nome)
  return (
    <div className="m1-campo">
      <label htmlFor={id}>{rotulo}</label>
      <input id={id} name={nome} className="m1-input" aria-invalid={msgs.length ? 'true' : undefined}
        aria-describedby={msgs.length ? `${id}-erro` : undefined} {...entrada} />
      {ajuda && <span className="m1-ajuda">{ajuda}</span>}
      {msgs.length > 0 && (
        <span id={`${id}-erro`} className="m1-erro-campo">{msgs.map((m, i) => <span key={i}>{m} </span>)}</span>
      )}
    </div>
  )
}
