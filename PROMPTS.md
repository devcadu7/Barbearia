# Prompts para construir o sistema da barbearia

Use um prompt por vez, na ordem. Antes de começar, coloque no repositório: `CLAUDE.md` na raiz e a pasta `docs/` com `requisitos.md`, `casos-de-uso-criterios.md`, `arquitetura.md` e `diagrama_sequencia_agendar.mmd`.

Entre um prompt e outro: revise o diff, rode os testes, faça commit e comece uma conversa limpa (`/clear`). O `CLAUDE.md` garante que a IA releia os documentos a cada vez.

---

## Prompt 1: Leitura e plano

```
Leia CLAUDE.md e todos os arquivos em docs/. Não escreva código ainda.
Me devolva:
1. Um resumo de 10 linhas do sistema.
2. A lista de dúvidas em aberto de docs/requisitos.md que bloqueiam algum critério de aceitação (CA), dizendo qual CA cada uma bloqueia.
3. Qualquer contradição entre requisitos.md, casos-de-uso-criterios.md e arquitetura.md.
Pronto quando: eu tiver essas três listas. Não invente respostas para as dúvidas.
```

## Prompt 2: Esqueleto do back-end

```
Siga CLAUDE.md e docs/arquitetura.md (seções "Banco" e "Estrutura do projeto").
Crie o back-end em backend/: projeto Django (config/) com Django REST Framework, django-cors-headers liberando o endereço do Vite em desenvolvimento, e os apps catalogo, agenda e agendamentos.
Configure SQLite com "transaction_mode": "IMMEDIATE" e "timeout": 20, USE_TZ = True, TIME_ZONE = "America/Sao_Paulo", e um banco de teste em arquivo (DATABASES["default"]["TEST"]["NAME"]).
Inclua requirements.txt com versões fixadas (Django 5.1 ou superior).
Não crie models nem endpoints ainda.
Pronto quando: python manage.py check e python manage.py test rodam sem erro.
```

## Prompt 3: Modelo de dados

```
Siga CLAUDE.md e a tabela "Modelo de dados" de docs/arquitetura.md.
Crie os models Servico, Barbeiro, Funcionamento, Bloqueio, Cliente e Agendamento (com servicos M2M, inicio, duracao_min, fim e status), as migrações e o admin.
Regras: fim = inicio + duracao_min, calculado no back-end; status inicial "confirmado" com opções confirmado, cancelado, concluido (é suposição, ver dúvida 8 e 2); Servico tem campo ativo em vez de ser apagado.
No admin, deixe Agendamento somente leitura (gravações só via services.py, que vem depois).
Escreva testes para CA14 (servico sem preço ou duração não é salvo).
Pronto quando: migrações aplicam do zero e os testes passam.
```

## Prompt 4: Cálculo de disponibilidade (TDD)

```
Siga CLAUDE.md, docs/requisitos.md (RN2, RN5, RN6, RN7 e premissas) e docs/casos-de-uso-criterios.md.
Crie backend/agenda/disponibilidade.py como função pura, sem acessar o banco: recebe funcionamento do dia, bloqueios, agendamentos ativos, duração em minutos e passo da grade, e devolve os horários de início livres.
Escreva os testes ANTES da implementação, um por critério: CA02, CA03, CA07, CA08, CA15. Use os horários dos exemplos dos critérios. Intervalo ocupado é [inicio, fim): um atendimento que termina às 15h libera as 15h.
O passo da grade (30 min nos exemplos) é suposição (dúvida 9): deixe como parâmetro.
Pronto quando: os testes falham sem a implementação e passam com ela.
```

## Prompt 5: Serviço de agendamento e reservas simultâneas (TDD)

```
Siga CLAUDE.md, docs/arquitetura.md (seção "Banco") e docs/diagrama_sequencia_agendar.mmd.
Crie backend/agendamentos/services.py com criar_agendamento(barbeiro, servicos, inicio, dados_cliente). Dentro de transaction.atomic(): somar durações padrão (RN3), calcular fim, consultar funcionamento, bloqueios e agendamentos ativos, chamar disponibilidade e gravar. Se não couber, levantar HorarioIndisponivel com motivo ("fora_do_horario", "tempo_insuficiente" ou "ocupado").
Testes ANTES do código: CA04, CA06, CA09 e CA13.
CA06 deve usar TransactionTestCase com duas threads pedindo o mesmo horário ao mesmo tempo; exatamente uma pode gravar.
CA09 (combo como soma) depende da dúvida 5: implemente a soma e marque TODO(duvida-5).
Pronto quando: todos os testes passam, inclusive CA06 rodado 20 vezes seguidas sem falha.
```

