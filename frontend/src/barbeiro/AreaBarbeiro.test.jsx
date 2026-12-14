import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import App from '../App'
import { AuthProvider } from '../auth/AuthContext'

// Simula o back-end no nível do fetch: exercita http.js (sessão, CSRF, 401) de verdade.
// 2026-12-14 é segunda-feira.
const BARBEIRO = { username: 'barbeiro', nome: 'Zé', papel: 'barbeiro' }
const CLIENTE = { username: 'cliente123', nome: 'Cliente Demo', papel: 'cliente' }
let rotas
let chamadas

const resposta = (status, corpo) => ({
  ok: status >= 200 && status < 300,
  status,
  json: async () => {
    if (corpo === undefined) throw new Error('sem corpo')
    return corpo
  },
})

const AGENDAMENTO = {
  id: 7,
  cliente: { nome: 'João', telefone: '11999999999' },
  servicos: [{ id: 1, nome: 'Corte', preco: '40.00' }],
  inicio: '2026-12-14T14:00:00-03:00',
  fim: '2026-12-14T14:40:00-03:00',
  duracao_min: 40,
  status: 'confirmado',
}

const CONFLITO = {
  motivo: 'conflito_com_agendamentos',
  detail: 'Há agendamentos confirmados nesse período. Cancele-os antes de bloquear.',
  conflitos: [
    { id: 9, cliente: 'Maria', inicio: '2026-12-14T12:15:00-03:00', fim: '2026-12-14T12:45:00-03:00', status: 'confirmado' },
  ],
}

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(new Date(2026, 11, 14, 12, 0))
  chamadas = []
  rotas = {
    'GET /api/auth/csrf/': () => resposta(200, { csrfToken: 'tok' }),
    'GET /api/auth/me/': () => resposta(200, BARBEIRO),
    'GET /api/agenda/': () => resposta(200, [AGENDAMENTO]),
  }
  vi.stubGlobal('fetch', vi.fn(async (url, opcoes = {}) => {
    const chave = `${opcoes.method ?? 'GET'} ${url.pathname}`
    chamadas.push({ chave, url, opcoes, corpo: opcoes.body ? JSON.parse(opcoes.body) : undefined })
    const rota = rotas[chave]
    if (!rota) throw new Error(`rota não simulada: ${chave}`)
    return rota(url, opcoes)
  }))
})

afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

const abrir = (caminho) =>
  render(
    <MemoryRouter initialEntries={[caminho]}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </MemoryRouter>,
  )

const chamou = (chave) => chamadas.filter((c) => c.chave === chave)

test('CA20: sem sessão, a área do barbeiro redireciona ao login e não pede a agenda', async () => {
  rotas['GET /api/auth/me/'] = () => resposta(401, { detail: 'Credenciais não fornecidas.' })
  abrir('/barbeiro')
  expect(await screen.findByRole('heading', { name: 'Entrar' })).toBeTruthy()
  expect(screen.getByRole('button', { name: 'Entrar' })).toBeTruthy()
  expect(chamou('GET /api/agenda/')).toHaveLength(0)
})

test('CA20: cada tela do barbeiro, sem sessão, cai no login', async () => {
  rotas['GET /api/auth/me/'] = () => resposta(401, {})
  for (const caminho of ['/barbeiro/servicos', '/barbeiro/funcionamento', '/barbeiro/bloqueios']) {
    const { unmount } = abrir(caminho)
    expect(await screen.findByRole('button', { name: 'Entrar' })).toBeTruthy()
    unmount()
  }
})

test('login envia o token CSRF e as credenciais da sessão, depois mostra a agenda', async () => {
  let logado = false
  rotas['GET /api/auth/me/'] = () => (logado ? resposta(200, BARBEIRO) : resposta(401, {}))
  rotas['POST /api/auth/login/'] = () => { logado = true; return resposta(200, BARBEIRO) }
  abrir('/barbeiro')
  await screen.findByRole('button', { name: 'Entrar' })

  fireEvent.change(screen.getByLabelText('Usuário'), { target: { value: 'barbeiro' } })
  fireEvent.change(screen.getByLabelText('Senha'), { target: { value: 'barbeiro123' } })
  fireEvent.click(screen.getByRole('button', { name: 'Entrar' }))

  expect(await screen.findByRole('heading', { name: 'Agenda' })).toBeTruthy()
  const [login] = chamou('POST /api/auth/login/')
  expect(login.opcoes.headers['X-CSRFToken']).toBe('tok')
  expect(login.opcoes.credentials).toBe('include')
  expect(login.corpo).toEqual({ username: 'barbeiro', password: 'barbeiro123' })
})

