# Prompt para o Claude Code — protótipo de identificação facial e contagem de ocupação

> Cole tudo abaixo no Claude Code. Se quiser, anexe também o PDF `escopo_reconhecimento_facial.pdf` (estudo de caso), que tem a justificativa de cada decisão.

---

Quero que você construa, do zero, um protótipo funcional de pesquisa acadêmica (Engenharia Elétrica, UFCG). Leia tudo antes de começar, monte um plano curto, e depois implemente **por fases**, testando cada fase antes de passar para a próxima. Escreva código, comentários, README e textos da interface em **português do Brasil**.

## 1. Contexto

Uma sala com uma porta. Duas câmeras enviam vídeo para um **notebook antigo na rede local** (nó de *fog computing*: nada vai para a nuvem):

- **Câmera A (entrada):** identifica pelo rosto quem entra, registra a presença e gera **alerta quando alguém fica 14 dias sem entrar**.
- **Câmera B (interna):** **não identifica ninguém**. Só conta quantas pessoas há na sala a cada minuto e guarda a série para análise (lotação por dia da semana e por horário).

Primeiro teste: **só a webcam do meu notebook** (índice 0), fazendo o papel das duas câmeras. Depois: duas câmeras IP Wi-Fi (ex.: TP-Link Tapo C210) ou celulares antigos com app de câmera IP, ambos via **RTSP**.

Hardware alvo: notebook antigo, **só CPU** (i5 de 4ª geração ou mais novo, 8 GB RAM), Linux ou Windows. Sem GPU.

## 2. Stack

- Python 3.10 ou 3.11 (escolha a versão compatível com os pacotes abaixo e diga qual usou).
- `opencv-python` para captura e exibição.
- **Visão de produto: o projeto começa como MVP acadêmico, mas o objetivo é virar produto vendável.** Por isso, desde o início, todo modelo de IA fica atrás de uma interface trocável (`src/modelos/`), com o modelo escolhido no `config.yaml`:
  - **Rostos — padrão:** YuNet (detecção, licença MIT) + SFace (reconhecimento, licença Apache-2.0), ambos do OpenCV Zoo, via `cv2.FaceDetectorYN` e `cv2.FaceRecognizerSF`. Uso comercial permitido e mais leve para CPU.
  - **Rostos — alternativa para comparação na pesquisa:** InsightFace `buffalo_l` (ArcFace, mais preciso, mas os pesos são só para pesquisa não comercial). Instalação opcional.
  - **Pessoas (contagem) — padrão:** YOLOX nano/tiny em ONNX (licença Apache-2.0), rodando com `onnxruntime` em CPU. Não usar Ultralytics (AGPL-3.0).
  - O resto do código (galeria, presença, painel) nunca chama um modelo diretamente, só a interface. A dimensão do embedding (128 no SFace, 512 no ArcFace) vem do modelo; trocar de modelo exige recadastrar os templates, e o sistema deve avisar isso.
  - Os limiares de similaridade ficam por modelo no `config.yaml` (os valores de SFace e ArcFace são diferentes); a ferramenta de calibração define os valores de cada um.
- `numpy`, `sqlite3` (modo WAL, para o painel ler enquanto o serviço escreve), `pandas`.
- Painel: **Streamlit**, com **tema claro** forçado (`.streamlit/config.toml`), visual limpo. Gráficos com Plotly.
- `pytest` para testes.
- Se a instalação do `insightface` falhar (ex.: no Windows exige Microsoft C++ Build Tools), resolva ou documente o passo exato no README antes de seguir.

## 3. Estrutura sugerida

```
reconhecimento_sala/
  config.yaml            # todos os parâmetros (abaixo)
  main.py                # sobe o serviço de captura/processamento
  painel.py              # Streamlit
  src/
    captura.py           # uma thread por câmera, reconexão automática no RTSP
    reconhecimento.py    # detecção + embedding + busca na galeria
    galeria.py           # templates por pessoa, regras de atualização
    presenca.py          # confirmação em vários quadros, anti-duplicação
    alertas.py           # rotina de ausência (relógio simulado)
    lotacao.py           # contagem de pessoas (câmera B)
    banco.py             # schema SQLite e funções de acesso
    relogio.py           # relógio real ou simulado
  ferramentas/
    cadastrar_fotos.py   # cadastro supervisionado a partir de uma pasta de fotos
    calibrar.py          # sugere limiares a partir dos dados coletados
    gerar_sinteticos.py  # 1 mês de dados artificiais
    gerenciar.py         # renomear, mesclar, excluir pessoa; exportar CSV
  tests/
  dados/                 # banco.db e rostos/ (fora do git)
  README.md
```

