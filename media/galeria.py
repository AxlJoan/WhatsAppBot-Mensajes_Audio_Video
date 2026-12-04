import re
import time
import subprocess
from datetime import datetime
from selenium.webdriver.common.by import By
from rutas import ADB_EXE

TIMEOUT_BUSQUEDA_MEDIA = 15
INTERVALO_BUSQUEDA = 0.5
TIEMPO_REESCANEO = 3
TIMEOUT_ADB = 15

def _log(sesion, mensaje):

    logger = getattr(sesion, "logger", None)

    if logger:
        logger(mensaje)
    else:
        print(mensaje)

def obtener_fecha_media(descripcion):

    if not descripcion:
        return None

    texto = descripcion.strip()

    for caracter in ("\u200e", "\u200f", "\u202a", "\u202c"):
        texto = texto.replace(caracter, "")

    patron = re.search(
        r"fecha\s+"
        r"(\d{1,2})\s+de\s+"
        r"(enero|febrero|marzo|abril|mayo|junio|"
        r"julio|agosto|septiembre|octubre|noviembre|diciembre)"
        r"\s+de\s+(\d{4})\s+"
        r"(\d{1,2}):(\d{2})\s*"
        r"([ap]\.?\s*m\.?)?",
        texto.lower()
    )

    if not patron:
        return None

    dia, mes_texto, anio, hora, minuto, periodo = patron.groups()

    meses = {
        "enero": 1,
        "febrero": 2,
        "marzo": 3,
        "abril": 4,
        "mayo": 5,
        "junio": 6,
        "julio": 7,
        "agosto": 8,
        "septiembre": 9,
        "octubre": 10,
        "noviembre": 11,
        "diciembre": 12,
    }

    hora = int(hora)
    minuto = int(minuto)

    if periodo:

        periodo = periodo.replace(".", "").replace(" ", "")

        if periodo == "pm" and hora < 12:
            hora += 12

        elif periodo == "am" and hora == 12:
            hora = 0

    try:

        return datetime(
            int(anio),
            meses[mes_texto],
            int(dia),
            hora,
            minuto
        )

    except (ValueError, KeyError):

        return None

def solicitar_reescaneo(sesion, ruta_dispositivo):
    try:

        resultado = subprocess.run(
            [
                ADB_EXE,
                "-s",
                sesion.device_id,
                "shell",
                "am",
                "broadcast",
                "-a",
                "android.intent.action.MEDIA_SCANNER_SCAN_FILE",
                "-d",
                f"file://{ruta_dispositivo}"
            ],
            capture_output=True,
            text=True,
            timeout=TIMEOUT_ADB,
            encoding="utf-8",
            errors="replace"
        )

        if resultado.returncode == 0:

            _log(
                sesion,
                "[OK] Se solicitó un nuevo escaneo multimedia."
            )

            return True

        _log(
            sesion,
            f"[AVISO] Falló el segundo escaneo: "
            f"{resultado.stderr.strip()}"
        )

        return False

    except subprocess.TimeoutExpired:

        _log(
            sesion,
            "[AVISO] Timeout solicitando el segundo escaneo."
        )

        return False

    except Exception as e:

        _log(
            sesion,
            f"[AVISO] Error solicitando escaneo: {e}"
        )

        return False


