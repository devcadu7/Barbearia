// Mapa único status -> rótulo -> classe do selo (docs/design.md). Use em toda a agenda.
export const STATUS_MAPA = {
  confirmado: { rotulo: 'Confirmado', classe: 'm1-selo--confirmado' },
  concluido: { rotulo: 'Concluído', classe: 'm1-selo--concluido' },
  cancelado: { rotulo: 'Cancelado', classe: 'm1-selo--cancelado' },
  nao_compareceu: { rotulo: 'Não compareceu', classe: 'm1-selo--nao-compareceu' },
}

export const rotuloStatus = (s) => STATUS_MAPA[s]?.rotulo ?? s
export const classeStatus = (s) => STATUS_MAPA[s]?.classe ?? 'm1-selo--cancelado'