test('login inválido mostra a mensagem do back-end e continua no login', async () => {
  rotas['GET /api/auth/me/'] = () => resposta(401, {})
  rotas['POST /api/auth/login/'] = () => resposta(400, { detail: 'Usuário ou senha inválidos.' })
  abrir('/login')
  await screen.findByRole('button', { name: 'Entrar' })
  fireEvent.click(screen.getByRole('button', { name: 'Entrar' }))
  expect(await screen.findByText('Usuário ou senha inválidos.')).toBeTruthy()
})

test('sessão expirada (401) em qualquer chamada volta ao login com aviso', async () => {
  abrir('/barbeiro')
  await screen.findByText(/João/)
  rotas['GET /api/agenda/'] = () => resposta(401, { detail: 'Credenciais não fornecidas.' })
  fireEvent.click(screen.getByRole('button', { name: 'Próximo' }))
  expect(await screen.findByRole('button', { name: 'Entrar' })).toBeTruthy()
  expect(screen.getByText(/sessão expirou/i)).toBeTruthy()
})

test('sair chama o logout e volta ao login', async () => {
  rotas['POST /api/auth/logout/'] = () => resposta(204)
  abrir('/barbeiro')
  await screen.findByText(/João/)
  fireEvent.click(screen.getByRole('button', { name: 'Sair' }))
  expect(await screen.findByRole('button', { name: 'Entrar' })).toBeTruthy()
  expect(chamou('POST /api/auth/logout/')[0].opcoes.headers['X-CSRFToken']).toBe('tok')
})

test('CA12: visão semanal pede segunda a segunda e mostra horário, cliente, serviço e duração', async () => {
  abrir('/barbeiro')
  await screen.findByText(/João/)
  fireEvent.click(screen.getByRole('button', { name: 'Semana' }))
  await waitFor(() => expect(chamou('GET /api/agenda/')).toHaveLength(2))
  const { url } = chamou('GET /api/agenda/')[1]
  expect(url.searchParams.get('inicio')).toBe('2026-12-14')
  expect(url.searchParams.get('fim')).toBe('2026-12-21')
  expect(screen.getByText('14:00–14:40')).toBeTruthy()
  expect(screen.getByText(/João · 11999999999/)).toBeTruthy()
  expect(screen.getByText(/Corte · 40 min/)).toBeTruthy()
})

test('visão mensal mostra a contagem por dia e abre o dia ao clicar', async () => {
  abrir('/barbeiro')
  await screen.findByText(/João/)
  fireEvent.click(screen.getByRole('button', { name: 'Mês' }))
  const dia = await screen.findByRole('button', { name: '14/12/2026: 1 agendamento(s) confirmado(s)' })
  fireEvent.click(dia)
  expect(await screen.findByText('14:00–14:40')).toBeTruthy()
  expect(chamou('GET /api/agenda/').at(-1).url.searchParams.get('inicio')).toBe('2026-12-14')
})

test('CA18: ajustar duração envia PATCH e recarrega a agenda', async () => {
  rotas['PATCH /api/agendamentos/7/'] = () => resposta(200, { ...AGENDAMENTO, duracao_min: 60 })
  abrir('/barbeiro')
  await screen.findByText(/João/)
  fireEvent.change(screen.getByLabelText('Duração em minutos de João'), { target: { value: '60' } })
  fireEvent.click(screen.getByRole('button', { name: 'Ajustar duração' }))
  await waitFor(() => expect(chamou('PATCH /api/agendamentos/7/')).toHaveLength(1))
  expect(chamou('PATCH /api/agendamentos/7/')[0].corpo).toEqual({ duracao_min: 60 })
  await waitFor(() => expect(chamou('GET /api/agenda/')).toHaveLength(2))
})

