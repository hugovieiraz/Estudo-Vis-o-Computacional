"""Galeria de templates (embeddings) por pessoa.

Busca pelo máximo da similaridade de cosseno (vetorizada com numpy), regras de
adição de template (limiar de atualização e de redundância), limite de templates
por pessoa e remoção do template automático mais redundante (âncoras nunca saem).
"""
