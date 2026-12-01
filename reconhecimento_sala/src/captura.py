"""Captura de vídeo em thread separada.

A thread lê quadros o mais rápido que a câmera entrega e guarda só o mais
recente. Quem analisa (4 quadros por segundo) pega sempre o último quadro e os
atrasados são descartados, então o vídeo nunca acumula atraso.
"""
from __future__ import annotations

import logging
import threading
import time
from typing import Callable

import cv2
import numpy as np

log = logging.getLogger(__name__)


def _abrir_opencv(fonte):
    return cv2.VideoCapture(fonte)


class Captura:
    def __init__(self, fonte: int | str, nome: str = "camera",
                 abrir: Callable = _abrir_opencv, espera_max_s: float = 30.0):
        self.fonte = int(fonte) if isinstance(fonte, str) and fonte.isdigit() else fonte
        self.nome = nome
        self._abrir = abrir
        self._espera_max_s = espera_max_s
        self._trava = threading.Lock()
        self._quadro: np.ndarray | None = None
        self._numero = 0
        self._parar = threading.Event()
        self._thread: threading.Thread | None = None
        self.online = False
        self.terminou = False  # fim de arquivo de vídeo

    @property
    def eh_arquivo(self) -> bool:
        return isinstance(self.fonte, str) and not self.fonte.lower().startswith(("rtsp://", "http://", "https://"))

    def iniciar(self) -> "Captura":
        self._thread = threading.Thread(target=self._laco, name=f"captura-{self.nome}", daemon=True)
        self._thread.start()
        return self

    def parar(self) -> None:
        self._parar.set()
        if self._thread is not None:
            self._thread.join(timeout=3)

    def ler(self) -> tuple[int, np.ndarray | None]:
        """Devolve (número do quadro, cópia do quadro mais recente) ou (0, None)."""
        with self._trava:
            if self._quadro is None:
                return self._numero, None
            return self._numero, self._quadro.copy()

    def _laco(self) -> None:
        espera = 1.0
        while not self._parar.is_set():
            cap = self._abrir(self.fonte)
            if cap is None or not cap.isOpened():
                self.online = False
                log.warning("Câmera %s (%s) não abriu; tentando de novo em %.0f s", self.nome, self.fonte, espera)
                self._parar.wait(espera)
                espera = min(espera * 2, self._espera_max_s)
                continue
            log.info("Câmera %s aberta", self.nome)
            self.online = True
            espera = 1.0
            atraso_arquivo = self._atraso_arquivo(cap)
            while not self._parar.is_set():
                ok, quadro = cap.read()
                if not ok or quadro is None:
                    break
                with self._trava:
                    self._quadro = quadro
                    self._numero += 1
                if atraso_arquivo:
                    time.sleep(atraso_arquivo)  # arquivo: tocar na velocidade real
            cap.release()
            self.online = False
            if self.eh_arquivo:
                self.terminou = True
                log.info("Fim do arquivo de vídeo %s", self.fonte)
                return
            if not self._parar.is_set():
                log.warning("Câmera %s parou de enviar quadros; reconectando", self.nome)

    def _atraso_arquivo(self, cap) -> float:
        if not self.eh_arquivo:
            return 0.0
        fps = cap.get(cv2.CAP_PROP_FPS) or 0
        return 1.0 / fps if fps > 0 else 1.0 / 30
