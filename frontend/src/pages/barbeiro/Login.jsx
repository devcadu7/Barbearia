import { useState } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../../barbeiro/AuthContext'
import ErroApi from '../../barbeiro/ErroApi'

export default function Login() {
  const { estado, expirou, entrar } = useAuth()
  const navigate = useNavigate()
  const local = useLocation()
  const [usuario, setUsuario] = useState('')
  const [senha, setSenha] = useState('')
  const [erro, setErro] = useState(null)
  const [enviando, setEnviando] = useState(false)

  if (estado === 'logado') return <Navigate to={local.state?.de ?? '/barbeiro'} replace />

  const enviar = async (e) => {
    e.preventDefault()
    setEnviando(true)
    setErro(null)
    try {
      await entrar(usuario, senha)
      navigate(local.state?.de ?? '/barbeiro', { replace: true })
    } catch (err) {
      setErro(err)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <form className="cartao login" onSubmit={enviar} noValidate>
      <h1>Área do barbeiro</h1>
      {expirou && <div className="alerta" role="status">Sua sessão expirou. Entre de novo.</div>}
      <label className="campo">
        Usuário
        <input type="text" name="username" autoComplete="username" value={usuario}
          onChange={(e) => setUsuario(e.target.value)} />
      </label>
      <label className="campo">
        Senha
        <input type="password" name="password" autoComplete="current-password" value={senha}
          onChange={(e) => setSenha(e.target.value)} />
      </label>
      <ErroApi erro={erro} />
      <button className="botao" disabled={enviando}>{enviando ? 'Entrando…' : 'Entrar'}</button>
    </form>
  )
}