## Prompt 6: API pública do cliente

```
Siga CLAUDE.md e a seção "API (opção A)" de docs/arquitetura.md.
Crie com DRF: GET /api/servicos/ (só ativos), GET /api/disponibilidade/?data=&servicos= e POST /api/agendamentos/.
O POST valida com serializer e chama services.criar_agendamento. Respostas: 201 com o agendamento, 400 com erros por campo, 409 com {"motivo": ...} quando HorarioIndisponivel.
A view não grava Agendamento diretamente.
Testes: CA01, CA05 e um teste de API para cada motivo de 409.
Pronto quando: os testes passam e os endpoints respondem no navegador da API do DRF.
```

## Prompt 7: API do barbeiro (com login)

```
Siga CLAUDE.md, docs/arquitetura.md e UC07 a UC12 de docs/casos-de-uso-criterios.md.
Crie, exigindo autenticação de sessão do Django (com CSRF): CRUD de /api/servicos/, /api/funcionamento/, /api/bloqueios/, GET /api/agenda/?inicio=&fim= e PATCH /api/agendamentos/{id}/ para duração e status.
Ajuste de duração e criação de bloqueio passam por services.py e revalidam conflito.
Testes: CA12, CA13, CA16, CA18 e CA20.
CA17 (bloqueio sobre agendamento) e CA19 (ajuste que colide) dependem das dúvidas 6 e 3: por enquanto o sistema recusa com 409 e explica o conflito; marque TODO(duvida-6) e TODO(duvida-3).
Pronto quando: todos os testes do back-end passam.
```

## Prompt 8: Front-end, área do cliente

```
Siga CLAUDE.md e docs/arquitetura.md (seção "Como o React se conecta").
Crie frontend/ com React + Vite. Páginas: Catálogo (UC01), Agendar (UC02 + UC04) e Confirmação. Centralize as chamadas em src/api/.
O React não calcula disponibilidade: só mostra o que GET /api/disponibilidade devolve.
Trate as respostas: 400 destaca campos; 409 mostra o motivo e recarrega os horários livres; 201 vai para a confirmação.
Layout responsivo, pensado primeiro para celular (RNF02 é suposição, mas é o uso provável).
Pronto quando: com o back-end rodando, consigo agendar pelo navegador e ver os erros E1 a E4 do UC04 acontecendo.
```

## Prompt 9: Front-end, área do barbeiro

```
Siga CLAUDE.md e UC07 a UC12 de docs/casos-de-uso-criterios.md.
No React, crie: login, agenda com visão diária e semanal (mensal se couber), cadastro de serviços, funcionamento e bloqueios, e ajuste de duração de um agendamento.
Use a sessão do Django com CSRF. Telas do barbeiro só aparecem logado (CA20).
Pronto quando: consigo fazer pelo navegador tudo o que os critérios CA12 a CA18 descrevem.
```

## Prompt 10: Consultar e cancelar, e revisão final

```
Siga CLAUDE.md e UC05 e UC06 de docs/casos-de-uso-criterios.md.
Implemente consultar meus agendamentos e cancelar (back-end via services.py e telas no React). Testes: CA10 e CA11.
Identificação do cliente (dúvida 7) e prazo de cancelamento (dúvida 4) estão em aberto: use telefone como identificação provisória, sem prazo mínimo, e marque TODO(duvida-7) e TODO(duvida-4).
Depois, revise o projeto inteiro:
1. Rode todos os testes e mostre o resultado.
2. Monte uma tabela CA01 a CA20 com o teste que cobre cada um ou o motivo de estar pendente.
3. Procure qualquer gravação de Agendamento fora de services.py e corrija.
4. Escreva um README.md com como instalar e rodar back-end e front-end.
Pronto quando: a tabela não tiver CA sem teste, exceto os bloqueados por dúvida em aberto.
```
