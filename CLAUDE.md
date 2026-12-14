# Sistema de agendamento da barbearia

## Fonte da verdade
Leia antes de qualquer tarefa e siga estes documentos. Em caso de conflito, eles vencem o seu palpite:
- `docs/requisitos.md`: RF, RNF, RN, premissas e dúvidas em aberto
- `docs/casos-de-uso-criterios.md`: UC01 a UC12 e critérios de aceitação CA01 a CA20
- `docs/arquitetura.md`: stack, modelo de dados, API e estrutura de pastas
- `docs/diagrama_sequencia_agendar.mmd`: fluxo de agendar (UC04)

## Stack (decidida, não trocar)
- Front-end: React (Vite), HTML, CSS, JS, em `frontend/`
- Back-end: Python + Django + Django REST Framework, em `backend/`. Django é o back-end inteiro
- Banco: SQLite com `"OPTIONS": {"transaction_mode": "IMMEDIATE", "timeout": 20}` (Django 5.1+)

## Regras de trabalho
- Todo front-end segue docs/design.md
- Toda regra de negócio fica no back-end. O React só exibe e envia dados.
- Toda gravação ou alteração de Agendamento passa por `backend/agendamentos/services.py`, dentro de `transaction.atomic()`. Nunca grave Agendamento direto pela view, pelo serializer ou pelo admin.
- `select_for_update()` não funciona no SQLite: não use como proteção.
- Testes antes do código nas regras de agenda. Cada critério de aceitação implementado tem um teste com o ID no nome (ex.: `test_ca06_reservas_simultaneas`).
- Dúvidas em aberto (`docs/requisitos.md`) não podem ser decididas por você. Se uma tarefa depende delas, pare e pergunte, ou implemente só o que é certo e deixe um `TODO(duvida-N)`.
- Não invente requisitos. Se algo não está nos documentos, pergunte.
- Ao terminar uma tarefa: rode todos os testes, liste os CA cobertos e o que ficou pendente.

## Comandos
- Back-end: `cd backend && python manage.py test`
- Front-end: `cd frontend && npm test` (quando houver) e `npm run dev`
