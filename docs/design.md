# M1 Barbearia: manual de design

Manual visual do sistema de agendamento da M1 Barbearia (área do cliente e área do barbeiro). Parte do único material de marca existente, o logo: hexágono branco em traço sobre preto, "M1" em serifada alta e "BARBEARIA" em caixa-alta espaçada. Tudo que não vem do logo está marcado como **suposição** e pode ser trocado depois da validação com o barbeiro.

## Princípios

1. **Preto e branco primeiro.** O logo não tem cor; a interface também não. Cor só aparece para dizer estado (erro, concluído) ou para o acento de latão, que é raro.
2. **Um gesto assinado: o hexágono.** As pontas chanfradas a 30° dos botões e selos vêm das laterais do hexágono. Cards, inputs e alertas ficam retos e quietos (`raio-card` 2px) para que o chanfro continue significando "isto é clicável ou é um status".
3. **Serifa para o que a barbearia diz, sans para o que o sistema faz.** Títulos, preços e horários em DM Serif Display; rótulos, botões e texto em Archivo.
4. **Texto direto.** Verbo no botão, erro que diz o que fazer, sem desculpas nem exclamação.

## Cor

| Token | Hex | Origem | Uso |
|---|---|---|---|
| `m1-preto` | #000000 | logo | cabeçalho, primário, títulos |
| `m1-branco` | #FFFFFF | logo | superfícies, texto sobre preto |
| `m1-cimento` | #F0F0EE | suposição | fundo da página |
| `m1-grafite` | #262626 | derivado | texto corrido |
| `m1-chumbo` | #5C5C5C | derivado | texto secundário |
| `m1-aco` | #767676 | derivado | borda de controle |
| `m1-linha` | #D4D4D0 | derivado | divisória decorativa |
| `m1-latao` / `m1-latao-escuro` | #B8955A / #7A5A24 | suposição | acento (sobre preto / sobre claro) |
| `m1-erro` / `m1-erro-fundo` | #A1271E / #F7E4E1 | suposição | erro, ação destrutiva |
| `m1-ok` / `m1-ok-fundo` | #2F6B3E / #E3F0E5 | suposição | sucesso, concluído |
| `m1-neutro-fundo` | #E6E6E3 | derivado | cancelado, fechado, hover |

Por que latão: é o metal das ferragens de cadeiras e navalhas de barbearia clássica, combina com preto sem competir com o logo e fica fora dos acentos "padrão" de interfaces geradas (verde-ácido, terracota). É escolha estética, não dado: não há fonte que diga que a M1 usa latão.

### Contraste calculado (WCAG 2.x)

Razão = (L1 + 0,05) / (L2 + 0,05), com L = luminância relativa sRGB (definição do WCAG 2.2, critério 1.4.3). AA exige 4,5:1 para texto normal, 3:1 para texto grande (≥24px, ou ≥18,66px em negrito) e 3:1 para bordas de controle e anéis de foco (1.4.11).

| Frente | Fundo | Razão | Resultado |
|---|---|---|---|
| m1-preto | m1-branco | 21,00 | AA texto |
| m1-preto | m1-cimento | 18,40 | AA texto |
| m1-grafite | m1-branco | 15,13 | AA texto |
| m1-grafite | m1-cimento | 13,26 | AA texto |
| m1-chumbo | m1-branco | 6,69 | AA texto |
| m1-chumbo | m1-cimento | 5,86 | AA texto |
| m1-chumbo | m1-neutro-fundo | 5,35 | AA texto (selo cancelado) |
| m1-aco | m1-branco | 4,54 | AA texto e borda |
| m1-aco | m1-cimento | 3,98 | só borda/ícone, **não** texto |
| m1-latao | m1-preto | 7,48 | AA texto (acento no cabeçalho) |
| m1-latao-escuro | m1-branco | 6,33 | AA texto, foco |
| m1-latao-escuro | m1-cimento | 5,55 | AA texto |
| m1-erro | m1-branco | 7,44 | AA texto |
| m1-erro | m1-erro-fundo | 6,07 | AA texto |
| m1-ok | m1-branco | 6,38 | AA texto |
| m1-ok | m1-ok-fundo | 5,42 | AA texto |
| m1-linha | m1-branco | 1,49 | **falha**: só decorativa |

