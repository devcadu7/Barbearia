import { fireEvent, render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, expect, test, vi } from 'vitest'
import MeusAgendamentos from './MeusAgendamentos'

vi.mock('../api', async () => {
  const { ApiError } = await vi.importActual('../api/http')
  return { ApiError, listarMeusAgendamentos: vi.fn(), cancelarAgendamento: vi.fn() }
})
import * as api from '../api'

const AG = {
  id: 7, cliente: 'João', status: 'confirmado',
  inicio: '2030-01-07T14:00:00-03:00', fim: '2030-01-07T14:30:00-03:00', duracao_min: 30,
  servicos: [{ id: 1, nome: 'Corte', preco: '40.00' }],
}
const abrir = () => render(<MemoryRouter><MeusAgendamentos /></MemoryRouter>)

beforeEach(() => vi.clearAllMocks())

test('CA10: lista os agendamentos do cliente logado', async () => {
  api.listarMeusAgendamentos.mockResolvedValue([AG])
  abrir()
  expect(await screen.findByText('14:00 às 14:30')).toBeTruthy()
  expect(screen.getByText('Corte')).toBeTruthy()
})

test('CA10: sem agendamentos, avisa e oferece ver os serviços', async () => {
  api.listarMeusAgendamentos.mockResolvedValue([])
  abrir()
  expect(await screen.findByText(/ainda não tem agendamentos/)).toBeTruthy()
})

test('CA11: cancelar pede confirmação e mostra o status cancelado', async () => {
  api.listarMeusAgendamentos.mockResolvedValue([AG])
  api.cancelarAgendamento.mockResolvedValue({ ...AG, status: 'cancelado' })
  abrir()
  fireEvent.click(await screen.findByRole('button', { name: 'Cancelar agendamento' }))
  expect(api.cancelarAgendamento).not.toHaveBeenCalled()
  fireEvent.click(within(screen.getByRole('alertdialog')).getByRole('button', { name: 'Cancelar agendamento' }))
  expect(await screen.findByText(/horário foi liberado/)).toBeTruthy()
  expect(api.cancelarAgendamento).toHaveBeenCalledWith(7)
  expect(screen.getByText('Cancelado')).toBeTruthy()
  expect(screen.queryByRole('button', { name: 'Cancelar agendamento' })).toBeNull()
})

test('CA21: 409 de prazo mostra a mensagem do back-end e mantém o agendamento', async () => {
  api.listarMeusAgendamentos.mockResolvedValue([AG])
  api.cancelarAgendamento.mockRejectedValue(
    new api.ApiError(409, { motivo: 'prazo_cancelamento_vencido', detail: 'O prazo para cancelar pelo site acabou. Fale com a barbearia.' }),
  )
  abrir()
  fireEvent.click(await screen.findByRole('button', { name: 'Cancelar agendamento' }))
  fireEvent.click(within(screen.getByRole('alertdialog')).getByRole('button', { name: 'Cancelar agendamento' }))
  expect(await screen.findByText(/prazo para cancelar pelo site acabou/)).toBeTruthy()
  expect(screen.getByText('Confirmado')).toBeTruthy()
})
