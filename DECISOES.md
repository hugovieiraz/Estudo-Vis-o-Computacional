# Decisões do projeto

Registro das mudanças em relação à ESPECIFICACAO.md. Formato: data, o que mudou, por quê.

## 2026-11-30 — Etapa 0 (estrutura inicial)

- **Python 3.11.** A especificação deixava 3.10 ou 3.11. O 3.11 é mais rápido em CPU e tem rodas prontas de opencv-python, onnxruntime e insightface.
- **Código dentro de `reconhecimento_sala/`.** Na raiz do repositório ficam só os documentos (CLAUDE.md, ESPECIFICACAO.md, roteiro_mvp.md, DECISOES.md, README.md) e o .gitignore.
- **Limiares por modelo no config.yaml** (`reconhecimento.limiares.sface` e `.buffalo_l`), em vez de um único conjunto. A própria especificação pede limiares por modelo; o exemplo de config tinha só os valores do ArcFace (0.45/0.30/0.60/0.90). Para o SFace o ponto de partida é 0.36 (sugestão da documentação do OpenCV); os demais valores do SFace são estimativas até a calibração.
- **Dimensão do embedding vem do modelo.** A seção 6 dizia "BLOB float32 de 512", mas o SFace (padrão) gera 128. A tabela de templates deve guardar o modelo e a dimensão de cada embedding.
- **InsightFace em `requirements-pesquisa.txt`**, separado do `requirements.txt`, porque os pesos são só para uso não comercial.
- **Novos itens no config:** seção `caminhos` (banco, fotos, modelos, logs) e `lotacao.modelo`, para não haver caminho fixo no código.
