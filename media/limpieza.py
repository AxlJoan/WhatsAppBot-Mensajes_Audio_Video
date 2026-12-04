import subprocess
from rutas import ADB_EXE

TIMEOUT_LIMPIEZA = 20

def _log(sesion, mensaje):
    logger = getattr(sesion, "logger", None)

    if logger:
        logger(mensaje)
    else:
        print(mensaje)

def eliminar_archivo_del_dispositivo(
    device_id,
    archivo,
    sesion=None
):
    if not archivo:
        return True

    ruta = archivo.get("ruta")

    if not ruta:
        return True

    _log(
        sesion,
        f"Eliminando archivo temporal del dispositivo: {ruta}"
    )

    try:
        resultado = subprocess.run(
            [
                str(ADB_EXE),
                "-s",
                device_id,
                "shell",
                "rm",
                "-f",
                ruta
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=TIMEOUT_LIMPIEZA,
            check=False
        )

        if resultado.returncode != 0:
            _log(
                sesion,
                "Error eliminando archivo temporal: "
                f"{resultado.stderr.strip()}"
            )
            return False

        _log(
            sesion,
            "Archivo temporal eliminado correctamente."
        )

        return True

    except subprocess.TimeoutExpired:
        _log(
            sesion,
            "Tiempo agotado eliminando el archivo temporal."
        )
        return False

    except Exception as e:
        _log(
            sesion,
            f"Error durante la limpieza del archivo: {e}"
        )
        return False