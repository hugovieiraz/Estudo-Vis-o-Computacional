"""Contratos (interfaces) dos modelos.

- Detector/reconhecedor de rostos: detecta rostos num quadro e gera o embedding
  de cada um. Informa a dimensão do embedding (128 no SFace, 512 no ArcFace).
- Detector de pessoas: devolve as caixas da classe pessoa com confiança.
Trocar o modelo de rosto exige recadastrar os templates; o sistema deve avisar.
"""
