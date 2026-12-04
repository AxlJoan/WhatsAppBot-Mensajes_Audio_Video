# ============================================================
# GESTOR DE APPIUM
# ============================================================

import os
import subprocess
import time
import urllib.request
import urllib.error
import threading
from urllib.parse import urlparse

from rutas import (
    APPIUM_DIR,
    NODE_DIR,
    APPIUM_COMMAND,
    APPIUM_HOME,
    ANDROID_DIR,
    PLATFORM_TOOLS_DIR,
    BUILD_TOOLS_DIR,
)

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 4723

STARTUP_TIMEOUT = 30
CHECK_INTERVAL = 1

# ============================================================
# APPIUM MANAGER
# ============================================================

class AppiumManager:

    def __init__(
        self,
        server_url=None
    ):

        self.server_url = (
            server_url
            or f"http://{DEFAULT_HOST}:{DEFAULT_PORT}"
        )

        self.process = None

        self.host, self.port = (
            self._obtener_host_puerto()
        )

    # ========================================================
    # LOG
    # ========================================================

    def _log(
        self,
        mensaje
    ):

        print(
            f"[APPIUM] {mensaje}"
        )

    # ========================================================
    # OBTENER HOST Y PUERTO
    # ========================================================

    def _obtener_host_puerto(self):

        try:

            url = urlparse(
                self.server_url
            )

            host = (
                url.hostname
                or DEFAULT_HOST
            )

            port = (
                url.port
                or DEFAULT_PORT
            )

            return host, port

        except Exception:

            return (
                DEFAULT_HOST,
                DEFAULT_PORT
            )

    # ========================================================
    # URL STATUS
    # ========================================================

    def _status_url(self):

        return (
            f"http://{self.host}:{self.port}/status"
        )

    # ========================================================
    # COMPROBAR SI APPIUM ESTÁ DISPONIBLE
    # ========================================================

    def esta_disponible(self):

        try:

            respuesta = urllib.request.urlopen(
                self._status_url(),
                timeout=2
            )

            respuesta.close()

            return True

        except (
            urllib.error.URLError,
            urllib.error.HTTPError,
            TimeoutError,
            ConnectionError,
            OSError
        ):

            return False

        except Exception:

            return False

    # ========================================================
    # ESPERAR APPIUM
    # ========================================================

    def esperar(self):

        self._log(
            "Esperando a que el servidor "
            "Appium esté disponible..."
        )

        inicio = time.time()

        while True:

            if self.esta_disponible():

                self._log(
                    "[OK] Servidor Appium disponible."
                )

                return True

            transcurrido = (
                time.time() - inicio
            )

            if (
                transcurrido
                >= STARTUP_TIMEOUT
            ):

                self._log(
                    "[ERROR] Tiempo de espera "
                    "agotado."
                )

                return False

            time.sleep(
                CHECK_INTERVAL
            )

    def _leer_salida(self):
        if self.process is None or self.process.stdout is None:
            return

        try:
            for linea in self.process.stdout:
                linea = linea.rstrip()

                if linea:
                    self._log(linea)

        except Exception as e:
            self._log(
                f"[AVISO] Error leyendo salida de Appium: {e}"
            )

    # ========================================================
    # COMPROBAR RUNTIME
    # ========================================================

    def comprobar_runtime(self):

        self._log(
            "Comprobando runtime local..."
        )

        if not os.path.exists(
            APPIUM_COMMAND
        ):

            self._log(
                "[ERROR] No se encontró "
                "el Appium local."
            )

            self._log(
                f"Ruta esperada: "
                f"{APPIUM_COMMAND}"
            )

            self._log(
                "[INFO] Ejecuta primero:"
            )

            self._log(
                "       python setup.py"
            )

            return False

        self._log(
            "[OK] Appium local encontrado."
        )

        self._log(
            f"      {APPIUM_COMMAND}"
        )

        return True

    # ========================================================
    # INICIAR APPIUM
    # ========================================================

    def iniciar(self):

        self._log("")
        self._log(
            "=" * 60
        )
        self._log(
            "INICIANDO SERVIDOR APPIUM"
        )
        self._log(
            "=" * 60
        )

        self._log(
            f"Servidor: {self.server_url}"
        )

        # ----------------------------------------------------
        # COMPROBAR SI YA ESTÁ CORRIENDO
        # ----------------------------------------------------

        if self.esta_disponible():

            self._log(
                "[OK] Appium ya está ejecutándose."
            )

            self._log(
                "[INFO] Se utilizará el "
                "servidor existente."
            )

            return True

        # ----------------------------------------------------
        # COMPROBAR RUNTIME
        # ----------------------------------------------------

        if not self.comprobar_runtime():

            return False

        # ----------------------------------------------------
        # INICIAR
        # ----------------------------------------------------

        self._log(
            "[INFO] Appium no está ejecutándose."
        )

        self._log(
            "[INFO] Iniciando Appium local..."
        )

        comando = [
            APPIUM_COMMAND,
            "--address",
            self.host,
            "--port",
            str(self.port)
        ]

        # Entorno para Appium
        entorno = os.environ.copy()
        entorno["APPIUM_HOME"] = APPIUM_HOME

        entorno["ANDROID_HOME"] = ANDROID_DIR
        entorno["ANDROID_SDK_ROOT"] = ANDROID_DIR

        path_actual = entorno.get("PATH", "")

        entorno["PATH"] = os.pathsep.join([
            NODE_DIR,
            PLATFORM_TOOLS_DIR,
            BUILD_TOOLS_DIR,
            path_actual,
        ])

        self._log(
            "Comando:"
        )

        self._log(
            " ".join(comando)
        )

        try:

            self.process = subprocess.Popen(
                comando,
                cwd=APPIUM_DIR,
                env=entorno,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace"
            )

        except FileNotFoundError:

            self._log(
                "[ERROR] No se pudo ejecutar "
                "el Appium local."
            )

            self._log(
                f"Ruta: {APPIUM_COMMAND}"
            )

            return False

        except Exception as e:

            self._log(
                f"[ERROR] No se pudo iniciar "
                f"Appium: {e}"
            )

            return False

        self._log(
            "[OK] Proceso Appium iniciado."
        )

        self._log(
            f"PID: {self.process.pid}"
        )

        hilo_logs = threading.Thread(
            target=self._leer_salida,
            daemon=True
        )

        hilo_logs.start()

        # ----------------------------------------------------
        # ESPERAR SERVIDOR
        # ----------------------------------------------------

        if self.esperar():

            return True

        # ----------------------------------------------------
        # ERROR
        # ----------------------------------------------------

        self._log(
            "[ERROR] Appium no respondió "
            "correctamente."
        )

        self.detener()

        return False

    # ========================================================
    # DETENER
    # ========================================================

    def detener(self):

        self._log("")
        self._log(
            "=" * 60
        )
        self._log(
            "DETENIENDO SERVIDOR APPIUM"
        )
        self._log(
            "=" * 60
        )

        # ----------------------------------------------------
        # NO TENEMOS PROCESO PROPIO
        # ----------------------------------------------------

        if self.process is None:

            self._log(
                "[INFO] No hay un proceso Appium "
                "iniciado por este administrador."
            )

            self._log(
                "[INFO] No se detendrá "
                "el servidor existente."
            )

            return

        # ----------------------------------------------------
        # YA TERMINÓ
        # ----------------------------------------------------

        if self.process.poll() is not None:

            self._log(
                "[INFO] El proceso Appium "
                "ya había terminado."
            )

            self.process = None

            return

        # ----------------------------------------------------
        # CERRAR PROCESO
        # ----------------------------------------------------

        self._log(
            f"[INFO] Cerrando proceso Appium "
            f"(PID {self.process.pid})..."
        )

        try:

            self.process.terminate()

            try:

                self.process.wait(
                    timeout=10
                )

                self._log(
                    "[OK] Proceso Appium detenido."
                )

            except subprocess.TimeoutExpired:

                self._log(
                    "[AVISO] Appium no respondió "
                    "al cierre."
                )

                self._log(
                    "[INFO] Forzando terminación..."
                )

                self.process.kill()

                self.process.wait()

                self._log(
                    "[OK] Proceso Appium terminado."
                )

        except Exception as e:

            self._log(
                f"[ERROR] No se pudo detener "
                f"Appium: {e}"
            )

        finally:

            self.process = None

    # ========================================================
    # CERRAR
    # ========================================================

    def cerrar(self):

        self.detener()