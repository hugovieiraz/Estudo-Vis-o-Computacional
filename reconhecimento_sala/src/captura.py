"""Captura de vídeo: uma thread por câmera (webcam, arquivo de vídeo ou RTSP).

Sempre entrega o quadro mais recente e descarta os atrasados, para o vídeo não
acumular atraso. Reconexão automática do RTSP com espera crescente; uma câmera
caída não derruba a outra. Mede o FPS de cada câmera.
"""
