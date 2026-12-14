import { useState } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { casaDoPapel } from '../auth/RequireAuth'
import ErroApi from '../barbeiro/ErroApi'

// Login único: barbeiro e cliente entram por aqui. O papel vem do back-end e decide o destino.
export default function Login() {
  const { estado, usuario: logado, expirou, entrar } = useAuth()
  const navigate = useNavigate()
  const local = useLocation()
  const [usuario, setUsuario] = useState('')
  const [senha, setSenha] = useState('')
  const [erro, setErro] = useState(null)
  const [enviando, setEnviando] = useState(false)

  // `de` é para onde a pessoa queria ir. Se for da área do outro papel, o RequireAuth
  // manda para a casa do papel dela.
  const destino = (papel) => local.state?.de ?? casaDoPapel(papel)

  if (estado === 'logado') return <Navigate to={destino(logado?.papel)} replace />

  const enviar = async (e) => {
    e.preventDefault()
    setEnviando(true)
    setErro(null)
    try {
      const u = await entrar(usuario, senha)
      navigate(destino(u.papel), { replace: true })
    } catch (err) {
      setErro(err)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <form className="cartao login" onSubmit={enviar} noValidate>
      <h1>Entrar</h1>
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
