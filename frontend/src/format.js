// Só formatação de exibição. Nada aqui decide disponibilidade.
export const preco = (v) =>
  Number(v).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })

export const duracao = (min) => {
  const h = Math.floor(min / 60)
  const m = min % 60
  if (!h) return `${m} min`
  return m ? `${h} h ${m} min` : `${h} h`
}

// A API devolve ISO com o fuso da barbearia (ex.: 2026-12-14T14:00:00-03:00).
// Lê hora e data do próprio texto, sem converter para o fuso do navegador.
export const horaDe = (iso) => iso.slice(11, 16)

export const dataDe = (iso) => {
  const [a, m, d] = iso.slice(0, 10).split('-')
  return `${d}/${m}/${a}`
}

export const MOTIVOS = {
  ocupado: 'Esse horário acabou de ser ocupado por outra pessoa. Escolha outro.',
  fora_do_horario:
    'Esse horário está fora do funcionamento da barbearia ou em um período bloqueado.',
  tempo_insuficiente:
    'A duração dos serviços não cabe antes do próximo atendimento.',
  no_passado: 'Esse horário já passou. Escolha um horário futuro.',
  fora_da_grade: 'Esse horário não está na grade de horários da barbearia.',
}
export const motivoTexto = (m) =>
  MOTIVOS[m] ?? 'Esse horário não está mais disponível. Escolha outro.'

export const hojeISO = () => {
  const d = new Date()
  const z = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${z(d.getMonth() + 1)}-${z(d.getDate())}`
}

// --- Datas para navegar na agenda do barbeiro (só exibição; o back-end decide o resto) ---
const z2 = (n) => String(n).padStart(2, '0')
export const paraISO = (d) => `${d.getFullYear()}-${z2(d.getMonth() + 1)}-${z2(d.getDate())}`
export const deISO = (iso) => {
  const [a, m, d] = iso.split('-').map(Number)
  return new Date(a, m - 1, d)
}
export const somarDias = (iso, n) => {
  const d = deISO(iso)
  d.setDate(d.getDate() + n)
  return paraISO(d)
}
/** Segunda-feira da semana de `iso` (a semana do salão vai de segunda a domingo). */
export const segundaDe = (iso) => somarDias(iso, -((deISO(iso).getDay() + 6) % 7))
export const primeiroDoMes = (iso) => `${iso.slice(0, 7)}-01`
export const somarMeses = (iso, n) => {
  const d = deISO(primeiroDoMes(iso))
  d.setMonth(d.getMonth() + n)
  return paraISO(d)
}
export const DIAS_SEMANA = [
  'Segunda-feira', 'Terça-feira', 'Quarta-feira', 'Quinta-feira',
  'Sexta-feira', 'Sábado', 'Domingo',
]
export const nomeDoDia = (iso) => DIAS_SEMANA[(deISO(iso).getDay() + 6) % 7]
export const nomeDoMes = (iso) =>
  deISO(iso).toLocaleDateString('pt-BR', { month: 'long', year: 'numeric' })

export const STATUS = {
  confirmado: 'Confirmado',
  cancelado: 'Cancelado',
  concluido: 'Concluído',
  nao_compareceu: 'Não compareceu',
}
