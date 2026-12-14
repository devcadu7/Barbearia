# Arquitetura do sistema da barbearia (Python e Django)

React no front-end conversando por API JSON com um back-end Python/Django. A regra de não sobreposição (RN6) fica no back-end, em uma camada de serviço que verifica e grava na mesma transação. O banco é SQLite, com MySQL registrado como alternativa para escalar o projeto.

## Visão geral

```
Navegador: app React (HTML, CSS, JS) - área do cliente e área do barbeiro
        |  JSON via HTTPS
        v
Back-end Python + Django (Django REST Framework)
  API: urls + views + serializers (validam a entrada)
  services.py: verifica conflito e grava na mesma transação
  apps: catalogo (Servico) | agenda (Barbeiro, Funcionamento, Bloqueio)
        | agendamentos (Cliente, Agendamento) | auth + admin
        |  ORM em transação
        v
SQLite (transaction_mode IMMEDIATE)
```

O React cuida só das telas e não decide nada sobre disponibilidade: ele pede ao back-end e mostra a resposta. Toda regra de negócio fica no Python, para existir em um lugar só e ser testada sem a interface.

## Divisão entre React e Django:

| Opção | O que o Django faz | O que fica fora dele | Trade-off |
| --- | --- | --- | --- |
| **A. Django é o back-end inteiro (escolhida)** | API JSON (Django REST Framework), regras, login, banco e admin | Telas, todas em React | Um back-end só, uma fonte de verdade para RN6. Custo: aprender DRF além do Django |

### Como o React se conecta

- **Front-end**: projeto React separado (ex.: criado com Vite), com HTML, CSS e JS. Chama a API com `fetch`.
- **Durante o desenvolvimento** os dois rodam em portas diferentes, então o Django precisa liberar CORS para o endereço do React (pacote `django-cors-headers`, suposição de ferramenta).
- **Login do barbeiro**: sessão do Django com proteção CSRF, ou token. Sessão é mais simples se React e API ficarem no mesmo domínio em produção.
- **Admin do Django**: pode continuar como atalho para o barbeiro cadastrar serviços na V1, enquanto as telas React não ficam prontas.

## Banco: SQLite (decidido)

O banco escolhido é **SQLite** (arquivo local, sem servidor, padrão do Django). A tabela abaixo mantém o MySQL como comparação, caso o projeto precise crescer.

Nos dois, a lógica de `services.py` é a mesma: dentro de `transaction.atomic()`, consultar funcionamento, bloqueios e agendamentos ativos que se sobrepõem (`inicio < novo_fim` e `fim > novo_inicio`, mesmo barbeiro) e só então gravar. O que muda é **como impedir que duas reservas façam essa checagem ao mesmo tempo**.

|  | SQLite | MySQL |
| --- | --- | --- |
| Como serializar as reservas | `"OPTIONS": {"transaction_mode": "IMMEDIATE"}`: a transação pega a trava de escrita do banco inteiro logo no início (Django 5.1 ou superior) | `Barbeiro.objects.select_for_update().get(pk=...)` no início da transação: trava só a linha daquele barbeiro |
| `select_for_update()` | **Sem efeito** no SQLite | Suportado |
| Abrangência da trava | Todas as escritas esperam, de qualquer barbeiro | Só reservas do mesmo barbeiro esperam |
| Concorrência | A documentação diz que o SQLite "não suporta alto nível de concorrência"; pode dar `database is locked` | Feito para vários acessos simultâneos |
| Instalação | Nenhuma: é um arquivo | Servidor MySQL e driver `mysqlclient` |
| Teste de reserva simultânea (CA06) | Banco de teste precisa ser arquivo, não memória | Funciona com o banco de teste padrão |

Com SQLite, a configuração em `settings.py` fica `"OPTIONS": {"transaction_mode": "IMMEDIATE", "timeout": 20}`, e o teste de CA06 usa um banco de teste em arquivo (`TEST: {"NAME": ...}`), não em memória. Se o volume de acesso crescer e aparecer `database is locked`, migrar para MySQL exige trocar só a configuração e a forma de trava no serviço.

