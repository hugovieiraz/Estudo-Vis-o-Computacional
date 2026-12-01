# Roteiro do projeto — Reconhecimento facial + contagem de lotação

Projeto de longo prazo, feito em dupla com o Claude Code. **Este é um escopo inicial, não um contrato**: comecem pelo básico (Etapa 1) e mudem as etapas seguintes conforme forem aprendendo com os testes. Cada etapa termina com algo funcionando e testável.

## Visão: do MVP ao produto

| Fase | Objetivo | Onde roda |
|---|---|---|
| **MVP** (Etapas 0–4) | Provar que funciona com a webcam e com vocês dois | Notebook de vocês |
| **Piloto** (Etapas 5–6) | Um local real, câmeras de verdade, voluntários com termo assinado, métricas | Notebook no local |
| **Produto** (depois) | Instalação simples, vários locais, atualização remota, contrato de dados (LGPD) com o cliente | Mini PC no local + painel acessível de fora |

Decisão já tomada pensando no produto: os modelos de IA ficam atrás de uma interface trocável e o padrão usa só modelos com licença comercial (YuNet + SFace para rostos, YOLOX para pessoas). Assim o MVP não precisa ser reescrito para virar produto.

---

## Como trabalhar em dupla

**Regra de ouro:** cada um trabalha numa etapa ou parte diferente por vez. Nunca os dois pedindo ao Claude Code para mexer no mesmo arquivo ao mesmo tempo.

| Situação | Ferramenta |
|---|---|
| Guardar e juntar o código dos dois | Git, com o Claude Code fazendo tudo ("salva e envia o que eu fiz", "puxa o que meu amigo fez") |
| Programar juntos ao vivo no notebook da câmera | VS Code + extensão **Live Share** (o amigo entra pelo link e vê/edita/usa o terminal do seu notebook) |
| Combinar quem faz o quê | Lista de tarefas simples (ex.: Trello, Notion ou um arquivo `TAREFAS.md` no projeto) |

**Divisão sugerida:**
- **Pessoa A:** câmera, reconhecimento, linha virtual, presença (o "motor").
- **Pessoa B:** banco de dados, painel, dashboards, gerador de dados sintéticos (a "interface").
- As duas partes conversam só pelo banco SQLite, então dá para trabalhar em paralelo a partir da Etapa 2.

---

## Etapa 0 — Preparar o projeto (os dois juntos, ~1 dia)

Prompt para o Claude Code:

```
Crie a estrutura inicial de um projeto Python chamado reconhecimento_sala, conforme a especificação em ESPECIFICACAO.md (cole aqui ou anexe o prompt completo).
Nesta etapa NÃO implemente funcionalidades. Faça apenas:
1. Estrutura de pastas e arquivos vazios com docstrings explicando o papel de cada um.
2. config.yaml com os valores iniciais da especificação.
3. requirements.txt, .gitignore (ignorar dados/, .venv/, modelos baixados) e README inicial em português.
4. Um arquivo CLAUDE.md na raiz com as regras do projeto (abaixo).
5. Inicializar o Git, fazer o primeiro commit e me explicar em 5 linhas como meu colega baixa o projeto e como cada um envia as mudanças.
```

Conteúdo para o `CLAUDE.md` (o Claude Code lê esse arquivo sozinho em toda conversa, dos dois):

```
# Regras do projeto
- MVP acadêmico (UFCG) que deve evoluir para produto vendável: reconhecimento facial na entrada + contagem de lotação, processamento local (fog), notebook antigo só com CPU.
- ESPECIFICACAO.md é a visão inicial do projeto, não uma regra fixa. Implemente só o que a etapa atual pedir. Quando decidirmos mudar algo, atualize a ESPECIFICACAO.md e anote a decisão em DECISOES.md (data + o que mudou + por quê).
- Código, comentários, README e interface em português do Brasil.
- Duas pessoas trabalham no projeto: antes de começar, puxe as mudanças mais recentes; ao terminar, rode os testes, faça commit com mensagem clara em português e envie.
- Nunca salvar vídeo. Câmera interna nunca salva imagem nem identidade.
- Painel sempre em tema claro, visual limpo.
- Toda mudança de comportamento precisa de teste em tests/.
- Só usar modelos e bibliotecas com licença que permita uso comercial (MIT, Apache, BSD). Modelos só-pesquisa (ex.: InsightFace) apenas como opção de comparação, nunca como padrão.
```

---

## Etapa 1 — MVP: reconhecer rostos na webcam (Pessoa A)

```
Etapa 1 da ESPECIFICACAO.md. Implemente só:
- Captura da webcam (índice 0) em thread, analisando 4 quadros por segundo.
- Detecção + embedding com YuNet + SFace (OpenCV), atrás da interface de modelos (src/modelos/).
- Galeria simples no SQLite: cada rosto novo vira desconhecido_001, 002...; rosto conhecido mostra o ID.
- Janela com caixa, ID e similaridade.
Teste comigo e com meu colega na frente da webcam. Me diga o que testar.
```

**Pronto quando:** cada um de vocês aparece com um ID fixo e o sistema não cria IDs novos para a mesma pessoa.

---

## Etapa 2 — Presença, linha virtual e alertas (Pessoa A)

```
Etapa 2 da ESPECIFICACAO.md: linha virtual de entrada + região válida (com modo --configurar-linha), rastreamento, confirmação em vários quadros, anti-duplicação de 60 min, galeria com vários templates e atualização, alerta de ausência com relógio simulado. Inclua os testes da especificação. Aceite também um arquivo de vídeo como fonte para testar a linha.
```

**Pronto quando:** atravessar a linha para dentro gera presença, para fora não gera nada, e `--avancar-dias 15` gera o alerta.

---

## Etapa 3 — Painel e cadastro (Pessoa B, em paralelo com a Etapa 2)

```
Etapa 3 da ESPECIFICACAO.md: painel Streamlit em tema claro com as páginas Ao vivo (status), Rotular desconhecidos (só autorizados no seletor, exclusão automática em 48 h), Pessoas (renomear, mesclar, excluir), Presenças e Alertas. Cadastro de autorizados com número do termo físico. Use o banco que já existe; se precisar mudar o schema, faça migração e avise no commit.
```

**Pronto quando:** dá para rotular um desconhecido pelo painel e ver as presenças dele.

---

## Etapa 4 — Contagem de lotação e dashboards (Pessoa B)

```
Etapa 4 da ESPECIFICACAO.md: contagem com YOLOX nano em ONNX (classe person, mediana de 5 quadros por minuto), gerador de 1 mês de dados sintéticos, página Lotação/Análise com mapa de calor dia × hora, média e pico por dia (seg, qua, sex, dom), série do mês, exportar CSV.
```

**Pronto quando:** o painel mostra um mês de dados sintéticos e a contagem ao vivo da webcam.

---

## Etapa 5 — Câmeras de verdade (os dois)

```
Etapa 5 da ESPECIFICACAO.md: duas câmeras IP via RTSP em threads separadas, reconexão automática, medição de FPS e CPU. URLs no config.yaml.
```

**Pronto quando:** as duas câmeras rodam juntas no notebook por 1 hora sem travar.

---

## Etapa 6 — Calibração e testes com a equipe (os dois)

```
Etapa 6 da ESPECIFICACAO.md: ferramenta de calibração dos limiares, ferramentas de gerenciamento e um roteiro de testes que gere as métricas do PDF (taxa de acerto, falso positivo, duplicatas, erro de contagem, FPS).
```

**Pronto quando:** vocês têm uma tabela de resultados para mostrar ao professor.