Limites: os valores são calculados, não medidos em tela; o anti-aliasing de fontes finas e monitores mal calibrados reduzem o contraste percebido. O WCAG 2.x também é criticado por superestimar contraste de texto claro sobre escuro; o APCA (proposto para o WCAG 3) não foi calculado aqui.

## Tipografia

Ambas no Google Fonts, licença SIL Open Font License (gratuitas, uso comercial permitido).

- **DM Serif Display** (títulos, preços, horários). Serifada de alto contraste com serifas retas, a mais próxima que encontrei do "M1" do logo. **Limite:** a fonte original do logo não foi identificada; é aproximação visual, não correspondência. Só tem peso 400: não use negrito sintético.
- **Archivo** (todo o resto). Grotesca com eixo de largura (62 a 125) e peso variável. O eixo de largura permite a assinatura "BARBEARIA" semi-expandida com espaçamento 0,32em, imitando o logo, sem trazer uma terceira fonte.

Escala (px): 12 selo, 14 rótulo/meta, 16 corpo, 21 subtítulo/preço, 28 título de página, 40 título do catálogo. Entrelinha 1,5 no corpo, 1,1 nos títulos. Caixa-alta espaçada só na assinatura; rótulos ficam em caixa normal.

## Ícone e favicon

O ícone repete o logo: hexágono de ponta para cima com o M1 dentro, desenhado em polígonos (abre igual em qualquer máquina, sem depender de fonte). Três versões em Assets › Logos: `m1-icone.svg` (traço, `currentColor`), `favicon.svg` (≥32px) e `favicon-16.svg` (16px, sem anel interno, M1 maior, porque o anel some nesse tamanho).

## Forma e espaço

Grade de 4px (`esp-1` a `esp-7`). Coluna de conteúdo de 720px (`largura-conteudo`), alinhada à esquerda dentro dela. Botões e selos têm pontas chanfradas (`chanfro`, `chanfro-sm`); o resto usa `raio-card` (2px). Sem sombras: separação por borda e por contraste entre `m1-cimento` e `m1-branco`.

## Componentes

Cabeçalho, Botão, Segmento, Card, Campo, Selo, Alerta e Estado vazio, com previews na aba Components. As classes estão em `frontend/src/styles/componentes.css` (prefixo `m1-`). Referência visual: `docs/design/depois-catalogo.png` e `docs/design/depois-agenda.png`. Status: mapa único em `frontend/src/status.js`; mensagens de erro em `frontend/src/mensagens.js`.

## Microcopy

Tom: direto e cordial, segunda pessoa ("você"), frases curtas. Erro diz o que aconteceu e o que fazer; não pede desculpas. Os textos de regra (prazo de cancelamento, 409 em conflito; o prazo é dúvida em aberto, TODO(duvida-4)) seguem os padrões sugeridos no planejamento e **dependem da validação com o barbeiro**.

### Botões

| Onde | Texto |
|---|---|
| Catálogo | Escolher horário |
| Escolha de horário | Confirmar agendamento |
| Meus agendamentos | (sem botão de consulta: o cliente vê os agendamentos ao entrar) |
| Cancelar (cliente) | Cancelar agendamento / Manter agendamento |
| Serviços | Novo serviço, Salvar serviço, Desativar serviço |
| Funcionamento | Salvar horário, Fechar o dia, Abrir o dia |
| Bloqueios | Bloquear período, Remover bloqueio |
| Agenda | Marcar como concluído, Marcar não compareceu |

Alternativa considerada para "Escolher horário": "Agendar" (atual). Recomendo trocar porque o clique leva à escolha de horário, não conclui o agendamento.

### Erros da API