def seleccionar_media_mas_reciente(
    sesion,
    tipo,
    fecha_referencia,
    ruta_dispositivo,
    timeout=TIMEOUT_BUSQUEDA_MEDIA
):

    """
    Busca el archivo multimedia de tipo foto o video.

    Consulta periódicamente la galería para dar tiempo
    a Android a indexar el archivo recién copiado.

    Solicita un segundo escaneo ADB después de 3 segundos
    si todavía no encuentra un candidato válido.

    Solo selecciona archivos cuya fecha sea igual o posterior
    al minuto de referencia de la operación.
    """

    tipo = tipo.lower()

    if tipo not in ("foto", "video"):

        _log(
            sesion,
            f"[ERROR] Tipo multimedia no válido: {tipo}"
        )

        return False

    fecha_minima = fecha_referencia.replace(
        second=0,
        microsecond=0
    )

    inicio = time.monotonic()
    reescaneo_realizado = False

    _log(sesion, "")
    _log(sesion, "=" * 60)
    _log(sesion, f"BUSCANDO {tipo.upper()} EN DESCARGAS")
    _log(sesion, "=" * 60)

    _log(
        sesion,
        f"[INFO] Fecha mínima aceptada: {fecha_minima}"
    )

    while time.monotonic() - inicio < timeout:

        transcurrido = time.monotonic() - inicio

        # ----------------------------------------------------
        # SEGUNDO ESCANEO
        # ----------------------------------------------------

        if (
            not reescaneo_realizado
            and transcurrido >= TIEMPO_REESCANEO
        ):

            reescaneo_realizado = True

            _log(
                sesion,
                "[AVISO] El archivo todavía no aparece. "
                "Solicitando segundo escaneo multimedia..."
            )

            solicitar_reescaneo(
                sesion,
                ruta_dispositivo
            )

        # ----------------------------------------------------
        # CONSULTAR GALERÍA
        # ----------------------------------------------------

        try:

            elementos = sesion.driver.find_elements(
                By.ID,
                "com.whatsapp:id/media_item_view"
            )

        except Exception as e:

            _log(
                sesion,
                f"[AVISO] Error consultando galería: {e}"
            )

            time.sleep(INTERVALO_BUSQUEDA)
            continue

        media_mas_reciente = None
        fecha_mas_reciente = None

        # ----------------------------------------------------
        # RECORRER ELEMENTOS
        # ----------------------------------------------------

        for indice, elemento in enumerate(elementos, 1):

            try:

                descripcion = (
                    elemento.get_attribute("content-desc")
                    or ""
                )

                texto = (
                    elemento.get_attribute("text")
                    or ""
                )

                combinado = f"{descripcion} {texto}".lower()

                if tipo not in combinado:
                    continue

                fecha_media = obtener_fecha_media(
                    descripcion
                )

                if fecha_media is None:
                    continue

                # No aceptar archivos anteriores a esta operación.
                if fecha_media < fecha_minima:
                    continue

                if (
                    fecha_mas_reciente is None
                    or fecha_media > fecha_mas_reciente
                ):

                    fecha_mas_reciente = fecha_media
                    media_mas_reciente = elemento

            except Exception:

                continue

        # ----------------------------------------------------
        # SELECCIONAR SI EXISTE CANDIDATO
        # ----------------------------------------------------

        if media_mas_reciente is not None:

            try:

                # Volver a comprobar el elemento antes de hacer click.
                descripcion = (
                    media_mas_reciente.get_attribute("content-desc")
                    or ""
                )

                fecha_final = obtener_fecha_media(descripcion)

                if fecha_final is None or fecha_final < fecha_minima:

                    time.sleep(INTERVALO_BUSQUEDA)
                    continue

                _log(
                    sesion,
                    f"[OK] {tipo.capitalize()} encontrado."
                )

                _log(
                    sesion,
                    f"[INFO] Fecha: {fecha_final}"
                )

                _log(
                    sesion,
                    f"[INFO] Descripción: {descripcion}"
                )

                media_mas_reciente.click()

                _log(
                    sesion,
                    f"[OK] {tipo.capitalize()} seleccionado."
                )

                return True

            except Exception as e:

                _log(
                    sesion,
                    f"[AVISO] No se pudo seleccionar el elemento: {e}"
                )

        # ----------------------------------------------------
        # ESPERA ADAPTATIVA
        # ----------------------------------------------------

        time.sleep(INTERVALO_BUSQUEDA)

    _log(
        sesion,
        f"[ERROR] No apareció un {tipo} válido "
        f"después de {timeout} segundos."
    )

    return False