## 4. `config.yaml` (valores iniciais)

```yaml
cameras:
  - {nome: entrada, papel: identificacao, fonte: 0}
  - {nome: interna, papel: contagem, fonte: 0}   # na fase de teste a webcam faz os dois papéis
  # depois: fonte: "rtsp://usuario:senha@192.168.0.50:554/stream1"
reconhecimento:
  modelo: sface            # sface (padrão, uso comercial ok) | buffalo_l (só pesquisa)
  det_size: 640
  quadros_por_segundo_analisados: 4
  largura_minima_rosto_px: 80
  # limiares abaixo = ponto de partida; cada modelo tem os seus (ArcFace ~0.45; SFace ~0.36 segundo a documentação do OpenCV). Calibrar com calibrar.py.
  limiar_reconhece: 0.45      # >= reconhece
  limiar_novo: 0.30           # < cria pessoa nova; entre 0.30 e 0.45 = incerto, ignora
  limiar_atualiza: 0.60       # >= pode adicionar template novo
  limiar_redundante: 0.90     # se já tem template com sim >= 0.90, não adiciona
  max_templates_por_pessoa: 10
  confirmacao_quadros: {necessarios: 3, janela: 5}
  regiao_valida: null          # polígono [[x,y],...] da porta; fora dele é ignorado
  linha_entrada: null          # {p1: [x,y], p2: [x,y], sentido_entrada: "p1->p2 à esquerda"}
  cadastro_automatico: true   # false = só reconhece quem foi cadastrado manualmente
  exclusao_desconhecidos_horas: 48
presenca:
  intervalo_anti_duplicacao_min: 60
alertas:
  dias_sem_entrar: 14
  horario_rotina: "07:00"
lotacao:
  intervalo_s: 60
  quadros_por_amostra: 5      # salva a MEDIANA das contagens
  confianca_minima: 0.5
  regiao_interesse: null      # polígono opcional [[x,y],...]
privacidade:
  salvar_foto_rosto: true     # só o recorte pequeno do rosto, nunca vídeo
  tamanho_foto_px: 112
relogio:
  modo: real                  # ou "simulado"
  data_inicial_simulada: null
```

## 5. Requisitos funcionais

### F1 — Cadastro (consentimento antes, rótulo depois)
Fluxo real de uso:
1. **Antes de qualquer coleta**, a pessoa assina um **termo de consentimento em papel** (documento físico, arquivado pela equipe). O operador digita no sistema o nome, a data da assinatura e o número do termo físico na tabela `autorizados` (pelo painel ou importando um CSV). O sistema não guarda imagem do documento.
2. **Durante o uso**, com `cadastro_automatico: true`, todo rosto confirmado com similaridade < `limiar_novo` vira `desconhecido_001`, `desconhecido_002`… (só depois da confirmação em vários quadros, para não criar lixo). Guardar as 3–5 melhores fotos recortadas de cada desconhecido (rosto mais frontal e nítido).
3. **Algum tempo depois do fim do evento**, na página "Rotular desconhecidos" do painel, outra pessoa que conhece quem foi capturado vê as fotos e escolhe o nome **somente numa lista com os autorizados ainda não vinculados**. Ao confirmar: o desconhecido vira a pessoa nomeada, os templates dele passam a ser **âncora** (foram verificados por um humano) e as presenças registradas passam para o nome. Registrar quem rotulou e quando (auditoria). Se o autorizado já tiver cadastro, fazer **mesclar** em vez de criar outro.
4. **Exclusão automática:** um job apaga (foto, templates e presenças) todo desconhecido não nomeado após `exclusao_desconhecidos_horas` (padrão 48). Registrar no log quantos foram apagados, sem guardar nada deles.
5. Também manter o cadastro direto a partir de fotos (`ferramentas/cadastrar_fotos.py --nome "Fulano" --pasta fotos/fulano/`), usado nos testes com a equipe; exige que o nome esteja em `autorizados`.

### F2 — Linha virtual de entrada, reconhecimento e registro (câmera A)
**Regra central: só é processado e guardado o rosto de quem ATRAVESSA a linha de entrada para dentro da sala.** Quem passa na rua, fica parado na porta ou aparece ao fundo nunca é salvo nem vai para a fila de rotulagem.