Nos dois casos, o teste de CA06 usa `TransactionTestCase` e duas threads, porque `TestCase` envolve tudo em uma transação só e esconderia o problema.

## Modelo de dados

Baseado nas entidades da seção 7 do documento de contextualização. Disponibilidade vira duas tabelas (Funcionamento e Bloqueio), e Agendamento liga a vários serviços porque RN1 diz "pelo menos um serviço". O modelo não muda com o banco escolhido.

| Model (app) | Campos principais | Observação |
| --- | --- | --- |
| Servico (catalogo) | nome, descricao, preco, duracao\_padrao\_min, ativo | Remover serviço é desativar (`ativo=False`): agendamentos futuros continuam valendo e o serviço some só das novas reservas (dúvida 10, suposição validada pelo estagiário) |
| Barbeiro (agenda) | usuario (FK para User), nome | Modelam-se vários, cadastra-se um (dúvida 1, suposição validada pelo estagiário). No MySQL, é a linha travada na reserva |
| Funcionamento (agenda) | barbeiro, dia\_semana, abre, fecha | Uma linha por dia de trabalho |
| Bloqueio (agenda) | barbeiro, inicio, fim, motivo | Períodos sem atendimento (RF12) |
| Cliente (agendamentos) | nome, telefone | Sem conta no MVP (dúvida 7, suposição validada pelo estagiário). O telefone não identifica o cliente nas consultas |
| Agendamento (agendamentos) | cliente, barbeiro, servicos (M2M), inicio, duracao\_min, fim, status, codigo | `duracao_min` gravada no agendamento (RN8); `fim` calculado para facilitar a consulta de sobreposição; `codigo` é um token aleatório, único, gerado em `services.py` e devolvido ao cliente na confirmação (dúvida 7) |

Status: `confirmado` (inicial, sem aprovação do barbeiro, dúvida 2), `cancelado`, `concluido` e `nao_compareceu` (dúvida 8). Todas as decisões são suposições validadas pelo estagiário. Não existe `pendente`. Só `confirmado` ocupa a agenda (`concluido` e `nao_compareceu` ficam no passado, onde ninguém agenda). `nao_compareceu` só pode ser marcado depois do horário de início do agendamento; o código deve manter `TODO(duvida-2)` e `TODO(duvida-8)` onde depender disso.

Combo é a soma das durações padrão dos serviços escolhidos, sem desconto (dúvida 5, `TODO(duvida-5)`).

## Configuração (settings)

Valores que não ficam fixos no código:

| Configuração | Valor inicial | Origem |
| --- | --- | --- |
| Prazo de cancelamento pelo cliente | 120 min antes do início | Dúvida 4, `TODO(duvida-4)` |
| Passo da grade de horários | 15 min | Dúvida 9, `TODO(duvida-9)` |

Os nomes exatos das chaves são definidos na implementação.

## API

| Método e rota | Quem usa | Caso de uso |
| --- | --- | --- |
| `GET /api/servicos/` | Cliente | UC01 |
| `GET /api/disponibilidade/?data=&servicos=` | Cliente | UC02 |
| `POST /api/agendamentos/` | Cliente | UC04 |
| `GET /api/agendamentos/{codigo}/` | Cliente (código) | UC05 |
| `POST /api/agendamentos/{codigo}/cancelar/` | Cliente (código) | UC06 |
| `GET /api/agenda/?inicio=&fim=` | Barbeiro (login) | UC07 |
| `/api/servicos/`, `/api/funcionamento/`, `/api/bloqueios/` (CRUD) | Barbeiro (login) | UC08 a UC10 |
| `GET /api/auth/csrf/`, `POST /api/auth/login/`, `POST /api/auth/logout/`, `GET /api/auth/me/` | Barbeiro | RNF04 |
| `PATCH /api/agendamentos/{id}/` (duração, status, inclusive cancelar e `nao_compareceu`) | Barbeiro (login) | UC11, UC12 |

A consulta por telefone (`GET /api/agendamentos/?telefone=`) foi removida: o cliente identifica o agendamento só pelo `codigo` recebido (dúvida 7, suposição validada pelo estagiário; `TODO(duvida-7)`). Login completo do cliente fica para depois do MVP.

