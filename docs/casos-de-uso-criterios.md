# Casos de uso e critérios de aceitação da barbearia

Casos de uso derivados do documento de requisitos (IDs RF, RN e RNF) e critérios de aceitação para cada um. O caso central é UC04 Agendar horário, apontado pela seção 9 do documento de contextualização.

## Casos de uso

### Atores

- **Cliente**: consulta serviços e horários e faz reservas (seção 3.1). Não tem conta no MVP: informa nome e telefone ao agendar e recebe um código (token) para consultar ou cancelar (dúvida 7, suposição validada pelo estagiário).
- **Barbeiro**: administra serviços, disponibilidade e agenda (seção 3.2). O modelo prevê vários, mas só um é cadastrado (dúvida 1, suposição validada pelo estagiário).

### Lista

| ID | Caso de uso | Ator | Requisitos |
| --- | --- | --- | --- |
| UC01 | Consultar catálogo de serviços | Cliente | RF01 |
| UC02 | Consultar horários disponíveis | Cliente | RF02, RN7 |
| UC03 | Identificar-se como cliente | Cliente | RN1 |
| UC04 | Agendar horário | Cliente | RF03, RF04, RF14, RN1 a RN7 |
| UC05 | Consultar meus agendamentos | Cliente | RF05 |
| UC06 | Cancelar ou pedir alteração | Cliente | RF06 |
| UC07 | Visualizar agenda (dia, semana, mês) | Barbeiro | RF07 |
| UC08 | Manter serviços (preço e duração padrão) | Barbeiro | RF08, RF09, RN3, RN8 |
| UC09 | Configurar horário de funcionamento | Barbeiro | RF10 |
| UC10 | Bloquear período | Barbeiro | RF12 |
| UC11 | Gerenciar agendamentos recebidos | Barbeiro | RF11 |
| UC12 | Ajustar duração de um atendimento | Barbeiro | RF13, RN4, RN6 |

UC04 inclui UC02 (o cliente sempre escolhe entre horários livres) e UC03. UC12 estende UC11.

### UC04 Agendar horário

- **Pré-condições**: serviços cadastrados (UC08) e funcionamento configurado (UC09).
- **Pós-condição**: agendamento gravado com cliente, serviço(s), início, duração e status, sem sobrepor outro do mesmo barbeiro (RN1, RN2, RN6, RN8).

Fluxo principal:

1. Cliente escolhe um ou mais serviços.
2. Sistema calcula a duração estimada pelas durações padrão (RN3).
3. Sistema mostra os horários em que essa duração cabe (RN7).
4. Cliente escolhe o horário e informa seus dados.
5. Sistema revalida a disponibilidade no momento de gravar (RN5).
6. Sistema grava e mostra a confirmação.

Exceções (seções 6 e 9 do documento de contextualização):

- **E1 Dados inválidos** (passo 4): aponta os campos e não grava.
- **E2 Horário ocupado entre a consulta e a confirmação** (passo 5): recusa e mostra horários atualizados.
- **E3 Fora do funcionamento ou em bloqueio** (passo 5): recusa com o motivo.
- **E4 Duração não cabe antes do próximo atendimento** (passo 5): recusa com o motivo.

O passo 5 repete a checagem do passo 3 porque outra pessoa pode reservar no intervalo entre ver a lista e confirmar.

### Demais casos (resumo)

As decisões abaixo são suposições validadas pelo estagiário (detalhes em `requisitos.md`, seção "Dúvidas em aberto e decisões").

- **UC03**: o cliente informa nome e telefone ao agendar e recebe um código (token aleatório) que identifica o agendamento. Não há login nem consulta por telefone (dúvida 7).
- **UC04**: o status inicial é `confirmado`, sem aprovação do barbeiro (dúvida 2). Combo = soma das durações padrão, sem desconto (dúvida 5).
- **UC05**: o cliente consulta apenas com o código recebido (dúvida 7).
- **UC06**: o cliente cancela até 2h antes do início, com o prazo definido em `settings`. Depois disso, só o barbeiro cancela (dúvida 4).
- **UC08**: alterar a duração padrão não muda agendamentos já gravados (RN8). Remover serviço significa desativá-lo (`ativo=False`): agendamentos futuros continuam valendo e o serviço some só das novas reservas (dúvida 10).
- **UC10**: antes de bloquear, o sistema verifica agendamentos no período. Se houver, recusa o bloqueio e lista os conflitos. O barbeiro cancela esses agendamentos antes e então bloqueia (dúvida 6).
- **UC11**: os status possíveis são `confirmado`, `cancelado`, `concluido` e `nao_compareceu` (dúvida 8). `nao_compareceu` só pode ser marcado depois do horário de início.
- **UC12**: o sistema revalida conflito com a nova duração. Se colidir, recusa com 409 e avisa o barbeiro, sem mover o próximo cliente (dúvida 3).
- **Grade de horários**: 15 min, como parâmetro (dúvida 9).

## Critérios de aceitação

Cada critério vira um teste automatizado. Os horários são exemplos; o documento diz que os tempos reais "deverão ser definidos pela própria barbearia" (5.2). Os critérios que dependiam de dúvida em aberto (CA09, CA11, CA17, CA19) agora seguem decisões que são suposições validadas pelo estagiário. Continuam sujeitos à confirmação do dono da barbearia, e o código deve manter o `TODO(duvida-N)` correspondente.

