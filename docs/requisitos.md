# Requisitos do sistema de agendamento da barbearia

Requisitos extraídos do documento de contextualização (seções citadas como 1 a 10). O que o documento não diz está marcado como suposição ou dúvida em aberto.

## Requisitos funcionais

| ID | Requisito | Fonte | V1? |
| --- | --- | --- | --- |
| RF01 | Exibir catálogo de serviços com descrição e preço | 3.1 | Sim |
| RF02 | Consultar dias e horários disponíveis | 3.1, 8 | Sim |
| RF03 | Selecionar serviços individuais ou combos | 3.1 | Parcial: combo = soma das durações (dúvida 5, suposição validada pelo estagiário); desconto de combo fora do MVP |
| RF04 | Realizar agendamento | 3.1, 8, 9 | Sim |
| RF05 | Cliente consultar os próprios agendamentos | 3.1 | Não citado na seção 8 |
| RF06 | Cliente cancelar ou solicitar alteração | 3.1 | Não citado na seção 8 |
| RF07 | Barbeiro ver agenda diária, semanal e mensal | 3.2 | Sim (visualizar agendamentos) |
| RF08 | Cadastrar, editar e remover serviços | 3.2, 8 | Sim |
| RF09 | Definir preço e duração padrão por serviço | 3.2, RN3 | Sim |
| RF10 | Configurar dias e horários de funcionamento | 3.2, RN7 | Sim, necessário para RF02 |
| RF11 | Gerenciar agendamentos recebidos | 3.2 | Sim |
| RF12 | Bloquear horários sem atendimento | 3.2, RN7 | Sim, necessário para RF02 |
| RF13 | Ajustar a duração prevista de um atendimento | 3.2, 5, 8 | Sim |
| RF14 | Validar conflitos antes de confirmar | RN5, RN6, 8 | Sim |

A seção 8 não lista RF10 e RF12, mas RN7 exige considerar funcionamento e bloqueios. Sem eles não há como calcular disponibilidade. Incluí-los na V1 é inferência minha a partir de RN7.

## Requisitos não funcionais

O documento só diz "sistema web" (seção 2). Tudo abaixo é derivação ou suposição, não exigência escrita.

| ID | Requisito | Base |
| --- | --- | --- |
| RNF01 | Nenhuma sobreposição, mesmo com duas reservas simultâneas | Derivado de RN6 e do caso de borda "dois clientes simultâneos" (seção 6) |
| RNF02 | Interface responsiva para celular | Suposição: os clientes vêm do WhatsApp, logo provavelmente usam celular |
| RNF03 | Proteção dos dados pessoais do cliente | A LGPD (Lei 13.709/2018) se aplica a dados como nome e telefone. Não houve análise jurídica |
| RNF04 | Login único com sessão e acesso por papel: a área do barbeiro só para o Barbeiro e a do cliente só para o Cliente | Suposição: área "administrativa" (3.2) implica acesso restrito. O papel por usuário vem da mudança de requisito de 2026-12-13 (dúvida 7) |
| RNF05 | Datas e horas gravadas com fuso horário explícito | Boa prática técnica para cálculo de intervalos; 
| RNF06 | Mensagens de erro claras nos conflitos | Seção 6: "respostas claras" |
| RNF07 | Implementação de React a Python com Django |

O documento não traz metas numéricas (tempo de resposta, disponibilidade, número de usuários). Não há evidência para fixá-las.

## Regras de negócio

| ID | Regra (resumo do documento) | Fonte |
| --- | --- | --- |
| RN1 | Agendamento tem cliente, ao menos um serviço, data e horário | 4.1 |
| RN2 | Agendamento tem duração estimada, que define o período ocupado | 4.2 |
| RN3 | Cada serviço tem duração padrão configurável | 4.3 |
| RN4 | A duração pode ser ajustada para um atendimento específico | 4.4, 5 |
| RN5 | Verificar disponibilidade antes de confirmar | 4.5 |
| RN6 | Sem sobreposição para o mesmo barbeiro | 4.6 |
| RN7 | Respeitar funcionamento, bloqueios e duração prevista | 4.7 |
| RN8 | A duração fica gravada no agendamento; mudar a duração padrão não altera agendamentos já confirmados | 5.3 |

## Premissas

- O período ocupado vai do início até início + duração, como no exemplo de 5.2 (14h + 60 min = ocupado até 15h).
- Um atendimento que termina às 15h libera o horário das 15h para o próximo. Suposição: o documento não diz se há intervalo entre clientes.
- Pagamento e notificações ficam fora do escopo, porque o documento não os menciona.

## Dúvidas em aberto e decisões