Com um só barbeiro cadastrado (dúvida 1), `disponibilidade` e `POST /api/agendamentos/` não recebem barbeiro e o back-end usa o único existente. O serviço `criar_agendamento` já recebe o barbeiro, para não exigir migração depois. `TODO(duvida-1)`.

Respostas de erro (convenção HTTP, não exigência do documento):

| Código | Quando |
| --- | --- |
| `400` | Dados inválidos (E1) |
| `409` | Horário indisponível (E2 a E4), ajuste de duração que colide com o próximo agendamento (dúvida 3, CA19), bloqueio sobre agendamentos existentes, com a lista dos conflitos no corpo (dúvida 6, CA17), cancelamento do cliente fora do prazo de `settings` (dúvida 4, CA21) e marcação de `nao_compareceu` antes do início (dúvida 8, CA23). O corpo traz o motivo |
| `401` | Requisição sem autenticação a uma rota do barbeiro (padrão do DRF, CA20). O front redireciona ao login |
| `403` | Barbeiro autenticado sem permissão para a operação. Nunca é usado nas rotas do cliente por código |
| `404` | Rotas do cliente por código: o mesmo `404` para código inválido e para agendamento inexistente, com corpo idêntico (dúvida 7, CA22) |

**Regra anti-enumeração:** as rotas do cliente nunca distinguem "código inválido" de "agendamento inexistente", nem por status, nem por corpo, nem por mensagem. Se respondessem `403` num caso e `404` no outro, alguém descobriria quais agendamentos existem (enumeração, risco citado pelo OWASP). Já o `409` de prazo vencido só ocorre depois de o código ter sido validado, então não revela nada a quem não o possui.

O serviço nunca move outro agendamento por conta própria: em conflito, recusa e avisa (dúvidas 3 e 6).

## Estrutura do projeto

```
barbearia/
  backend/
    config/              settings.py (banco, CORS), urls.py
    catalogo/            models, serializers, views, admin
    agenda/              Barbeiro, Funcionamento, Bloqueio
      disponibilidade.py   função pura: horários livres
    agendamentos/        Cliente, Agendamento
      services.py          criar, ajustar, cancelar (com transação)
      tests/               um teste por critério de aceitação
  frontend/
    src/pages/           Catalogo, Agendar, MeusAgendamentos, Agenda (barbeiro)
    src/api/             funções que chamam a API
```

`disponibilidade.py` não acessa o banco: recebe funcionamento, bloqueios, agendamentos e duração e devolve horários livres. Os casos de borda (CA02, CA03, CA07, CA08) são testados sem banco e rodam rápido.

## Alternativas e trade-offs

| Decisão | Escolhida | Alternativa | Trade-off |
| --- | --- | --- | --- |
| Front-end | React (SPA) | Templates do Django | React dá telas mais dinâmicas, mas exige API, CORS e dois projetos. Templates seriam mais simples |
| Divisão do back-end | Django inteiro (opção A) | Django só no barbeiro (B) | B duplica o caminho de gravação e enfraquece RN6 |
| Banco | SQLite | MySQL | Ver a tabela da seção de banco |
| Organização | Monólito em apps | Microsserviços | Microsserviços trariam rede e deploy separados sem demanda que justifique |
| Garantia de RN6 | Serviço + transação com trava | Restrição no banco (só PostgreSQL, descartado) | Sem restrição no banco, toda gravação de agendamento tem de passar por `services.py` |

## Limitações

- A opção A exige aprender Django REST Framework além do Django.
- A garantia de RN6 depende de disciplina: uma gravação pelo admin ou pelo shell que não use o serviço pode criar sobreposição. Mitigação: no admin, chamar o serviço em `save_model` ou deixar Agendamento só leitura.
- O documento de contextualização não quantifica acessos, então não há base para dimensionar desempenho.

## Fontes

- [Django: Databases, notas sobre SQLite](https://docs.djangoproject.com/en/5.2/ref/databases/): concorrência, `transaction_mode` (novo no 5.1).
- [Django: QuerySet API, select\_for\_update](https://docs.djangoproject.com/en/5.2/ref/models/querysets/): suportado no MySQL, sem efeito no SQLite, exige transação.
