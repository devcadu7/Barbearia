import { useCallback, useEffect, useState } from 'react'
import * as api from '../../api'
import Campo from '../../barbeiro/Campo'
import ErroApi from '../../barbeiro/ErroApi'
import Vazio from '../../components/Vazio'
import { duracao, preco } from '../../format'

const VAZIO = { nome: '', descricao: '', preco: '', duracao_padrao_min: '' }
const ROTULOS = { nome: 'Nome', preco: 'Preço', duracao_padrao_min: 'Duração' }

export default function ServicosGestao() {
  const [servicos, setServicos] = useState(null)
  const [erroLista, setErroLista] = useState(null)
  const [erroAcao, setErroAcao] = useState(null)
  const [editando, setEditando] = useState(null) // serviço ou 'novo'
  const [desativando, setDesativando] = useState(null) // id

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
    } finally {
      setDesativando(null)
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
        : servicos?.length !== 0 && (
          <button type="button" className="m1-btn m1-btn--primario" onClick={() => setEditando('novo')}>Novo serviço</button>
        )}

      {servicos === null && !erroLista && <p className="m1-estado">Carregando…</p>}
      {servicos?.length === 0 && (
        <Vazio acao={!editando && <button type="button" className="m1-btn m1-btn--secundario" onClick={() => setEditando('novo')}>Novo serviço</button>}>
          Nenhum serviço cadastrado. Cadastre o primeiro para os clientes poderem agendar.
        </Vazio>
      )}
      <ul className="m1-lista">
        {servicos?.map((s) => (
          <li key={s.id} className={`m1-card ${s.ativo ? '' : 'm1-card--inativo'}`}>
            <div className="m1-card__linha">
              <strong className="m1-card__nome">{s.nome}</strong>
              <span className="m1-preco">{preco(s.preco)}</span>
            </div>
            <div className="m1-card__meta">{duracao(s.duracao_padrao_min)}{s.descricao ? ` · ${s.descricao}` : ''}</div>
            {!s.ativo && <span className="m1-selo m1-selo--fechado">Inativo</span>}
            {desativando === s.id ? (
              <div className="m1-alerta m1-alerta--erro" role="alertdialog" aria-label={`Desativar ${s.nome}`}>
                <strong>Desativar {s.nome}?</strong>
                <p>Ele sai do catálogo. Agendamentos já marcados continuam.</p>
                <div className="m1-linha-acoes">
                  <button type="button" className="m1-btn m1-btn--perigo m1-btn--pequeno"
                    onClick={() => alterarAtivo(s, false)}>Desativar serviço</button>
                  <button type="button" className="m1-btn m1-btn--secundario m1-btn--pequeno"
                    onClick={() => setDesativando(null)}>Manter ativo</button>
                </div>
              </div>
            ) : (
              <div className="m1-linha-acoes">
                <button type="button" className="m1-btn m1-btn--secundario m1-btn--pequeno" onClick={() => setEditando(s)}>Editar</button>
                {s.ativo
                  ? <button type="button" className="m1-btn m1-btn--perigo m1-btn--pequeno"
                    onClick={() => setDesativando(s.id)}>Desativar serviço</button>
                  : <button type="button" className="m1-btn m1-btn--secundario m1-btn--pequeno"
                    onClick={() => alterarAtivo(s, true)}>Reativar</button>}
              </div>
            )}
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
    <form className="m1-card m1-pilha" onSubmit={enviar} noValidate aria-label={servico ? 'Editar serviço' : 'Novo serviço'}>
      <h2>{servico ? 'Editar serviço' : 'Novo serviço'}</h2>
      <Campo rotulo="Nome" nome="nome" erro={erro} type="text" value={dados.nome} onChange={mudar('nome')} />
      <Campo rotulo="Descrição" nome="descricao" erro={erro} type="text" value={dados.descricao}
        onChange={mudar('descricao')} />
      <Campo rotulo="Preço (R$)" nome="preco" erro={erro} type="text" inputMode="decimal" value={dados.preco}
        onChange={mudar('preco')} />
      <Campo rotulo="Duração padrão (min)" nome="duracao_padrao_min" erro={erro} type="text" inputMode="numeric"
        value={dados.duracao_padrao_min} onChange={mudar('duracao_padrao_min')} />
      <p className="m1-ajuda">Mudar a duração padrão não altera agendamentos já feitos.</p>
      <ErroApi erro={erro} rotulos={ROTULOS} />
      <div className="m1-linha-acoes">
        <button className="m1-btn m1-btn--primario" disabled={enviando}>Salvar serviço</button>
        <button type="button" className="m1-btn m1-btn--secundario" onClick={aoCancelar}>Cancelar</button>
      </div>
    </form>
  )
}
