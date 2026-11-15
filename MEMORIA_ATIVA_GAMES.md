# MEMÓRIA ATIVA — CAPITANIA V5 GAMES
**Classificação:** Documento Técnico de Estado Real (Auditado e Livre de Simulações)  
**Última Atualização:** 15 de Novembro de 2026  
**Status do Projeto:** Repositório de Protótipos de Jogos HTML5 Canvas (42 Cartuchos 9:16)  
**Execução Local:** Porta `:3012` (servidor HTTP estático de arquivos) e `:3014` (retransmissor WebSocket simples)  

---

## 1. O QUE É ESTE REPOSITÓRIO (A REALIDADE TÉCNICA)

Este repositório contém uma coleção de **42 protótipos de jogos em HTML5 Canvas 2D** estruturados na proporção vertical 9:16 (1080x1920) para testes em navegadores e inserção em softwares de transmissão (OBS Studio, Streamlabs, etc.) via Browser Source.

Cada cartucho é uma **Prova de Conceito (PoC)** contendo:
- Loop básico de renderização em Canvas (`requestAnimationFrame`).
- Efeitos sonoros gerados dinamicamente via `AudioContext` da Web Audio API (osciladores senoidais/triangulares).
- Escuta de eventos locais via `BroadcastChannel`, `window.addEventListener('message')` e `window.addEventListener('v5_event')`.
- Gaveta de testes manuais na base da tela (tecla `D`) para forçar ações de teste sem depender de live externa.

---

## 2. O QUE FUNCIONA DE VERDADE NO AMBIENTE LOCAL

1. **Execução dos Jogos no Navegador:**
   - Abertura direta dos arquivos `catalogo_jogos/<slug>/index.html`.
   - Controles locais por teclado e clique de mouse.
   - No jogo `roxingo_runner`: controles por toque (mobile), pulo, pulo duplo e slide funcionais em Canvas 2D.
2. **Retransmissor WebSocket Simples (`src/bridge/v5_live_bridge_server.py` na porta :3014):**
   - Servidor FastAPI leve com gerenciador de salas (`/ws/live/{streamer}`).
   - Endpoint `POST /api/v1/event`: recebe payload JSON (`{"streamer": "...", "type": "comment", "comment": "1"}`) e retransmite para os WebSockets conectados na sala.
3. **Portal Estático Local (`index.html`):**
   - Página HTML única servida na porta `:3012` que permite selecionar qualquer um dos 42 cartuchos e carregá-lo dentro de um iframe que simula as proporções de uma tela vertical de smartphone.

---

## 3. O QUE NÃO ESTÁ IMPLEMENTADO / O QUE FOI EXPURGADO

Por determinação expressa do Comandante Supremo, todas as informações inverídicas, mocks que fingiam soluções e cascas sem backend real foram **expurgadas do repositório**:

1. **NÃO EXISTE GATEWAY DE PAGAMENTO OU COBRANÇA:**
   - Não há trilho PIX, não há contrato Polygon PoS, não há integração Stripe conectada neste repositório.
   - Todas as telas de "Checkout Soberano" com alertas fictícios e botões de simulação de compra foram **removidas**. A tabela de planos no portal é meramente uma proposta de preços futura, com botões desativados.
2. **NÃO EXISTE SISTEMA DE LICENÇAS OU DRM:**
   - As funções que geravam tokens falsos com datas de expiração fictícias (`data/streamer_licenses.json`) foram **deletadas**.
   - Os cartuchos rodam livremente de forma estática local, sem autenticação contra bancos de dados.
3. **NÃO EXISTEM ROBÔS DE SCRAPING DE CHAT NESTE REPOSITÓRIO:**
   - Este repositório NÃO se conecta diretamente ao TikTok Live nem ao YouTube Live.
   - Para que um jogo responda ao chat real de uma live, um robô externo (scraper/conector) precisa capturar as mensagens da live e enviá-las via HTTP POST para `http://localhost:3014/api/v1/event`.
4. **TELEMETRIA FALSA FOI PURGADA:**
   - Foram eliminados de todos os cartuchos os disparos `postMessage` com métricas congeladas e hardcoded (`frameDrops: 0, isHealthy: true`).
5. **RELATÓRIOS FABRICADOS FORAM DELETADOS:**
   - A pasta `relatorios/` e arquivos de status falso `task92*.json` foram **excluídos**.
   - Foram eliminados os scripts de teste circulares que apenas verificavam se arquivos markdown possuíam checkboxes `[x]`.

---

## 4. INVENTÁRIO REAL DOS 42 CARTUCHOS (PROTÓTIPOS)

