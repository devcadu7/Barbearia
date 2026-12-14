# Barbearia: sistema de agendamento

Back-end em Python + Django REST Framework (`backend/`), front-end em React + Vite (`frontend/`), banco SQLite.
Os requisitos, casos de uso e a arquitetura estão em `docs/`.

## Pré-requisitos

- Python 3.12 ou superior
- Node.js 20 ou superior, com npm

## Back-end

```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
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

## Regras do projeto

- Regra de negócio fica no back-end; o React só exibe e envia dados.
- Toda gravação de Agendamento passa por `backend/agendamentos/services.py`, dentro de `transaction.atomic()`.
- As dúvidas em aberto de `docs/requisitos.md` estão marcadas no código como `TODO(duvida-N)`.
