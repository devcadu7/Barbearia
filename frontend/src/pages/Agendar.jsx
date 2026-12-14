import { useCallback, useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { ApiError, buscarDisponibilidade, criarAgendamento } from '../api'
import Servicos from '../components/Servicos'
import useServicos from '../components/useServicos'
import { duracao, horaDe, hojeISO, motivoTexto } from '../format'

const CAMPOS = ['servicos', 'inicio', 'nome', 'telefone']
const ROTULO = { servicos: 'Serviços', inicio: 'Horário', nome: 'Nome', telefone: 'Telefone' }

export default function Agendar() {
  const [params, setParams] = useSearchParams()
  const navigate = useNavigate()
  const { servicos, estado } = useServicos()

  const sel = (params.get('servicos') ?? '')
    .split(',').map(Number).filter(Boolean)
  const [data, setData] = useState(hojeISO())
  const [inicio, setInicio] = useState('')
  const [nome, setNome] = useState('')
  const [telefone, setTelefone] = useState('')

  const [disp, setDisp] = useState(null) // { duracao_min, horarios }
  const [carregandoHorarios, setCarregandoHorarios] = useState(false)
  const [erroHorarios, setErroHorarios] = useState('')
  const [enviando, setEnviando] = useState(false)
  const [erros, setErros] = useState({}) // 400: campo -> mensagens
  const [aviso, setAviso] = useState('') // 409 / falha de rede

  const chave = sel.join(',')

  // Busca os horários livres no back-end. O front não calcula nada.
  const carregarHorarios = useCallback(async () => {
    if (!chave || !data) { setDisp(null); return }
    setCarregandoHorarios(true)
    setErroHorarios('')
    try {
      setDisp(await buscarDisponibilidade(data, chave.split(',').map(Number)))
    } catch (e) {
      setDisp(null)
      setErroHorarios(
        e instanceof ApiError && e.status === 400
          ? 'Escolha uma data válida e serviços ativos.'
          : 'Não foi possível carregar os horários. Tente novamente.',
      )
    } finally {
      setCarregandoHorarios(false)
    }
  }, [chave, data])

  useEffect(() => {
    setInicio('')
    carregarHorarios()
  }, [carregarHorarios])

  const alternar = (id) => {
    const novo = sel.includes(id) ? sel.filter((x) => x !== id) : [...sel, id]
    setParams(novo.length ? { servicos: novo.join(',') } : {}, { replace: true })
    setErros((e) => ({ ...e, servicos: undefined }))
  }

  async function enviar(ev) {
    ev.preventDefault()
    setErros({})
    setAviso('')
    setEnviando(true)
    try {
      const ag = await criarAgendamento({ servicos: sel, inicio, nome, telefone })
      sessionStorage.setItem('agendamento', JSON.stringify(ag)) // sobrevive ao F5
      navigate('/confirmacao', { state: { agendamento: ag } })
    } catch (e) {
      if (!(e instanceof ApiError) || e.status === 0 || e.status >= 500) {
        setAviso('Não foi possível concluir o agendamento agora. Tente novamente.')
      } else if (e.status === 400) {
        setErros(e.corpo) // E1: destaca os campos
      } else if (e.status === 409) {
        // E2, E3, E4: mostra o motivo e recarrega os horários livres
        setAviso(motivoTexto(e.corpo.motivo))
        setInicio('')
        await carregarHorarios()
      } else {
        setAviso('Algo deu errado. Tente novamente.')
      }
    } finally {
      setEnviando(false)
    }
  }

  const msg = (campo) => (erros[campo] ?? []).join(' ')
  const gerais = [].concat(erros.non_field_errors ?? [], erros.detail ?? [])
  const outros = Object.keys(erros).filter(
    (k) => !CAMPOS.includes(k) && k !== 'non_field_errors' && k !== 'detail',
  )

  return (
    <form onSubmit={enviar} noValidate>
      <h1>Agendar</h1>

      {(aviso || gerais.length > 0 || outros.length > 0) && (
        <p className="alerta erro" role="alert">
          {aviso || gerais.join(' ') || 'Confira os dados informados.'}
        </p>
      )}
      {CAMPOS.some((c) => msg(c)) && (
        <div className="alerta erro" role="alert">
          Corrija os campos destacados:
          <ul>
            {CAMPOS.filter((c) => msg(c)).map((c) => (
              <li key={c}>{ROTULO[c]}: {msg(c)}</li>
            ))}
          </ul>
        </div>
      )}

      <h2>1. Serviços</h2>
      {estado === 'carregando' && <p>Carregando…</p>}
      {estado === 'erro' && <p className="alerta erro" role="alert">Não foi possível carregar os serviços.</p>}
      {estado === 'ok' && (
        <div className={msg('servicos') ? 'campo-erro' : ''}>
          <Servicos servicos={servicos} selecionados={sel} onAlternar={alternar} />
        </div>
      )}
      {msg('servicos') && <p className="msg-erro">{msg('servicos')}</p>}

      <h2>2. Data e horário</h2>
      <label className="campo">
        Data
        <input
          type="date"
          value={data}
          min={hojeISO()}
          onChange={(e) => setData(e.target.value)}
        />
      </label>

      {sel.length === 0 && <p className="dica">Escolha ao menos um serviço para ver os horários.</p>}
      {carregandoHorarios && <p>Buscando horários…</p>}
      {erroHorarios && <p className="alerta erro" role="alert">{erroHorarios}</p>}
      {disp && !carregandoHorarios && (
        <>
          <p className="dica">Duração estimada: {duracao(disp.duracao_min)}</p>
          {disp.horarios.length === 0 ? (
            <p className="alerta">Não há horários livres nesse dia. Tente outra data.</p>
          ) : (
            <div className={`grade ${msg('inicio') ? 'campo-erro' : ''}`} role="radiogroup" aria-label="Horários livres">
              {disp.horarios.map((h) => (
                <button
                  type="button"
                  key={h}
                  role="radio"
                  aria-checked={inicio === h}
                  className={`horario ${inicio === h ? 'marcado' : ''}`}
                  onClick={() => { setInicio(h); setErros((e) => ({ ...e, inicio: undefined })) }}
                >
                  {horaDe(h)}
                </button>
              ))}
            </div>
          )}
        </>
      )}
      {msg('inicio') && <p className="msg-erro">{msg('inicio')}</p>}

      <h2>3. Seus dados</h2>
      <label className="campo">
        Nome
        <input
          value={nome}
          autoComplete="name"
          aria-invalid={!!msg('nome')}
          className={msg('nome') ? 'campo-erro' : ''}
          onChange={(e) => setNome(e.target.value)}
        />
        {msg('nome') && <span className="msg-erro">{msg('nome')}</span>}
      </label>
      <label className="campo">
        Telefone
        <input
          type="tel"
          inputMode="tel"
          value={telefone}
          autoComplete="tel"
          aria-invalid={!!msg('telefone')}
          className={msg('telefone') ? 'campo-erro' : ''}
          onChange={(e) => setTelefone(e.target.value)}
        />
        {msg('telefone') && <span className="msg-erro">{msg('telefone')}</span>}
      </label>

      <div className="barra-fixa">
        <button className="botao" type="submit" disabled={enviando}>
          {enviando ? 'Agendando…' : 'Confirmar agendamento'}
        </button>
      </div>
    </form>
  )
}