| ID | UC | Dado | Quando | Então |
| --- | --- | --- | --- | --- |
| CA01 | UC01 | Serviços ativos cadastrados | O cliente abre o catálogo | Vê nome, descrição e preço de cada um |
| CA02 | UC02 | Funcionamento 9h–18h, agendamento 14h–15h, serviço de 40 min | O cliente consulta o dia | 13h30, 14h e 14h30 não aparecem; 13h e 15h aparecem |
| CA03 | UC02 | Bloqueio 12h–13h | O cliente consulta o dia | Nenhum horário que se sobreponha ao bloqueio aparece (11h30 e 12h não; 13h sim) |
| CA04 | UC04 | Horário livre e dados válidos | O cliente confirma | Agendamento gravado com cliente, serviço(s), início, duração e status, e a confirmação é exibida |
| CA05 | UC04 | Telefone ou serviço faltando | O cliente confirma | Nada é gravado e os campos são apontados (E1) |
| CA06 | UC04 | Dois clientes pedem 14h ao mesmo tempo | As duas requisições chegam juntas | Exatamente um agendamento é gravado; o outro recebe "horário acabou de ser ocupado" (E2, RNF01) |
| CA07 | UC04 | Funcionamento até 18h | O cliente pede 17h40 para serviço de 40 min | Recusa por estar fora do horário (E3) |
| CA08 | UC04 | Próximo agendamento às 15h | O cliente pede 14h30 para 40 min | Recusa: duração não cabe (E4) |
| CA09 | UC04 | Serviços de 30 e 20 min | O cliente escolhe os dois | Duração de 50 min, sem desconto de combo (dúvida 5, suposição validada pelo estagiário) |
| CA10 | UC05 | Cliente com agendamentos | Consulta os seus com o código (token) recebido | Vê só o agendamento do código informado, nunca os de outro cliente. Não existe consulta por telefone (dúvida 7, suposição validada pelo estagiário) |
| CA11 | UC06 | Agendamento futuro que começa em mais de 2h | O cliente cancela com o código | Status muda para `cancelado` e o horário volta a ficar livre. Se faltar menos que o prazo (2h, em `settings`), o cliente é recusado e só o barbeiro cancela (dúvida 4, suposição validada pelo estagiário) |
| CA12 | UC07 | Agendamentos na semana | O barbeiro abre a visão semanal | Vê todos, com horário, cliente, serviço e duração |
| CA13 | UC08 | Serviço de 40 min com agendamento futuro | O barbeiro muda o padrão para 50 min | O agendamento existente continua com 40 min (RN8) |
| CA14 | UC08 | Formulário de serviço | O barbeiro salva sem preço ou duração | Nada é gravado (RN3) |
| CA15 | UC09 | Domingo marcado como fechado | O cliente consulta um domingo | Nenhum horário aparece |
| CA16 | UC10 | Período sem agendamentos | O barbeiro bloqueia | O período some da consulta do cliente |
| CA17 | UC10 | Período com agendamento confirmado | O barbeiro tenta bloquear | O sistema recusa o bloqueio e lista os agendamentos em conflito. Nada é cancelado automaticamente; o barbeiro cancela e depois bloqueia (dúvida 6, suposição validada pelo estagiário) |
| CA18 | UC12 | Agendamento 14h–14h40, próximo às 15h30 | O barbeiro ajusta para 60 min | Gravado: ocupado até 15h (exemplo de 5.2) |
| CA19 | UC12 | Agendamento 14h–14h40, próximo às 15h | O barbeiro ajusta para 70 min | Recusa com 409 e avisa o barbeiro; a duração não muda e o próximo agendamento não é movido (dúvida 3, suposição validada pelo estagiário) |
| CA20 | UC07 a UC12 | Usuário não autenticado | Acessa a área do barbeiro | É redirecionado ao login (RNF04) |
| CA21 | UC06, UC11 | Agendamento confirmado que começa em menos de 2h (prazo em `settings`) | O cliente tenta cancelar com o código | Recusado e o status segue `confirmado`. Em seguida o barbeiro autenticado consegue cancelar o mesmo agendamento (dúvida 4, suposição validada pelo estagiário) |
| CA22 | UC05, UC06 | Código inexistente, inválido ou de outro agendamento | O cliente consulta ou cancela com ele | Resposta `404` idêntica (status e corpo) para código inválido e para agendamento inexistente. Nada é devolvido nem alterado e nenhum dado de agendamento vaza. Pedir só pelo telefone também não devolve nada (dúvida 7, suposição validada pelo estagiário) |
| CA23 | UC11 | Agendamento confirmado cujo horário de início já passou, e barbeiro autenticado | O barbeiro marca como não compareceu | O status passa a `nao_compareceu`. Antes do horário de início, a marcação é recusada e o status segue `confirmado`. Ver dúvida 8 (suposição validada pelo estagiário). Relacionado: CA20 |
| CA24 | UC02, UC04 | Hora atual 14h de uma segunda-feira, com funcionamento 9h–18h e agenda livre | O cliente consulta os horários do dia e tenta agendar 13h45 (ou 14h, igual ao instante atual) | A consulta não oferece horário com início até as 14h (14h15 aparece). O pedido de 13h45 ou 14h é recusado com 409 e motivo `no_passado`, e nada é gravado. `no_passado` vem antes de `fora_do_horario`. Decisão do estagiário, não vem do documento de contextualização; sujeita à confirmação do dono da barbearia |

Os horários são oferecidos em uma grade de 15 minutos, configurável (dúvida 9, suposição validada pelo estagiário). Os exemplos de CA02, CA03 e CA08 continuam válidos com essa grade, mas os testes devem listar também os horários intermediários (por exemplo, 13h15 aparece em CA02 e 13h45 não).
