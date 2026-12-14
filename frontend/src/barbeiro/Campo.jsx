import { msgsCampo } from './ErroApi'

/** Rótulo + entrada + mensagens do campo vindas do 400 (E1). */
export default function Campo({ rotulo, nome, erro, ...entrada }) {
  const msgs = msgsCampo(erro, nome)
  return (
    <label className="campo">
      {rotulo}
      <input name={nome} className={msgs.length ? 'campo-erro' : undefined} {...entrada} />
      {msgs.map((m, i) => <span key={i} className="msg-erro">{m}</span>)}
    </label>
  )
}
