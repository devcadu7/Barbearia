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
| RNF04 | Área do barbeiro com autenticação | Suposição: área "administrativa" (3.2) implica acesso restrito |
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
| 7 | Identificação do cliente | O cliente informa nome e telefone ao agendar e recebe um código (token aleatório) para consultar ou cancelar o próprio agendamento. A consulta por telefone (`GET ?telefone=`) deixa de existir, porque só o telefone é inseguro. Login completo do cliente fica para depois do MVP |
| 2 | Aprovação do agendamento pelo barbeiro | Sem aprovação. O status inicial é `confirmado`. Aprovar manualmente atrasa o cliente e obriga o barbeiro a vigiar o sistema |
| 8 | Lista de status | `confirmado`, `cancelado`, `concluido`, `nao_compareceu`. O último serve para medir faltas e só pode ser marcado depois do horário de início. Não existe `pendente` |
| 1 | Um ou vários barbeiros | Modelar vários, cadastrar um. Custa pouco e evita migração depois |
| 9 | Passo da grade de horários | 15 min, como parâmetro configurável. Com 30 min, um serviço de 20 min deixaria 10 min ociosos |
| 10 | Remover serviço com agendamentos futuros | Desativar (`ativo=False`). Os agendamentos futuros continuam valendo e o serviço some só das novas reservas |

### Em aberto (sem decisão)

| Dúvida | Tema | Situação |
| --- | --- | --- |
| 11 | Formato do telefone do cliente (UC04) | **Sem decisão.** Não se sabe se aceita só números, DDD obrigatório, DDI, máscara ou número fixo. Hoje a API exige apenas telefone não vazio, com até 20 caracteres, e não normaliza nem valida o formato. Afeta CA05. Código marcado com `TODO(duvida-11)` em `backend/agendamentos/serializers.py` |

As dúvidas 1 a 10 têm decisão. Os `TODO(duvida-N)` do código devem citar estas decisões e continuar sinalizando que são suposições, até o dono da barbearia confirmar.

### Decisões do back-end do barbeiro (2026-12-13)

Decisões de implementação tomadas na API do barbeiro (UC07 a UC12). Como as anteriores, são suposições validadas pelo estagiário, sujeitas à confirmação do dono da barbearia, e o código mantém o `TODO(duvida-N)` correspondente.

| Tema | Decisão | Dúvida |
| --- | --- | --- |
| Marcar `concluido` (UC11) | Só depois do horário de início, como `nao_compareceu` (CA23). Antes disso, 409 `concluido_antes_do_inicio` | 8 |
| Ajuste de duração (UC12) | Revalidado com `verificar()` (RN6, RN7), sem a checagem de passado nem a de grade, porque o início já foi validado ao agendar. Passar do fechamento ou invadir bloqueio: 409 `fora_do_horario`. Invadir outro agendamento: 409 `conflito_com_agendamento` com a lista (CA19). Só estender é revalidado; reduzir sempre é aceito | 3 |
| Alterar ou apagar funcionamento (UC09) | Se deixar agendamento confirmado e futuro fora do novo expediente, recusa com 409 `agendamentos_fora_do_expediente` e lista os conflitos. Nada é cancelado (mesma lógica do CA17). Agendamentos passados ou não confirmados não contam. Mover a linha para outro dia fecha o dia antigo. Abrir um dia novo nunca conflita | 6 |
| Só `confirmado` muda (UC11, UC12) | Agendamento cancelado, concluído ou `nao_compareceu` não muda de status nem de duração (409 `agendamento_nao_confirmado`) | 8 |
| Login do barbeiro (RNF04) | Sessão do Django com CSRF, em `/api/auth/` (`csrf/`, `login/`, `logout/`, `me/`). Login inválido responde 400 com a mesma mensagem para usuário inexistente, senha errada, usuário inativo e usuário sem perfil de Barbeiro, para não revelar se a conta existe. Só quem tem perfil de Barbeiro entra. Sem sessão, as rotas do barbeiro respondem 401 | CA20 |
| Serviços inativos para o barbeiro | `GET /api/servicos/` lista só ativos. O barbeiro vê os inativos com `?incluir_inativos=true`, para poder reativá-los | 10 |

Limite de tentativas de login: 5 por minuto por IP (`ScopedRateThrottle`, escopo `login`), com 429 e `Retry-After`. Tentativa sem CSRF válido é recusada antes e não gasta a cota. O valor (5/min) foi pedido pelo estagiário e fica em `settings.py`.

Pendente: o contador usa o cache local (`LocMemCache`), que não é compartilhado entre processos; em produção com vários workers, e atrás de proxy, é preciso um cache compartilhado e configurar `NUM_PROXIES` para o IP ser o do cliente.