- **Máscara de região:** no `config.yaml`, um polígono `regiao_valida` (área da porta e logo depois dela). Detecções fora do polígono são descartadas antes de qualquer outra etapa (isso corta a rua visível pela porta/janela).
- **Tamanho mínimo:** ignorar rostos com largura < `largura_minima_rosto_px` (quem está longe, na rua, aparece pequeno).
- **Rastreamento:** associar a mesma pessoa entre quadros (IoU das caixas, ou ByteTrack se ficar mais robusto). Cada trilha guarda **só em memória** os embeddings dos últimos quadros.
- **Linha virtual:** `linha_entrada: {p1: [x,y], p2: [x,y], sentido_entrada: ...}` no config. Quando o centro da trilha cruza a linha **no sentido de entrada**, a trilha vira uma "entrada" e só então segue para o reconhecimento/cadastro. Cruzamento no sentido de saída é ignorado (não registra nada). Trilha que some sem cruzar → embeddings descartados da memória, nada vai para o disco.
- **Reconhecimento da entrada:** usar a média (ou o melhor) dos embeddings da trilha. Nota da pessoa = **máximo** da similaridade de cosseno com os templates dela (busca vetorizada com numpy).
- Três faixas: `< limiar_novo` → vira desconhecido (fluxo F1); entre os limiares → **incerto**, registra só "entrada não identificada" na contagem, sem guardar rosto; `>= limiar_reconhece` → reconhecido.
- **Presença:** grava (pessoa, data_hora, câmera, similaridade). Sai e entra de novo dentro de `intervalo_anti_duplicacao_min` → não grava outra presença. Atualiza `ultima_entrada`. (Para o alerta de ausência só importa se a pessoa veio no dia.)
- **Modo de configuração visual:** comando `python main.py --configurar-linha` abre a imagem da câmera para eu clicar os 2 pontos da linha, a seta do sentido e o polígono da região válida, e salva no config.
- Janela ao vivo: desenhar a linha, a região válida, as trilhas, nome/ID, similaridade e cor por faixa (verde = reconhecido, amarelo = incerto, azul = novo, cinza = ainda não cruzou). Tecla `q` sai.
- Teste com vídeo gravado: aceitar um arquivo de vídeo como fonte, para testar a linha sem precisar de gente passando ao vivo.

### F3 — Alerta de ausência
- Rotina diária (e um comando manual) verifica pessoas ativas cuja `ultima_entrada` é anterior a `agora − dias_sem_entrar`. Gera alerta: **"Fulano não entra há 15 dias — última vez em 12/11/2026 (quarta-feira)"**. Não duplica alerta aberto; fecha automaticamente quando a pessoa volta.
- **Relógio simulado** (`src/relogio.py`): todo o código usa `relogio.agora()`, nunca `datetime.now()` direto. Comando `python main.py --avancar-dias 15` (ou botão no painel) para demonstrar o alerta ao professor sem esperar duas semanas.
- Saída do alerta: painel + log. Deixe uma função `notificar(alerta)` vazia com comentário para futura integração (e-mail/WhatsApp); não implementar envio.

### F4 — Atualização de templates (barba, cabelo, óculos, envelhecimento)
- Ao reconhecer com similaridade `>= limiar_atualiza`, adicionar o embedding como template novo **somente se** não houver template da pessoa com similaridade `>= limiar_redundante`.
- Ao exceder `max_templates_por_pessoa`, remover o template **automático** mais redundante (maior similaridade média com os demais); empate → o mais antigo. Âncoras nunca saem.
- Registrar no banco data e origem de cada template, para análise posterior da deriva ao longo do tempo.

### F5 — Contagem de lotação (câmera B)
- A cada `intervalo_s`: pegar `quadros_por_amostra` quadros, rodar o detector de pessoas (YOLOX, classe person, `confianca_minima`), filtrar pela região de interesse se houver, salvar a **mediana** com data_hora e dia da semana.
- **Não salvar nenhuma imagem nem identidade** dessa câmera.

