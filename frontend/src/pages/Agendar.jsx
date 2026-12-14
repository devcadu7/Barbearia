import { useCallback, useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { ApiError, buscarDisponibilidade, criarAgendamento } from '../api'
import Servicos from '../components/Servicos'
import useServicos from '../components/useServicos'
import { useAuth } from '../auth/AuthContext'
import Alerta from '../components/Alerta'
import Vazio from '../components/Vazio'
import { dataDe, duracao, horaDe, hojeISO, somarDias } from '../format'
import { MSG_GENERICA, MSG_REDE, mensagemDoMotivo } from '../mensagens'

// Nome e telefone vêm do perfil do cliente logado; o back-end só aponta se faltarem lá.
const CAMPOS = ['servicos', 'inicio', 'nome', 'telefone']
const ROTULO = { servicos: 'Serviços', inicio: 'Horário', nome: 'Nome (perfil)', telefone: 'Telefone (perfil)' }

export default function Agendar() {
  const [params, setParams] = useSearchParams()
  const navigate = useNavigate()
  const { usuario } = useAuth()
  const { servicos, estado } = useServicos()

  const sel = (params.get('servicos') ?? '')
    .split(',').map(Number).filter(Boolean)
  const [data, setData] = useState(hojeISO())
  const [inicio, setInicio] = useState('')

  const [disp, setDisp] = useState(null) // { duracao_min, horarios }
  const [carregandoHorarios, setCarregandoHorarios] = useState(false)
  const [erroHorarios, setErroHorarios] = useState(null)
  const [enviando, setEnviando] = useState(false)
  const [erros, setErros] = useState({}) // 400: campo -> mensagens
  const [aviso, setAviso] = useState(null) // { titulo, instrucao } do 409 / falha de rede

  const chave = sel.join(',')

  // Busca os horários livres no back-end. O front não calcula nada.
  const carregarHorarios = useCallback(async () => {
    if (!chave || !data) { setDisp(null); return }
    setCarregandoHorarios(true)
    setErroHorarios(null)
    try {
      setDisp(await buscarDisponibilidade(data, chave.split(',').map(Number)))
    } catch (e) {
      setDisp(null)
      setErroHorarios(
        e instanceof ApiError && e.status === 400
          ? { titulo: 'Escolha uma data válida e serviços ativos.' }
          : MSG_REDE,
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
    setAviso(null)
    setEnviando(true)
    try {
      const ag = await criarAgendamento({ servicos: sel, inicio })
      sessionStorage.setItem('agendamento', JSON.stringify(ag)) // sobrevive ao F5
      navigate('/confirmacao', { state: { agendamento: ag } })
    } catch (e) {
      if (!(e instanceof ApiError) || e.status === 0 || e.status >= 500) {
        setAviso(MSG_REDE)
      } else if (e.status === 400) {
        setErros(e.corpo) // E1: destaca os campos
      } else if (e.status === 409) {
        // E2, E3, E4: mostra o motivo e recarrega os horários livres
        setAviso(mensagemDoMotivo(e.corpo.motivo) ?? { titulo: 'Esse horário não está mais disponível.', instrucao: 'Escolha outro horário livre abaixo.' })
        setInicio('')
        await carregarHorarios()
      } else {
        setAviso(MSG_GENERICA)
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

  const semHorario = disp && !carregandoHorarios && disp.horarios.length === 0

  return (
    <form onSubmit={enviar} noValidate>
      <h1>Agendar</h1>

      {aviso && <Alerta titulo={aviso.titulo}>{aviso.instrucao && <p>{aviso.instrucao}</p>}</Alerta>}
      {!aviso && (gerais.length > 0 || outros.length > 0) && (
        <Alerta titulo={gerais.join(' ') || 'Confira os dados informados.'} />
      )}
      {CAMPOS.some((c) => msg(c)) && (
        <Alerta titulo="Corrija os campos destacados:">
          <ul>
            {CAMPOS.filter((c) => msg(c)).map((c) => (
              <li key={c}>{ROTULO[c]}: {msg(c)}</li>
            ))}
          </ul>
        </Alerta>
      )}

      <h2>1. Serviços</h2>
      {estado === 'carregando' && <p className="m1-estado">Carregando…</p>}
      {estado === 'erro' && <Alerta titulo={MSG_REDE.titulo}><p>{MSG_REDE.instrucao}</p></Alerta>}
      {estado === 'ok' && <Servicos servicos={servicos} selecionados={sel} onAlternar={alternar} />}
      {msg('servicos') && <p className="m1-erro-campo" role="alert">{msg('servicos')}</p>}

      <h2>2. Data e horário</h2>
      <div className="m1-campo">
        <label htmlFor="data-agendamento">Data</label>
        <input id="data-agendamento" className="m1-input" type="date" value={data} min={hojeISO()}
          onChange={(e) => setData(e.target.value)} />
      </div>

      {sel.length === 0 && <p className="m1-ajuda">Escolha ao menos um serviço para ver os horários.</p>}
      {carregandoHorarios && <p className="m1-estado">Buscando horários…</p>}
      {erroHorarios && <Alerta titulo={erroHorarios.titulo}>{erroHorarios.instrucao && <p>{erroHorarios.instrucao}</p>}</Alerta>}
      {disp && !carregandoHorarios && <p className="m1-ajuda">Duração estimada: {duracao(disp.duracao_min)}</p>}
      {semHorario && (
        <Vazio acao={<button type="button" className="m1-btn m1-btn--secundario" onClick={() => setData(somarDias(data, 1))}>Ver próximo dia</button>}>
          Nenhum horário livre em {dataDe(data)}.
        </Vazio>
      )}
      {disp && !carregandoHorarios && !semHorario && (
        <div className="m1-horarios" role="radiogroup" aria-label="Horários livres"
          aria-invalid={msg('inicio') ? 'true' : undefined}>
          {disp.horarios.map((h) => (
            <button
              type="button"
              key={h}
              role="radio"
              aria-checked={inicio === h}
              className="m1-horario"
              onClick={() => { setInicio(h); setErros((e) => ({ ...e, inicio: undefined })) }}
            >
              {horaDe(h)}
            </button>
          ))}
        </div>
      )}
      {msg('inicio') && <p className="m1-erro-campo" role="alert">{msg('inicio')}</p>}

      <h2>3. Seus dados</h2>
      <p className="m1-ajuda">
        Agendando como <strong>{usuario?.nome}</strong>. Nome e telefone são os do seu perfil.
      </p>

      <button className="m1-btn m1-btn--primario" type="submit" disabled={enviando}>
        {enviando ? 'Agendando…' : 'Confirmar agendamento'}
      </button>
    </form>
  )
}
