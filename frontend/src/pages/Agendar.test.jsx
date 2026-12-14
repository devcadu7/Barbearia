import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, expect, test, vi } from 'vitest'
import Agendar from './Agendar'

vi.mock('../auth/AuthContext', () => ({
  useAuth: () => ({ usuario: { nome: 'João', papel: 'cliente' } }),
}))

vi.mock('../api', async () => {
  const { ApiError } = await vi.importActual('../api/http')
  return {
    ApiError,
    listarServicos: vi.fn().mockResolvedValue([
      { id: 1, nome: 'Corte', descricao: '', preco: '40.00', duracao_padrao_min: 30 },
    ]),
    buscarDisponibilidade: vi.fn(),
    criarAgendamento: vi.fn(),
  }
})
import * as api from '../api'

const abrir = () =>
  render(
    <MemoryRouter initialEntries={['/agendar?servicos=1']}>
      <Agendar />
    </MemoryRouter>,
  )

beforeEach(() => {
  vi.clearAllMocks()
  api.buscarDisponibilidade.mockResolvedValue({
    duracao_min: 30,
    horarios: ['2030-01-07T14:00:00-03:00', '2030-01-07T14:15:00-03:00'],
  })
})

test('CA26: agenda como o cliente da sessão e envia só serviços e horário', async () => {
  api.criarAgendamento.mockResolvedValue({ id: 1, cliente: 'João', servicos: [], inicio: '2030-01-07T14:00:00-03:00', fim: '2030-01-07T14:30:00-03:00', duracao_min: 30 })
  abrir()
  await screen.findByText('14:00')
  expect(screen.getByText('João')).toBeTruthy()
  expect(screen.queryByRole('textbox', { name: /Telefone/ })).toBeNull()
  fireEvent.click(screen.getByText('14:00'))
  fireEvent.click(screen.getByText('Confirmar agendamento'))
  await waitFor(() => expect(api.criarAgendamento).toHaveBeenCalled())
  expect(api.criarAgendamento).toHaveBeenCalledWith({ servicos: [1], inicio: '2030-01-07T14:00:00-03:00' })
})

test('E1: 400 aponta o que falta (horário não escolhido)', async () => {
  api.criarAgendamento.mockRejectedValue(
    new api.ApiError(400, { inicio: ['Este campo é obrigatório.'] }),
  )
  abrir()
  await screen.findByText('14:00')
  fireEvent.click(screen.getByText('Confirmar agendamento'))
  expect(await screen.findAllByText(/Este campo é obrigatório/)).not.toHaveLength(0)
  expect(screen.getByRole('radiogroup', { name: 'Horários livres' }).getAttribute('aria-invalid')).toBe('true')
})

test('E1: perfil sem telefone mostra o aviso apontado pelo back-end', async () => {
  api.criarAgendamento.mockRejectedValue(
    new api.ApiError(400, { telefone: ['Complete seu perfil: este dado é obrigatório.'] }),
  )
  abrir()
  await screen.findByText('14:00')
  fireEvent.click(screen.getByText('Confirmar agendamento'))
  expect(await screen.findByText(/Telefone \(perfil\): Complete seu perfil/)).toBeTruthy()
})

test('E2: 409 mostra o motivo e recarrega os horários', async () => {
  api.criarAgendamento.mockRejectedValue(new api.ApiError(409, { motivo: 'ocupado' }))
  abrir()
  await screen.findByText('14:00')
  expect(api.buscarDisponibilidade).toHaveBeenCalledTimes(1)
  fireEvent.click(screen.getByText('Confirmar agendamento'))
  expect(await screen.findByText(/acabou de ser reservado/)).toBeTruthy()
  await waitFor(() => expect(api.buscarDisponibilidade).toHaveBeenCalledTimes(2))
})
