# ============================================================
# REGISTRO DE ERRORES Y EJECUCIONES
# ============================================================
import os
import logging
import threading
import sys
from datetime import datetime

from rutas import BASE_DIR


# ============================================================
# DIRECTORIO DE LOGS
# ============================================================
LOG_DIR = os.path.join(
    BASE_DIR,
    "logs"
)

os.makedirs(
    LOG_DIR,
    exist_ok=True
)


# ============================================================
# ARCHIVO DE LOG DE ESTA EJECUCIÓN
# ============================================================
FECHA = datetime.now().strftime(
    "%Y-%m-%d_%H-%M-%S"
)

LOG_FILE = os.path.join(
    LOG_DIR,
    f"whatsappbot_{FECHA}.log"
)


# ============================================================
# CONFIGURACIÓN
# ============================================================
logger = logging.getLogger("WhatsAppBot")

logger.setLevel(logging.DEBUG)

logger.propagate = False

formato = logging.Formatter(
    "%(asctime)s | %(levelname)s | "
    "%(threadName)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

archivo = logging.FileHandler(
    LOG_FILE,
    encoding="utf-8"
)

archivo.setLevel(logging.DEBUG)
archivo.setFormatter(formato)

logger.addHandler(archivo)


# ============================================================
# FUNCIONES
# ============================================================
def registrar(mensaje, nivel="info"):

    nivel = nivel.lower()

    if nivel == "error":
        logger.error(mensaje)

    elif nivel == "warning":
        logger.warning(mensaje)

    elif nivel == "debug":
        logger.debug(mensaje)

    else:
        logger.info(mensaje)


def registrar_excepcion(contexto):

    logger.exception(contexto)


# ============================================================
# EXCEPCIONES NO CONTROLADAS
# ============================================================
def manejar_excepcion(tipo, valor, tb):

    logger.critical(
        "Excepción no controlada",
        exc_info=(tipo, valor, tb)
    )


sys.excepthook = manejar_excepcion


# ============================================================
# EXCEPCIONES EN HILOS
# ============================================================
def manejar_excepcion_hilo(args):

    logger.critical(
        f"Excepción no controlada en hilo "
        f"{args.thread.name}",
        exc_info=(
            args.exc_type,
            args.exc_value,
            args.exc_traceback
        )
    )


threading.excepthook = manejar_excepcion_hilo


registrar(
    "=" * 60
)

registrar(
    "INICIO DE EJECUCIÓN DE WHATSAPP BOT"
)

registrar(
    f"Directorio del programa: {BASE_DIR}"
)

registrar(
    f"Archivo de registro: {LOG_FILE}"
)

registrar(
    "=" * 60
)