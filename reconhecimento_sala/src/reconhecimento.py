"""Reconhecimento na câmera de entrada.

Aplica a região válida e o tamanho mínimo de rosto, rastreia trilhas entre quadros,
detecta o cruzamento da linha virtual no sentido de entrada e só então compara o
embedding da trilha com a galeria (faixas: reconhecido, incerto, novo).
Nunca chama um modelo diretamente: usa apenas a interface de src/modelos/.
"""