test('CA19: 409 ao ajustar duração mostra o aviso e a lista de conflitos', async () => {
  rotas['PATCH /api/agendamentos/7/'] = () =>
    resposta(409, {
      motivo: 'conflito_com_agendamento',
      detail: 'A nova duração invade outro agendamento. Nada foi alterado nem movido.',
      conflitos: [{ id: 8, cliente: 'Maria', inicio: '2026-12-14T15:00:00-03:00', fim: '2026-12-14T15:30:00-03:00', status: 'confirmado' }],
    })
  abrir('/barbeiro')
  await screen.findByText(/João/)
  fireEvent.change(screen.getByLabelText('Duração em minutos de João'), { target: { value: '70' } })
  fireEvent.click(screen.getByRole('button', { name: 'Ajustar duração' }))
  expect(await screen.findByText(/invade outro agendamento/)).toBeTruthy()
  const lista = screen.getByRole('list', { name: 'Agendamentos em conflito' })
  expect(within(lista).getByText(/Maria: 14\/12\/2026 15:00–15:30/)).toBeTruthy()
})

test('CA23: 409 ao marcar não compareceu antes do início mostra o motivo', async () => {
  rotas['PATCH /api/agendamentos/7/'] = () =>
    resposta(409, {
      motivo: 'nao_compareceu_antes_do_inicio',
      detail: 'Não comparecimento só pode ser marcado depois do horário de início.',
    })
  abrir('/barbeiro')
  await screen.findByText(/João/)
  fireEvent.click(screen.getByRole('button', { name: 'Marcar não compareceu' }))
  expect(await screen.findByText(/só pode ser marcado depois do início/)).toBeTruthy()
  expect(chamou('PATCH /api/agendamentos/7/')[0].corpo).toEqual({ status: 'nao_compareceu' })
})

test('marcar concluído envia o status; cancelar pede confirmação antes', async () => {
  rotas['PATCH /api/agendamentos/7/'] = () => resposta(200, { ...AGENDAMENTO, status: 'concluido' })
  abrir('/barbeiro')
  await screen.findByText(/João/)

  fireEvent.click(screen.getByRole('button', { name: 'Cancelar agendamento' }))
  expect(chamou('PATCH /api/agendamentos/7/')).toHaveLength(0)
  fireEvent.click(screen.getByRole('button', { name: 'Confirmar cancelamento' }))
  await waitFor(() => expect(chamou('PATCH /api/agendamentos/7/')).toHaveLength(1))
  expect(chamou('PATCH /api/agendamentos/7/')[0].corpo).toEqual({ status: 'cancelado' })

  fireEvent.click(screen.getByRole('button', { name: 'Marcar como concluído' }))
  await waitFor(() => expect(chamou('PATCH /api/agendamentos/7/')).toHaveLength(2))
  expect(chamou('PATCH /api/agendamentos/7/')[1].corpo).toEqual({ status: 'concluido' })
})

test('CA17: 409 ao bloquear mostra a lista dos agendamentos em conflito', async () => {
  rotas['GET /api/bloqueios/'] = () => resposta(200, [])
  rotas['POST /api/bloqueios/'] = () => resposta(409, CONFLITO)
  abrir('/barbeiro/bloqueios')
  await screen.findByText('Nenhum período bloqueado.')
  fireEvent.change(screen.getByLabelText('Início'), { target: { value: '2026-12-14T12:00' } })
  fireEvent.change(screen.getByLabelText('Fim'), { target: { value: '2026-12-14T13:00' } })
  fireEvent.click(screen.getByRole('button', { name: 'Bloquear período' }))
  expect(await screen.findByText(/Cancele-os na agenda e bloqueie de novo/)).toBeTruthy()
  expect(screen.getByText(/Maria: 14\/12\/2026 12:15–12:45/)).toBeTruthy()
  expect(chamou('POST /api/bloqueios/')[0].corpo).toMatchObject({ inicio: '2026-12-14T12:00', fim: '2026-12-14T13:00' })
})

test('CA16: bloquear período livre cria o bloqueio e atualiza a lista', async () => {
  let criado = false
  rotas['GET /api/bloqueios/'] = () => resposta(200, criado
    ? [{ id: 1, inicio: '2026-12-15T12:00:00-03:00', fim: '2026-12-15T13:00:00-03:00', motivo: 'Almoço' }]
    : [])
  rotas['POST /api/bloqueios/'] = () => { criado = true; return resposta(201, {}) }
  abrir('/barbeiro/bloqueios')
  await screen.findByText('Nenhum período bloqueado.')
  fireEvent.change(screen.getByLabelText('Início'), { target: { value: '2026-12-15T12:00' } })
  fireEvent.change(screen.getByLabelText('Fim'), { target: { value: '2026-12-15T13:00' } })
  fireEvent.click(screen.getByRole('button', { name: 'Bloquear período' }))
  expect(await screen.findByText('15/12/2026 12:00 → 15/12/2026 13:00')).toBeTruthy()
})

