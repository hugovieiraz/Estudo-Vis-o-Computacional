"""Ponto de entrada do serviço de captura e processamento.

Etapa 1: captura da câmera de entrada em thread, análise de 4 quadros por
segundo, reconhecimento com YuNet + SFace e galeria no SQLite.

Uso:
    python main.py                     # câmera de entrada do config.yaml (webcam 0)
    python main.py --fonte video.mp4   # arquivo de vídeo
    python main.py --sem-janela        # sem janela (só log)

Tecla q fecha a janela.
Opções previstas (etapas futuras):
    --configurar-linha   abre a imagem da câmera para marcar a linha de entrada e a região válida
    --avancar-dias N     avança o relógio simulado N dias (demonstração do alerta de ausência)
"""
from __future__ import annotations

import argparse
import logging
import time

import cv2

from src import banco
from src.config import camera_de_identificacao, carregar_config
from src.captura import Captura
from src.galeria import Galeria
from src.modelos import criar_modelo_rostos
from src.reconhecimento import INCERTO, NOVO, PENDENTE, PEQUENO, RECONHECIDO, Reconhecedor
from src.relogio import criar_relogio

CORES = {  # BGR
    RECONHECIDO: (0, 180, 0),     # verde
    INCERTO: (0, 200, 230),       # amarelo
    NOVO: (230, 120, 0),          # azul
    PENDENTE: (230, 120, 0),      # azul
    PEQUENO: (150, 150, 150),     # cinza
}


def desenhar(quadro, resultados, fps_analise: float) -> None:
    for r in resultados:
        x, y, w, h = r.caixa
        cor = CORES[r.faixa]
        cv2.rectangle(quadro, (x, y), (x + w, y + h), cor, 2)
        texto = r.rotulo or {INCERTO: "incerto", PENDENTE: "novo?", PEQUENO: ""}.get(r.faixa, "")
        if r.similaridade is not None:
            texto = f"{texto} {r.similaridade:.2f}".strip()
        if texto:
            cv2.putText(quadro, texto, (x, max(15, y - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, cor, 2)
    cv2.putText(quadro, f"analise: {fps_analise:.1f} q/s", (10, 22),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)


def main() -> None:
    parser = argparse.ArgumentParser(description="Reconhecimento facial na entrada (Etapa 1)")
    parser.add_argument("--config", help="caminho do config.yaml (padrão: o da pasta do projeto)")
    parser.add_argument("--fonte", help="sobrepõe a fonte da câmera de entrada (índice, arquivo ou RTSP)")
    parser.add_argument("--sem-janela", action="store_true")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    config = carregar_config(args.config)
    cfg_rec = config["reconhecimento"]
    camera = camera_de_identificacao(config)
    fonte = args.fonte if args.fonte is not None else camera.get("fonte", 0)

    relogio = criar_relogio(config.get("relogio"))
    modelo = criar_modelo_rostos(cfg_rec, config["caminhos"]["modelos"])
    conexao = banco.conectar(config["caminhos"]["banco"])
    galeria = Galeria(conexao, modelo.nome, modelo.dimensao, relogio)
    reconhecedor = Reconhecedor(modelo, galeria, relogio, cfg_rec)
    logging.info("Modelo %s (embedding %d), limiares %s, %d pessoas na galeria",
                 modelo.nome, modelo.dimensao, reconhecedor.limiares, galeria.total_pessoas())

    intervalo = 1.0 / float(cfg_rec.get("quadros_por_segundo_analisados", 4))
    captura = Captura(fonte, camera.get("nome", "entrada")).iniciar()
    ultimo_numero, resultados, fps = 0, [], 0.0
    proxima = time.monotonic()
    try:
        while not captura.terminou:
            numero, quadro = captura.ler()
            if quadro is None:
                time.sleep(0.05)
                continue
            agora = time.monotonic()
            if agora >= proxima and numero != ultimo_numero:
                inicio = agora
                resultados = reconhecedor.processar(quadro)
                for r in resultados:
                    if r.faixa == NOVO:
                        logging.info("Pessoa nova: %s", r.rotulo)
                fps = 0.8 * fps + 0.2 * (1.0 / max(intervalo, time.monotonic() - inicio))
                ultimo_numero = numero
                proxima = inicio + intervalo
            if args.sem_janela:
                time.sleep(0.01)
                continue
            desenhar(quadro, resultados, fps)
            cv2.imshow("Reconhecimento - entrada (q para sair)", quadro)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        captura.parar()
        if not args.sem_janela:
            cv2.destroyAllWindows()
        conexao.close()


if __name__ == "__main__":
    main()
