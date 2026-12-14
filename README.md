# Barbearia: sistema de agendamento

Back-end em Python + Django REST Framework (`backend/`), front-end em React + Vite (`frontend/`), banco SQLite.
Os requisitos, casos de uso e a arquitetura estão em `docs/`. A identidade visual (M1 Barbearia) está em `docs/design.md`.

## Pré-requisitos

- Python 3.12 ou superior
- Node.js 20 ou superior, com npm

## Back-end

```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate          # também após atualizar o código: há migrações novas (ex.: agendamentos 0002)
python manage.py popular_demo      # opcional: dados de demonstração (só com DEBUG=True)
python manage.py runserver         # http://localhost:8000
```

`popular_demo` cria dois logins, serviços, funcionamento de segunda a sábado, um bloqueio e alguns agendamentos:

| Papel | Usuário | Senha |
| --- | --- | --- |
| Barbeiro | `barbeiro` | `barbeiro123` |
| Cliente | `cliente123` | `123` |

A senha `123` é só de demonstração: o comando só roda com `DEBUG=True` e define a senha com `set_password`, sem passar
pelos validadores do Django (que seguem ligados). Sem o `popular_demo`, crie um superusuário
(`python manage.py createsuperuser`), entre em `/admin/` e cadastre um **Barbeiro** ligado a ele, os **serviços** e o
**funcionamento**; para um cliente, crie um usuário e um **Cliente** (nome e telefone) ligado a ele.

Testes:

```bash
cd backend
python manage.py test
```

## Front-end

```bash
cd frontend
npm install
cp .env.example .env               # opcional: VITE_API_URL (padrão http://localhost:8000)
npm run dev                        # http://localhost:5173
```

Testes: `npm test`. Build de produção: `npm run build`.

Se a tela de horários ou o login do cliente falhar em um banco antigo, rode `python manage.py migrate` e depois
`python manage.py popular_demo` (cria a conta `cliente123`).

O Django só aceita CORS e CSRF de `localhost:5173` e `127.0.0.1:5173` (`backend/config/settings.py`). Se mudar a
porta do Vite, ajuste `CORS_ALLOWED_ORIGINS` lá.

## Telas

Barbeiro e cliente entram pela **mesma tela de login** (`/login`). O papel vem do perfil do usuário e decide o destino:
barbeiro vai para `/barbeiro` e cliente vai para `/cliente`. Cada um recebe 403 nas rotas do outro.

| Rota | Quem | O que faz |
| --- | --- | --- |
| `/` | Todos | Catálogo de serviços (UC01) |
| `/login` | Todos | Login único (UC03) |
| `/agendar` | Cliente (login) | Horários livres e agendamento (UC02, UC04). Nome e telefone vêm do perfil |
| `/confirmacao` | Cliente | Confirmação do agendamento |
| `/cliente` | Cliente | Meus agendamentos: consultar e cancelar os próprios (UC05, UC06) |
| `/barbeiro` | Barbeiro | Agenda, serviços, funcionamento e bloqueios (UC07 a UC12) |

O prazo de cancelamento pelo cliente (120 min antes do início) fica em `PRAZO_CANCELAMENTO_MIN`, em `settings.py`.
Ainda não existe cadastro de cliente pela API (dúvida 12 em `docs/requisitos.md`).

## Identidade visual

Todo front-end segue `docs/design.md` (manual da M1 Barbearia). Referências visuais em `docs/design/*.png`.

- **Tokens e componentes:** `frontend/src/styles/tokens.css` (cores, fontes, espaço) e `componentes.css` (classes `m1-`).
  São importados em `main.jsx` antes de qualquer outro CSS. Nenhuma cor hex fora de `tokens.css`; `styles.css` só tem o reset.
- **Fontes:** DM Serif Display (títulos, preços, horários) e Archivo (texto), pelo Google Fonts em `index.html`.
- **Ícone e favicon:** `frontend/public/` (`m1-icone.svg`, `favicon.svg`, `favicon-16.svg`, `m1-monograma.svg`).
- **Status da agenda:** mapa único em `frontend/src/status.js` (confirmado, concluído, cancelado, não compareceu) e
  componente `Selo`.
- **Mensagens de erro:** centralizadas em `frontend/src/mensagens.js`, indexadas pelo `motivo` devolvido pela API
  (`ocupado`, `fora_do_horario`, `tempo_insuficiente`, `no_passado`, `fora_da_grade` e os 409 do barbeiro).
- **Componentes compartilhados:** `Alerta`, `Vazio`, `Selo` e `Icone` em `frontend/src/components/`.
- A navegação da área do barbeiro fica no cabeçalho preto. Desativar um serviço pede confirmação.

## Regras do projeto

- Regra de negócio fica no back-end; o React só exibe e envia dados.
- Todo front-end segue `docs/design.md`.
- Toda gravação de Agendamento passa por `backend/agendamentos/services.py`, dentro de `transaction.atomic()`.
- As dúvidas em aberto de `docs/requisitos.md` estão marcadas no código como `TODO(duvida-N)`.
