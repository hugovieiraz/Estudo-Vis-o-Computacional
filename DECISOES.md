# Decisões do projeto

Registro das mudanças em relação à ESPECIFICACAO.md. Formato: data, o que mudou, por quê.

## 2026-11-30 — Etapa 0 (estrutura inicial)

- **Python 3.11.** A especificação deixava 3.10 ou 3.11. O 3.11 é mais rápido em CPU e tem rodas prontas de opencv-python, onnxruntime e insightface.
- **Código dentro de `reconhecimento_sala/`.** Na raiz do repositório ficam só os documentos (CLAUDE.md, ESPECIFICACAO.md, roteiro_mvp.md, DECISOES.md, README.md) e o .gitignore.
- **Limiares por modelo no config.yaml** (`reconhecimento.limiares.sface` e `.buffalo_l`), em vez de um único conjunto. A própria especificação pede limiares por modelo; o exemplo de config tinha só os valores do ArcFace (0.45/0.30/0.60/0.90). Para o SFace o ponto de partida é 0.36 (sugestão da documentação do OpenCV); os demais valores do SFace são estimativas até a calibração.
- **Dimensão do embedding vem do modelo.** A seção 6 dizia "BLOB float32 de 512", mas o SFace (padrão) gera 128. A tabela de templates deve guardar o modelo e a dimensão de cada embedding.
- **InsightFace em `requirements-pesquisa.txt`**, separado do `requirements.txt`, porque os pesos são só para uso não comercial.
- **Novos itens no config:** seção `caminhos` (banco, fotos, modelos, logs) e `lotacao.modelo`, para não haver caminho fixo no código.

## 2026-12-01 — Etapa 1 (captura e reconhecimento)

- **Confirmação em vários quadros já na Etapa 1**, só para criar pessoa nova: um rosto abaixo de `limiar_novo` precisa aparecer em `confirmacao_quadros.necessarios` (3) quadros analisados dentro da `janela` (5) antes de virar `desconhecido_NNN`, e o template salvo é a média desses quadros. Sem isso, um quadro borrado ou de lado criava IDs duplicados, o que quebra o critério de pronto da Etapa 1. O rastreamento completo e a linha virtual continuam na Etapa 2.
- **Tabela `meta` no banco** guarda o modelo e a dimensão do embedding da galeria. Se o config.yaml trocar de modelo e já houver templates, o programa para com o erro `ModeloIncompativel` pedindo para recadastrar, em vez de comparar embeddings incompatíveis. Cada template também guarda `modelo` e `dimensao`.
- **Schema parcial:** nesta etapa o banco tem só `meta`, `pessoas` e `templates`. As demais tabelas (autorizados, presencas, alertas, lotacao) entram nas etapas que as usam, pela mesma migração idempotente.
- **`ferramentas/baixar_modelos.py`** baixa YuNet e SFace do OpenCV Zoo e confere o SHA-256.