test('CA14: serviço sem preço ou duração mostra os 400 do back-end nos campos', async () => {
  rotas['GET /api/servicos/'] = () => resposta(200, [])
  rotas['POST /api/servicos/'] = () =>
    resposta(400, { preco: ['Um número válido é necessário.'], duracao_padrao_min: ['Um número inteiro válido é necessário.'] })
  abrir('/barbeiro/servicos')
  await screen.findByRole('button', { name: 'Novo serviço' })
  fireEvent.click(screen.getByRole('button', { name: 'Novo serviço' }))
  fireEvent.change(screen.getByLabelText('Nome'), { target: { value: 'Corte' } })
  fireEvent.click(screen.getByRole('button', { name: 'Salvar serviço' }))
  expect((await screen.findAllByText('Um número válido é necessário.')).length).toBeGreaterThan(0)
  expect(screen.getAllByText('Um número inteiro válido é necessário.').length).toBeGreaterThan(0)
})

test('serviços: lista inativos e o botão Reativar envia ativo=true', async () => {
  rotas['GET /api/servicos/'] = () => resposta(200, [
    { id: 1, nome: 'Corte', descricao: '', preco: '40.00', duracao_padrao_min: 30, ativo: true },
    { id: 2, nome: 'Pigmentação', descricao: '', preco: '80.00', duracao_padrao_min: 60, ativo: false },
  ])
  rotas['PATCH /api/servicos/2/'] = () => resposta(200, {})
  abrir('/barbeiro/servicos')
  await screen.findByText('Pigmentação')
  expect(chamou('GET /api/servicos/')[0].url.searchParams.get('incluir_inativos')).toBe('true')
  fireEvent.click(screen.getByRole('button', { name: 'Reativar' }))
  await waitFor(() => expect(chamou('PATCH /api/servicos/2/')).toHaveLength(1))
  expect(chamou('PATCH /api/servicos/2/')[0].corpo).toEqual({ ativo: true })
})

test('serviços: desativar envia DELETE', async () => {
  rotas['GET /api/servicos/'] = () => resposta(200, [
    { id: 1, nome: 'Corte', descricao: '', preco: '40.00', duracao_padrao_min: 30, ativo: true },
  ])
  rotas['DELETE /api/servicos/1/'] = () => resposta(204)
  abrir('/barbeiro/servicos')
  await screen.findByText('Corte')
  fireEvent.click(screen.getByRole('button', { name: 'Desativar serviço' }))
  fireEvent.click(within(screen.getByRole('alertdialog')).getByRole('button', { name: 'Desativar serviço' }))
  await waitFor(() => expect(chamou('DELETE /api/servicos/1/')).toHaveLength(1))
})

test('funcionamento: 409 mostra os agendamentos fora do novo expediente', async () => {
  rotas['GET /api/funcionamento/'] = () => resposta(200, [{ id: 3, dia_semana: 0, abre: '09:00:00', fecha: '18:00:00' }])
  rotas['PATCH /api/funcionamento/3/'] = () =>
    resposta(409, {
      motivo: 'agendamentos_fora_do_expediente',
      detail: 'Há agendamentos confirmados fora do novo expediente. Cancele-os antes de alterar.',
      conflitos: [{ id: 9, cliente: 'Maria', inicio: '2026-12-14T17:00:00-03:00', fim: '2026-12-14T17:30:00-03:00', status: 'confirmado' }],
    })
  abrir('/barbeiro/funcionamento')
  const abre = await screen.findByLabelText('Segunda-feira: fecha')
  fireEvent.change(abre, { target: { value: '16:00' } })
  fireEvent.click(within(screen.getByRole('form', { name: 'Segunda-feira' })).getByRole('button', { name: 'Salvar horário' }))
  expect(await screen.findByText(/fora do novo expediente/)).toBeTruthy()
  expect(screen.getByText(/Maria: 14\/12\/2026 17:00–17:30/)).toBeTruthy()
  expect(chamou('PATCH /api/funcionamento/3/')[0].corpo).toEqual({ abre: '09:00', fecha: '16:00' })
})