Cada decisão abaixo é uma **suposição validada pelo estagiário** (registrada em 2026-12-13). Não vem do documento de contextualização. Se o dono da barbearia responder diferente, a resposta dele vence e estes itens devem ser revistos. Os títulos das dúvidas foram resumidos a partir das referências nos outros docs.

### Bloqueiam critérios de aceitação

| Dúvida | Tema | CA | Decisão (suposição validada pelo estagiário) |
| --- | --- | --- | --- |
| 3 | Nova duração (UC12) colide com o próximo agendamento | CA19 | Recusar a alteração com 409 e avisar o barbeiro. Nunca empurrar o próximo cliente automaticamente, pois isso mudaria o horário de outra pessoa sem o consentimento dela |
| 4 | Prazo de cancelamento pelo cliente (UC06) | CA11 | O cliente cancela até 2h antes do início. Depois disso, só o barbeiro cancela. O prazo fica em configuração (`settings`), não fixo no código |
| 5 | Combo de serviços | CA09 | Duração = soma das durações padrão (30 + 20 = 50 min). Desconto de combo fica fora do MVP |
| 6 | Bloquear período que já tem agendamento (UC10) | CA17 | Recusar o bloqueio e listar os agendamentos em conflito. O barbeiro cancela esses agendamentos antes e depois bloqueia. Nada é cancelado em massa automaticamente |

### Demais dúvidas

| Dúvida | Tema | Decisão (suposição validada pelo estagiário) |
| --- | --- | --- |
| 7 | Identificação do cliente | **Substituída em 2026-12-13 (mudança de requisito pedida pelo estagiário).** Login único: barbeiro e cliente entram pela mesma tela e pelas mesmas rotas `/api/auth/`, e o papel vem do perfil do usuário (Barbeiro ou Cliente). O cliente tem usuário (`Cliente.usuario`, OneToOne), precisa estar logado para agendar, e o agendamento usa o cliente da sessão: nome e telefone vêm do perfil, não do corpo da requisição. Ele consulta e cancela só os próprios agendamentos. O código (token) e a consulta por telefone deixam de existir. Ver a seção "Mudança de requisito: login único" |
| 2 | Aprovação do agendamento pelo barbeiro | Sem aprovação. O status inicial é `confirmado`. Aprovar manualmente atrasa o cliente e obriga o barbeiro a vigiar o sistema |
| 8 | Lista de status | `confirmado`, `cancelado`, `concluido`, `nao_compareceu`. O último serve para medir faltas e só pode ser marcado depois do horário de início. Não existe `pendente` |
| 1 | Um ou vários barbeiros | Modelar vários, cadastrar um. Custa pouco e evita migração depois |
| 9 | Passo da grade de horários | 15 min, como parâmetro configurável. Com 30 min, um serviço de 20 min deixaria 10 min ociosos |
| 10 | Remover serviço com agendamentos futuros | Desativar (`ativo=False`). Os agendamentos futuros continuam valendo e o serviço some só das novas reservas |

### Em aberto (sem decisão)

| Dúvida | Tema | Situação |
| --- | --- | --- |
| 11 | Formato do telefone do cliente (perfil) | **Sem decisão.** Não se sabe se aceita só números, DDD obrigatório, DDI, máscara ou número fixo. Hoje o perfil só precisa ter telefone não vazio (até 20 caracteres) para agendar, sem normalizar nem validar o formato. Afeta CA05. Código marcado com `TODO(duvida-11)` em `backend/agendamentos/services.py` e `views.py` |
| 12 | Como o cliente ganha uma conta | **Sem decisão.** O requisito de login único não diz como o cliente se cadastra (auto-cadastro, cadastro pelo barbeiro ou admin), nem como recupera a senha, nem qual a política de senha em produção. Hoje não existe cadastro pela API: o usuário e o perfil Cliente são criados pelo admin do Django ou, em desenvolvimento, por `popular_demo`. Não foi inventado nenhum fluxo de cadastro |

As dúvidas 1 a 10 têm decisão (a 7 foi substituída pela mudança de requisito abaixo). Os `TODO(duvida-N)` do código devem citar estas decisões e continuar sinalizando que são suposições, até o dono da barbearia confirmar.

### Decisões do back-end do barbeiro (2026-12-13)

Decisões de implementação tomadas na API do barbeiro (UC07 a UC12). Como as anteriores, são suposições validadas pelo estagiário, sujeitas à confirmação do dono da barbearia, e o código mantém o `TODO(duvida-N)` correspondente.