| # | Pasta | Nome | Tipo de Mecânica |
|---|---|---|---|
| **01** | `01_cabo_de_guerra_neon` | Cabo de Guerra Neon | Disputa de tração 1v1 pilotada por votos 1 ou 2 |
| **01B** | `01b_cabo_de_guerra_elementos` | Cabo de Guerra dos Elementos | Variação visual térmica Fogo vs Gelo |
| **02** | `02_plinko_pachinko_fortuna` | Plinko da Fortuna | Bolinhas caindo entre pinos físicos |
| **03** | `03_corrida_avatares_holding` | Corrida dos Avatares | Pista vertical com carros disputando posições |
| **04** | `04_boss_raid_cooperativo` | Boss Raid | Barra de HP decrescente sob comandos de ataque |
| **05** | `05_roleta_desafios_live` | Roleta de Desafios | Roleta circular com física de desaceleração |
| **06** | `06_batalha_dos_baloes` | Estouro de Balão | Balões crescendo conforme volume de votos |
| **07** | `07_pendulo_destruidor` | Pêndulo da Demolição | Oscilação pendular contra obstáculos |
| **08** | `08_caca_tesouro_coordenadas` | Caça ao Baú de Ouro | Grade 4x4 de coordenadas |
| **09** | `09_tsunami_de_curtidas` | Tsunami de Likes | Disputa de maré e nível de água |
| **10** | `10_queda_dos_blocos` | Tetris da Discórdia | Matriz de blocos caindo por colunas |
| **11** | `11_queda_de_braco_titas` | Queda de Braço dos Titãs | Indicador de torque e equilíbrio central |
| **12** | `12_pachinko_pinball_neon` | Pachinko Pinball | Queda de esferas com canaletas |
| **13** | `13_cascata_de_moedas` | Cascata de Moedas | Simulador de coin-pusher |
| **14** | `14_vortex_gravitacional` | Vortex Gravitacional | Partículas orbitando atrator central |
| **15** | `15_corrida_maluca_espacial` | Corrida Maluca Espacial | Corrida vertical de foguetes |
| **16** | `16_arrancada_noturna_neon` | Arrancada Noturna Neon | Pista reta de arrancada 402m |
| **17** | `17_caca_niquel_neon_777` | Caça-Níquel Neon | Roletes giratórios estilo slot machine |
| **18** | `18_roleta_russa_baloes` | Roleta Russa de Balões | Sorteio eliminatório com estouro |
| **19** | `19_defesa_da_torre_chat` | Defesa da Torre | Inimigos descendo em pistas verticais |
| **20** | `20_subida_da_montanha_sagrada` | Subida da Montanha | Escalada vertical com obstáculos |
| **21** | `21_batata_quente_explosiva` | Batata Quente Explosiva | Passagem de bomba temporizada entre avatares |
| **22** | `22_ponte_de_vidro_quebradico` | Ponte de Vidro | Escolha binária de degraus (1 ou 2) |
| **23** | `23_sobrevivencia_na_lava` | Sobrevivência na Lava | Plataformas afundando em área hostil |
| **24** | `24_campo_minado_neon` | Campo Minado Neon | Grade 5x5 com coordenadas |
| **25** | `25_batalha_naval_live` | Batalha Naval | Grade de disparos marítimos |
| **26** | `26_guerra_dos_tanques_neon` | Guerra dos Tanques | Balística 2D de artilharia |
| **27** | `27_meteoro_defensor` | Meteoro Defensor | Canhões espaciais orbitais |
| **28** | `28_labirinto_pacman_neon` | Labirinto Pacman | Navegação em grid 2D |
| **29** | `29_basquete_street_neon` | Basquete Street | Arremessos parabólicos contra cesta móvel |
| **30** | `30_gol_de_penalti_live` | Gol de Pênalti | Disparos de futebol em 5 cantos do gol |
| **31** | `31_guitar_hero_neon` | Guitar Hero da Live | Notas descendo em faixas musicais |
| **32** | `32_corte_de_frutas_neon` | Corte de Frutas Neon | Lâminas fatiando alvos arremessados |
| **33** | `33_corrida_de_cavalos_retro` | Corrida de Cavalos | Hipódromo de 4 raias |
| **34** | `34_pinball_galactico` | Pinball Galáctico | Mesa vertical com flippers e bumpers |
| **35** | `35_quiz_frenetico_holding` | Quiz da Holding | Votação de alternativas de perguntas |
| **36** | `36_pula_corda_extremo` | Pula-Corda Extremo | Rotação de corda e tempo de salto |
| **37** | `37_torre_de_blocos_equilibrada` | Torre de Blocos | Jenga vertical com remoção de peças |
| **38** | `38_fuga_da_prisao_espacial` | Fuga da Prisão Espacial | Esquiva vertical contínua |
| **39** | `39_alvo_movel_snipers` | Alvo Móvel dos Snipers | Tiro ao alvo com mira móvel |
| **40** | `40_duelo_de_magicos_neon` | Duelo de Mágicos | Colisão central de raios de energia |
| **RX** | `roxingo_runner` | Roxingo Runner | Endless runner 2D em telhados com pulo, duplo pulo e slide |

---

## 5. REGRAS PARA O FUTURO DO PROJETO

1. **Nunca simular funcionamento de backend que não existe.** Se um gateway ou banco de dados não estiver conectado e rodando, o código deve retornar erro explícito ou marcar a funcionalidade como indisponível.
2. **Nunca inventar testes circulares.** Testes devem verificar a sintaxe real (`node --check`), integridade de arquivos e conexões de rede ativas, e não a presença de strings de propaganda em arquivos markdown.
3. **Não usar métricas de telemetria congeladas.** Qualquer medição de performance deve ser calculada a partir do tempo real de execução (`performance.now()`), e nunca com constantes fictícias.
