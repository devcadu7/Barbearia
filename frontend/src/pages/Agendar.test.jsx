import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, expect, test, vi } from 'vitest'
import Agendar from './Agendar'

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

test('E1: 400 destaca os campos apontados pelo back-end', async () => {
  api.criarAgendamento.mockRejectedValue(
    new api.ApiError(400, { telefone: ['Este campo é obrigatório.'] }),
  )
  abrir()
  await screen.findByText('14:00')
  fireEvent.click(screen.getByText('Confirmar agendamento'))
  expect(await screen.findAllByText(/Este campo é obrigatório/)).not.toHaveLength(0)
  expect(screen.getByRole('textbox', { name: /Telefone/ })).toHaveProperty('className', 'campo-erro')
})

test('E2: 409 mostra o motivo e recarrega os horários', async () => {
  api.criarAgendamento.mockRejectedValue(new api.ApiError(409, { motivo: 'ocupado' }))
  abrir()
  await screen.findByText('14:00')
  expect(api.buscarDisponibilidade).toHaveBeenCalledTimes(1)
  fireEvent.click(screen.getByText('Confirmar agendamento'))
  expect(await screen.findByText(/acabou de ser ocupado/)).toBeTruthy()
  await waitFor(() => expect(api.buscarDisponibilidade).toHaveBeenCalledTimes(2))
})
