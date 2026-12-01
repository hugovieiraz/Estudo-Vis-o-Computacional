"""Alertas de ausência.

Rotina diária (e comando manual) que gera alerta para quem está há mais de N dias
sem entrar, sem duplicar alerta aberto e fechando-o quando a pessoa volta.
Inclui `notificar(alerta)` vazia, reservada para integração futura (e-mail/WhatsApp).
"""