| Caso | HTTP | Título | Instrução |
|---|---|---|---|
| Horário pego por outra pessoa | 409 | Esse horário acabou de ser reservado. | Escolha outro horário livre abaixo. |
| Fora do funcionamento | 400 | A barbearia está fechada nesse horário. | Neste dia o atendimento vai das {abre} às {fecha}. |
| Serviços passam do fechamento | 400 | Os serviços somam {n} min e passam do fechamento às {fecha}. | Escolha um horário até {limite}. |
| Dia bloqueado | 400 | Esse período está bloqueado pela barbearia. | Escolha outro dia ou horário. |
| Bloqueio com agendamentos | 409 | Há {n} agendamentos confirmados nesse período. | Cancele-os na agenda e bloqueie de novo. (Liste cada um: "10:00 Corte, Diego".) |
| Cancelamento fora do prazo | 400 | O cancelamento online fecha {prazo} antes do horário. | Fale com a barbearia para cancelar. |
| Agendamento não encontrado | 404 | Agendamento não encontrado. | Recarregue a página. |
| Fechamento antes da abertura | 400 | (no campo) O fechamento precisa ser depois da abertura ({abre}). | |
| Sem conexão / 500 | — | Não foi possível falar com a barbearia agora. | Verifique a internet e tente de novo. |

Nota técnica: o front deve montar a mensagem a partir de um código de erro do DRF (ex.: `{"codigo": "horario_ocupado"}`), não exibir o `detail` cru. Isso é recomendação, não algo verificado no código atual.

### Estados vazios

| Tela | Texto | Ação |
|---|---|---|
| Agenda (dia) | Nenhum agendamento em {dia}. | Ver semana |
| Serviços (barbeiro) | Nenhum serviço cadastrado. Cadastre o primeiro para os clientes poderem agendar. | Novo serviço |
| Bloqueios | Nenhum período bloqueado. | — |
| Catálogo (cliente) | A barbearia ainda não publicou serviços. Volte mais tarde. | — |
| Horários do dia (cliente) | Nenhum horário livre em {dia}. | Ver próximo dia |

### Confirmações e sucesso

- Cancelar: título "Cancelar o agendamento de {dia}, às {hora}?", texto "O horário volta a ficar livre para outros clientes.", botões "Cancelar agendamento" / "Manter agendamento".
- Desativar serviço: "Desativar {serviço}?" / "Ele sai do catálogo. Agendamentos já marcados continuam." / "Desativar serviço" / "Manter ativo".
- Sucesso ao agendar: "Agendamento confirmado." + "Você acompanha e cancela em Meus agendamentos." O sistema consulta por login; **não há código de comprovante** (decisão do projeto: o sistema vale sobre o protótipo do manual).

### Status

`confirmado` → Confirmado · `concluido` → Concluído · `cancelado` → Cancelado · `nao_compareceu` → Não compareceu.

## Aplicar no React (prompt para o Claude Code local)

Copie `tokens.css` e `componentes.css` (estão na pasta do projeto, em `barbearia/design/`) e os SVGs para o seu repositório, depois envie:

```
Aplique o manual de design da M1 Barbearia no frontend React + Vite.
1. Crie frontend/src/styles/tokens.css e componentes.css com o conteúdo que colei e importe ambos em main.jsx, antes de qualquer outro CSS. Remova as cores azul-marinho e o fundo creme atuais.
2. Adicione no index.html o <link> do Google Fonts que está no topo de tokens.css e troque o favicon por public/favicon.svg (com favicon-16.svg como alternativa de 16px).
3. Substitua estilos inline e classes antigas pelas classes m1- (m1-topo, m1-btn, m1-btn--primario, m1-btn--perigo, m1-segmento, m1-card, m1-opcao, m1-campo, m1-input, m1-selo--{status}, m1-alerta, m1-vazio). Use só os tokens; nenhum hex novo no código.
4. Crie um mapa único status -> rótulo -> classe (confirmado, concluido, cancelado, nao_compareceu) e use em toda a agenda.
5. Troque os textos pelos da tabela de microcopy (botões, erros 400/409, vazios). Centralize as mensagens de erro em um arquivo mensagens.js indexado pelo código de erro da API.
6. Não mude regras de negócio, endpoints nem testes do back-end. Rode os testes do front e o lint ao final e me mostre o diff por tela.
```
