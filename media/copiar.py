
import os
import subprocess
import time
import uuid
from rutas import ADB_EXE

TIMEOUT_PUSH = 180
TIMEOUT_COMANDO = 15

def _log(sesion, mensaje):
    logger = getattr(sesion, "logger", None)

    if logger:
        logger(mensaje)
    else:
        print(mensaje)

def _ejecutar_adb(device_id, argumentos, timeout=TIMEOUT_COMANDO):
    comando = [
        str(ADB_EXE),
        "-s",
        device_id,
        *argumentos
    ]
    return subprocess.run(
        comando,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False
    )

def verificar_archivo_en_dispositivo(
    device_id,
    archivo,
    sesion=None
):
    ruta = archivo["ruta"]

    _log(
        sesion,
        f"Verificando archivo físicamente en el dispositivo: {ruta}"
    )

    try:
        resultado = _ejecutar_adb(
            device_id,
            ["shell", "ls", "-l", ruta]
        )

        salida = resultado.stdout.strip()
        error = resultado.stderr.strip()

        if resultado.returncode == 0 and salida:
            _log(
                sesion,
                f"Archivo verificado correctamente: {ruta}"
            )
            return True

        _log(
            sesion,
            f"No se pudo verificar el archivo. "
            f"Error: {error or salida}"
        )

        return False

    except subprocess.TimeoutExpired:
        _log(
            sesion,
            "Tiempo agotado verificando el archivo en el dispositivo."
        )
        return False

    except Exception as e:
        _log(
            sesion,
            f"Error verificando archivo en dispositivo: {e}"
        )
        return False

def copiar_al_dispositivo(
    device_id,
    ruta,
    sesion=None
):
    if not os.path.isfile(ruta):
        _log(
            sesion,
            f"No existe el archivo local: {ruta}"
        )
        return None

    try:
        nombre_original = os.path.basename(ruta)

        extension = os.path.splitext(
            nombre_original
        )[1].lower()

        nombre_temporal = (
            f"whatsapp_test_{uuid.uuid4().hex}{extension}"
        )

        destino = f"/sdcard/Download/{nombre_temporal}"

        _log(
            sesion,
            f"Copiando archivo al dispositivo: {nombre_original}"
        )

        _log(
            sesion,
            f"Destino temporal: {destino}"
        )

        # 1. Transferir archivo.
        inicio = time.time()

        resultado_push = _ejecutar_adb(
            device_id,
            ["push", ruta, destino],
            timeout=TIMEOUT_PUSH
        )

        duracion = round(time.time() - inicio, 2)

        if resultado_push.returncode != 0:
            _log(
                sesion,
                "Error copiando archivo mediante ADB: "
                f"{resultado_push.stderr.strip()}"
            )
            return None

        _log(
            sesion,
            f"Archivo transferido correctamente en {duracion} segundos."
        )

        if resultado_push.stdout.strip():
            _log(sesion, resultado_push.stdout.strip())

        # 2. Actualizar fecha del archivo.
        resultado_touch = _ejecutar_adb(
            device_id,
            ["shell", "touch", destino]
        )

        if resultado_touch.returncode != 0:
            _log(
                sesion,
                "Advertencia: no se pudo actualizar la fecha "
                "del archivo: "
                f"{resultado_touch.stderr.strip()}"
            )
        else:
            _log(
                sesion,
                "Fecha del archivo actualizada correctamente."
            )

        archivo = {
            "original": nombre_original,
            "temporal": nombre_temporal,
            "ruta": destino,
            "device_name": device_id
        }

        # 3. Comprobar que la copia existe físicamente.
        if not verificar_archivo_en_dispositivo(
            device_id,
            archivo,
            sesion
        ):
            return None

        # 4. Solicitar a Android que actualice MediaStore.
        _log(
            sesion,
            "Solicitando actualización del escáner multimedia..."
        )

        resultado_scan = _ejecutar_adb(
            device_id,
            [
                "shell",
                "am",
                "broadcast",
                "-a",
                "android.intent.action.MEDIA_SCANNER_SCAN_FILE",
                "-d",
                f"file://{destino}"
            ]
        )

        if resultado_scan.returncode != 0:
            _log(
                sesion,
                "Advertencia: no se pudo solicitar el escaneo "
                f"multimedia: {resultado_scan.stderr.strip()}"
            )
        else:
            _log(
                sesion,
                "Solicitud de escaneo multimedia enviada."
            )

            if resultado_scan.stdout.strip():
                _log(
                    sesion,
                    resultado_scan.stdout.strip()
                )

        # No esperar 10 segundos aquí.
        # La disponibilidad visual se comprobará al abrir la galería.

        _log(
            sesion,
            "Archivo preparado para su selección en WhatsApp."
        )

        return archivo

    except subprocess.TimeoutExpired as e:
        _log(
            sesion,
            f"Tiempo agotado durante una operación ADB: {e}"
        )
        return None

    except Exception as e:
        _log(
            sesion,
            f"Error copiando archivo al dispositivo: {e}"
        )
        return None