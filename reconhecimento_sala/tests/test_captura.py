import time

import numpy as np

from src.captura import Captura


class CameraFalsa:
    """Imita cv2.VideoCapture: entrega quadros numerados (o valor do pixel é o número)."""

    def __init__(self, total=50, abre=True):
        self.total, self.abre, self.n = total, abre, 0

    def isOpened(self):
        return self.abre

    def read(self):
        if self.n >= self.total:
            return False, None
        self.n += 1
        time.sleep(0.001)
        return True, np.full((4, 4, 3), self.n % 256, dtype=np.uint8)

    def get(self, _):
        return 0

    def release(self):
        pass


def esperar(condicao, limite=2.0):
    fim = time.monotonic() + limite
    while time.monotonic() < fim and not condicao():
        time.sleep(0.01)
    return condicao()


def test_ler_devolve_sempre_o_quadro_mais_recente():
    camera = CameraFalsa(total=30)
    cap = Captura("rtsp://teste", abrir=lambda _: camera).iniciar()
    try:
        assert esperar(lambda: camera.n >= 30)
        numero, quadro = cap.ler()
        assert numero == 30 and quadro[0, 0, 0] == 30
    finally:
        cap.parar()


def test_ler_devolve_copia():
    cap = Captura("rtsp://teste", abrir=lambda _: CameraFalsa(total=1)).iniciar()
    try:
        assert esperar(lambda: cap.ler()[1] is not None)
        _, q = cap.ler()
        q[:] = 255
        assert cap.ler()[1][0, 0, 0] == 1
    finally:
        cap.parar()


def test_arquivo_de_video_termina_no_fim():
    cap = Captura("video.mp4", abrir=lambda _: CameraFalsa(total=5)).iniciar()
    try:
        assert esperar(lambda: cap.terminou)
    finally:
        cap.parar()


def test_camera_que_nao_abre_tenta_de_novo():
    tentativas = []

    def abrir(_):
        tentativas.append(1)
        return CameraFalsa(abre=len(tentativas) >= 2, total=3)

    cap = Captura(0, abrir=abrir, espera_max_s=0.05)
    cap.iniciar()
    try:
        assert esperar(lambda: cap.ler()[1] is not None, limite=3.0)
        assert len(tentativas) >= 2
    finally:
        cap.parar()


def test_fonte_numerica_em_texto_vira_indice():
    assert Captura("0").fonte == 0
    assert not Captura(0).eh_arquivo
    assert Captura("rtsp://x").eh_arquivo is False
