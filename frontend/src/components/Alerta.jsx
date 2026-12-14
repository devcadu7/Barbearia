/** Alerta do manual. tipo: 'erro' (role=alert), 'ok' ou 'info' (role=status). */
export default function Alerta({ tipo = 'erro', titulo, children }) {
  return (
    <div className={`m1-alerta m1-alerta--${tipo}`} role={tipo === 'erro' ? 'alert' : 'status'}>
      {titulo && <strong>{titulo}</strong>}
      {children}
    </div>
  )
}