### F6 — Painel (Streamlit, tema claro)
Páginas:
1. **Ao vivo:** status de cada câmera (online/offline, FPS processado), últimas 20 entradas com miniatura, lotação atual.
2. **Rotular desconhecidos:** fotos de cada desconhecido, tempo restante até a exclusão automática, seletor só com autorizados ainda não vinculados, botões confirmar e descartar. Também cadastro de autorizados (nome, data da assinatura, número do termo físico) e importação por CSV.
3. **Pessoas:** galeria com foto, nome, nº de templates, última entrada; renomear, **mesclar** duas pessoas (junta templates e presenças), **excluir** pessoa com todos os dados (direito de exclusão da LGPD), botão de cadastro.
4. **Presenças:** tabela filtrável por pessoa e período; frequência por pessoa.
5. **Alertas:** abertos e resolvidos; botão "avançar relógio simulado".
6. **Lotação / análise:** mapa de calor dia da semana × hora (média); média e pico por dia, com filtro de dias (padrão: segunda, quarta, sexta, domingo); série diária do mês; horário de maior lotação; comparação entre semanas; exportar CSV. Mostrar claramente quando os dados são sintéticos.

### F7 — Ferramentas
- `gerar_sinteticos.py --dias 30`: gera presenças de ~40 pessoas fictícias (frequências diferentes, algumas que param de vir para disparar alertas) e lotação minuto a minuto nos dias de uso (seg, qua, sex, dom) com picos em horários plausíveis e ruído. Tudo com coluna `sintetico = 1`, e comando para apagar só os sintéticos.
- `calibrar.py`: a partir dos embeddings coletados (e de pares rotulados quando houver), plota histogramas das similaridades "mesma pessoa" × "pessoas diferentes" e sugere `limiar_reconhece` para uma taxa de falso casamento alvo (ex.: 1e-4).
- `gerenciar.py`: renomear, mesclar, excluir, exportar presenças e lotação em CSV.

## 6. Banco de dados (SQLite)

Tabelas: `autorizados` (nome, data_assinatura, numero_termo_fisico, pessoa_id nulo até ser vinculado, rotulado_por, rotulado_em), `pessoas`, `templates` (embedding como BLOB float32 de 512, flag `ancora`, `origem`, `criado_em`, caminho da foto), `presencas`, `alertas`, `lotacao` (`data_hora`, `dia_semana`, `camera`, `contagem`, `sintetico`). Índices nas colunas de data. Migração inicial idempotente.

## 7. Requisitos não funcionais

- Roda em CPU num notebook antigo: analisar só N quadros por segundo; a captura roda em thread separada e sempre usa o quadro mais recente (descarta atrasados), para o vídeo não acumular atraso.
- Reconexão automática do RTSP com espera crescente; câmera caída não derruba a outra.
- Logs em arquivo com rotação. Medir e mostrar FPS e uso de CPU.
- Tudo configurável pelo `config.yaml`; nenhum caminho fixo no código.
- Dados (`dados/`) fora do git; `.gitignore` adequado.

## 8. Testes (pytest)

- Galeria: busca pelo máximo de similaridade; regras de adicionar, redundância e remoção (âncora nunca sai) — use vetores sintéticos, sem câmera.
- Linha virtual: trilhas sintéticas que cruzam para dentro geram entrada; para fora, não; trilha que não cruza não deixa nada salvo.
- Presença: anti-duplicação de 60 min (sai e entra de novo = uma presença).
- Rotulagem: só autorizados aparecem no seletor; rotular transfere templates e presenças; desconhecido não rotulado some após 48 h (relógio simulado).
- Alertas: com relógio simulado, pessoa que some por 15 dias gera alerta; ao voltar, alerta fecha; não duplica.
- Lotação: mediana; dia da semana correto.
- Gerador sintético e painel carregam sem erro.

## 9. Fases (teste cada uma e me mostre antes de seguir)

1. Ambiente + reconhecimento ao vivo na webcam + cadastro automático + banco.
2. Presenças, confirmação temporal, anti-duplicação, galeria com atualização de templates, alertas com relógio simulado + testes.
3. Contagem de lotação, gerador de dados sintéticos, painel Streamlit completo.
4. Suporte a 2 câmeras RTSP em threads, reconexão, medição de desempenho.
5. Ferramentas de calibração e gerenciamento, README final.

## 10. README (português)

Instalação passo a passo (Linux e Windows), como rodar `main.py` e o painel, como cadastrar alguém, como trocar a webcam por câmeras RTSP (exemplo de URL da Tapo e de app de câmera IP no celular), como **demonstrar o alerta de 14 dias com o relógio simulado**, como gerar e apagar dados sintéticos, como posicionar as câmeras (entrada: ~1,8–2,0 m, de frente para quem entra, sem contraluz; interna: canto alto) e uma seção curta de LGPD (assinatura do termo antes da coleta; só autorizados podem ser nomeados; desconhecidos apagados em 48 h; exclusão dos dados ao final).

Ao terminar cada fase, rode os testes, rode o sistema e me diga exatamente o que testar.