test('funcionamento: abrir um dia fechado envia POST com o dia da semana', async () => {
  rotas['GET /api/funcionamento/'] = () => resposta(200, [])
  rotas['POST /api/funcionamento/'] = () => resposta(201, {})
  abrir('/barbeiro/funcionamento')
  await screen.findByRole('form', { name: 'Sábado' })
  fireEvent.click(within(screen.getByRole('form', { name: 'Sábado' })).getByRole('button', { name: 'Abrir o dia' }))
  await waitFor(() => expect(chamou('POST /api/funcionamento/')).toHaveLength(1))
  expect(chamou('POST /api/funcionamento/')[0].corpo).toEqual({ abre: '09:00', fecha: '18:00', dia_semana: 5 })
})

// --- Login único: o papel vem de /api/auth/me/ e decide a área ---

const entrarComo = async (usuario, senha) => {
  fireEvent.change(await screen.findByLabelText('Usuário'), { target: { value: usuario } })
  fireEvent.change(screen.getByLabelText('Senha'), { target: { value: senha } })
  fireEvent.click(screen.getByRole('button', { name: 'Entrar' }))
}

test('login único: barbeiro cai em /barbeiro', async () => {
  let logado = null
  rotas['GET /api/auth/me/'] = () => (logado ? resposta(200, logado) : resposta(401, {}))
  rotas['POST /api/auth/login/'] = () => { logado = BARBEIRO; return resposta(200, BARBEIRO) }
  abrir('/login')
  await entrarComo('barbeiro', 'barbeiro123')
  expect(await screen.findByRole('heading', { name: 'Agenda' })).toBeTruthy()
})

test('login único: cliente cai na área do cliente, pela mesma tela', async () => {
  let logado = null
  rotas['GET /api/auth/me/'] = () => (logado ? resposta(200, logado) : resposta(401, {}))
  rotas['POST /api/auth/login/'] = () => { logado = CLIENTE; return resposta(200, CLIENTE) }
  rotas['GET /api/meus-agendamentos/'] = () => resposta(200, [])
  abrir('/login')
  await entrarComo('cliente123', '123')
  expect(await screen.findByRole('heading', { name: 'Meus agendamentos' })).toBeTruthy()
  expect(chamou('GET /api/agenda/')).toHaveLength(0)
})

test('CA25: cliente logado que abre /barbeiro vai para a área do cliente, sem pedir a agenda', async () => {
  rotas['GET /api/auth/me/'] = () => resposta(200, CLIENTE)
  rotas['GET /api/meus-agendamentos/'] = () => resposta(200, [])
  abrir('/barbeiro')
  expect(await screen.findByRole('heading', { name: 'Meus agendamentos' })).toBeTruthy()
  expect(chamou('GET /api/agenda/')).toHaveLength(0)
})

test('CA25: barbeiro logado que abre /cliente vai para a agenda, sem pedir agendamentos do cliente', async () => {
  abrir('/cliente')
  expect(await screen.findByRole('heading', { name: 'Agenda' })).toBeTruthy()
  expect(chamou('GET /api/meus-agendamentos/')).toHaveLength(0)
})

test('CA26: sem login, /agendar vai para o login e volta ao agendar depois de entrar', async () => {
  let logado = null
  rotas['GET /api/auth/me/'] = () => (logado ? resposta(200, logado) : resposta(401, {}))
  rotas['POST /api/auth/login/'] = () => { logado = CLIENTE; return resposta(200, CLIENTE) }
  rotas['GET /api/servicos/'] = () => resposta(200, [
    { id: 1, nome: 'Corte', descricao: '', preco: '40.00', duracao_padrao_min: 30 },
  ])
  rotas['GET /api/disponibilidade/'] = () => resposta(200, { duracao_min: 30, horarios: [] })
  abrir('/agendar?servicos=1')
  await entrarComo('cliente123', '123')
  expect(await screen.findByRole('heading', { name: 'Agendar' })).toBeTruthy()
  expect(chamou('GET /api/disponibilidade/')[0].url.searchParams.get('servicos')).toBe('1')
})

test('/barbeiro/login antigo leva ao login único', async () => {
  rotas['GET /api/auth/me/'] = () => resposta(401, {})
  abrir('/barbeiro/login')
  expect(await screen.findByRole('heading', { name: 'Entrar' })).toBeTruthy()
})
