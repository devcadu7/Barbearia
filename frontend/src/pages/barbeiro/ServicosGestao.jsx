import { useCallback, useEffect, useState } from 'react'
import * as api from '../../api'
import Campo from '../../barbeiro/Campo'
import ErroApi from '../../barbeiro/ErroApi'
import { duracao, preco } from '../../format'

const VAZIO = { nome: '', descricao: '', preco: '', duracao_padrao_min: '' }
const ROTULOS = { nome: 'Nome', preco: 'Preço', duracao_padrao_min: 'Duração' }

export default function ServicosGestao() {
  const [servicos, setServicos] = useState(null)
  const [erroLista, setErroLista] = useState(null)
  const [erroAcao, setErroAcao] = useState(null)
  const [editando, setEditando] = useState(null) // serviço ou 'novo'

  const carregar = useCallback(async () => {
    try {
      setServicos(await api.listarServicosGestao())
      setErroLista(null)
    } catch (e) {
      setErroLista(e)
    }
  }, [])
  useEffect(() => { carregar() }, [carregar])

  const alterarAtivo = async (s, ativo) => {
    setErroAcao(null)
    try {
      if (ativo) await api.editarServico(s.id, { ativo: true })
      else await api.desativarServico(s.id)
      await carregar()
    } catch (e) {
      setErroAcao(e)
    }
  }

  return (
    <section>
      <h1>Serviços</h1>
      <ErroApi erro={erroLista} />
      <ErroApi erro={erroAcao} />
      {editando
        ? <Formulario servico={editando === 'novo' ? null : editando}
          aoSalvar={async () => { setEditando(null); await carregar() }}
          aoCancelar={() => setEditando(null)} />
        : <button type="button" className="mini" onClick={() => setEditando('novo')}>Novo serviço</button>}

      {servicos === null && !erroLista && <p className="dica">Carregando…</p>}
      <ul className="lista espaco-topo">
        {servicos?.map((s) => (
          <li key={s.id} className={`cartao servico-gestao ${s.ativo ? '' : 'inativo'}`}>
            <div className="agendamento-topo">
              <strong>{s.nome}</strong>
              <span className="preco">{preco(s.preco)}</span>
            </div>
            <div className="dica">{duracao(s.duracao_padrao_min)}{s.descricao ? ` · ${s.descricao}` : ''}</div>
            {!s.ativo && <div className="selo cancelado">Inativo</div>}
            <div className="linha">
              <button type="button" className="mini" onClick={() => setEditando(s)}>Editar</button>
              {s.ativo
                ? <button type="button" className="mini perigo" onClick={() => alterarAtivo(s, false)}>
                  Desativar
                </button>
                : <button type="button" className="mini" onClick={() => alterarAtivo(s, true)}>Reativar</button>}
            </div>
          </li>
        ))}
      </ul>
    </section>
  )
}

function Formulario({ servico, aoSalvar, aoCancelar }) {
  const [dados, setDados] = useState(
    servico
      ? {
        nome: servico.nome,
        descricao: servico.descricao,
        preco: String(servico.preco),
        duracao_padrao_min: String(servico.duracao_padrao_min),
      }
      : VAZIO,
  )
  const [erro, setErro] = useState(null)
  const [enviando, setEnviando] = useState(false)
  const mudar = (campo) => (e) => setDados({ ...dados, [campo]: e.target.value })

  const enviar = async (e) => {
    e.preventDefault()
    setEnviando(true)
    setErro(null)
    // Só ajusta a vírgula decimal do que foi digitado. Obrigatório e faixa: o back-end valida (CA14).
    const corpo = { ...dados, preco: dados.preco.replace(',', '.') }
    try {
      if (servico) await api.editarServico(servico.id, corpo)
      else await api.criarServico(corpo)
      await aoSalvar()
    } catch (err) {
      setErro(err)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <form className="cartao" onSubmit={enviar} noValidate aria-label={servico ? 'Editar serviço' : 'Novo serviço'}>
      <h2>{servico ? 'Editar serviço' : 'Novo serviço'}</h2>
      <Campo rotulo="Nome" nome="nome" erro={erro} type="text" value={dados.nome} onChange={mudar('nome')} />
      <Campo rotulo="Descrição" nome="descricao" erro={erro} type="text" value={dados.descricao}
        onChange={mudar('descricao')} />
      <Campo rotulo="Preço (R$)" nome="preco" erro={erro} type="text" inputMode="decimal" value={dados.preco}
        onChange={mudar('preco')} />
      <Campo rotulo="Duração padrão (min)" nome="duracao_padrao_min" erro={erro} type="text" inputMode="numeric"
        value={dados.duracao_padrao_min} onChange={mudar('duracao_padrao_min')} />
      <p className="dica">Mudar a duração padrão não altera agendamentos já feitos.</p>
      <ErroApi erro={erro} rotulos={ROTULOS} />
      <div className="linha">
        <button className="mini ativo" disabled={enviando}>Salvar</button>
        <button type="button" className="mini" onClick={aoCancelar}>Cancelar</button>
      </div>
    </form>
  )
}