| Tema | Decisão | Dúvida |
| --- | --- | --- |
| Marcar `concluido` (UC11) | Só depois do horário de início, como `nao_compareceu` (CA23). Antes disso, 409 `concluido_antes_do_inicio` | 8 |
| Ajuste de duração (UC12) | Revalidado com `verificar()` (RN6, RN7), sem a checagem de passado nem a de grade, porque o início já foi validado ao agendar. Passar do fechamento ou invadir bloqueio: 409 `fora_do_horario`. Invadir outro agendamento: 409 `conflito_com_agendamento` com a lista (CA19). Só estender é revalidado; reduzir sempre é aceito | 3 |
| Alterar ou apagar funcionamento (UC09) | Se deixar agendamento confirmado e futuro fora do novo expediente, recusa com 409 `agendamentos_fora_do_expediente` e lista os conflitos. Nada é cancelado (mesma lógica do CA17). Agendamentos passados ou não confirmados não contam. Mover a linha para outro dia fecha o dia antigo. Abrir um dia novo nunca conflita | 6 |
| Só `confirmado` muda (UC11, UC12) | Agendamento cancelado, concluído ou `nao_compareceu` não muda de status nem de duração (409 `agendamento_nao_confirmado`) | 8 |
| Login (RNF04) | Sessão do Django com CSRF, em `/api/auth/` (`csrf/`, `login/`, `logout/`, `me/`), único para barbeiro e cliente (ver a seção abaixo). Login inválido responde 400 com a mesma mensagem para usuário inexistente, senha errada, usuário inativo e usuário sem perfil de Barbeiro nem de Cliente, para não revelar se a conta existe. Sem sessão, as rotas do barbeiro respondem 401; com a sessão de um cliente, 403 | CA20 |
| Serviços inativos para o barbeiro | `GET /api/servicos/` lista só ativos. O barbeiro vê os inativos com `?incluir_inativos=true`, para poder reativá-los | 10 |

Limite de tentativas de login: 5 por minuto por IP (`ScopedRateThrottle`, escopo `login`), com 429 e `Retry-After`. Tentativa sem CSRF válido é recusada antes e não gasta a cota. O valor (5/min) foi pedido pelo estagiário e fica em `settings.py`.

Pendente: o contador usa o cache local (`LocMemCache`), que não é compartilhado entre processos; em produção com vários workers, e atrás de proxy, é preciso um cache compartilhado e configurar `NUM_PROXIES` para o IP ser o do cliente.

### Mudança de requisito: login único (2026-12-13)

Pedida pelo estagiário; **substitui a decisão da dúvida 7**. Como as demais, continua sujeita à confirmação do dono da barbearia, e o código mantém `TODO(duvida-7)`.

| Tema | Decisão |
| --- | --- |
| Login | Uma tela e as mesmas rotas `/api/auth/` para barbeiro e cliente (sessão do Django com CSRF). `POST login/` e `GET me/` devolvem `username`, `nome` e `papel` (`barbeiro` ou `cliente`). O front redireciona pelo papel: barbeiro para `/barbeiro`, cliente para `/cliente` (área do cliente) |
| Papel | Vem do perfil do usuário: perfil Barbeiro (`agenda.Barbeiro`) ou perfil Cliente (`agendamentos.Cliente`). Usuário sem nenhum dos dois não entra (400 genérico). Se tiver os dois, conta como barbeiro |
| Cliente | `Cliente.usuario` é OneToOne com o usuário. Nome e telefone ficam no perfil. Não há cadastro pela API (dúvida 12) |
| Agendar (UC04) | Exige cliente logado: `401` sem login, `403` para barbeiro. O corpo traz só `servicos` e `inicio`; o cliente é o da sessão. Perfil sem nome ou telefone: `400` apontando o campo (CA05, dúvida 11) |
| Consultar e cancelar (UC05, UC06) | Só os próprios agendamentos, pela sessão. O código (token) e a consulta por telefone foram removidos: a sessão já identifica quem pede. O prazo de cancelamento segue a dúvida 4 |
| Agendamento de outro cliente | Cancelar o agendamento de outro cliente tem a mesma resposta `404` de um id inexistente (CA22), para não revelar quais ids existem |
| Papéis cruzados | Cliente logado nas rotas do barbeiro: `403`. Barbeiro logado nas rotas do cliente: `403`. Sem login: `401` (CA25) |
| Rotas públicas | Catálogo (`GET /api/servicos/`) e disponibilidade seguem abertos, sem login (UC01, UC02) |
| Clientes legados | A migração dá a cada cliente antigo (que não tinha conta) um usuário inativo e sem senha: os agendamentos continuam valendo e ninguém entra por eles |
| Demonstração | `popular_demo` (só com `DEBUG=True`) cria `cliente123` com senha `123` e perfil Cliente. A senha não passa nos validadores do Django, que seguem ligados: ela é definida com `set_password` só dentro do comando. Os clientes fictícios dos agendamentos de demo têm senha inutilizável |
