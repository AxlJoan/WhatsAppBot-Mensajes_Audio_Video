
import os
import time
from datetime import datetime
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from .navegacion import (
    abrir_whatsapp,
    abrir_menu_adjuntos,
    abrir_galeria,
)

from .imagenes import (
    seleccionar_carpeta_galeria,
)

from media.copiar import (
    copiar_al_dispositivo,
)

from media.galeria import (
    seleccionar_media_mas_reciente,
)

from media.limpieza import (
    eliminar_archivo_del_dispositivo,
)

# ============================================================
# LOG
# ============================================================
def _log(sesion, mensaje):

    logger = getattr(
        sesion,
        "logger",
        None
    )

    if logger:
        logger(mensaje)
    else:
        print(mensaje)

# ============================================================
# PREPARAR ENVÍO
# ============================================================
def preparar_envio_video(
    sesion,
    caption=None
):

    driver = sesion.driver

    _log(sesion, "")
    _log(sesion, "=" * 60)
    _log(sesion, "VERIFICANDO PANTALLA DE ENVÍO")
    _log(sesion, "=" * 60)

    try:

        WebDriverWait(
            driver,
            10
        ).until(
            EC.presence_of_element_located(
                (
                    By.ID,
                    "com.whatsapp:id/send_media_btn"
                )
            )
        )

        _log(
            sesion,
            "[OK] send_media_btn encontrado."
        )

    except Exception as e:

        _log(
            sesion,
            f"[ERROR] No apareció send_media_btn: {e}"
        )

        return False

    # --------------------------------------------------------
    # CAPTION
    # --------------------------------------------------------

    if caption:

        _log(
            sesion,
            ""
        )

        _log(
            sesion,
            "Se encontró caption. Intentando escribir..."
        )

        try:

            campo_caption = WebDriverWait(
                driver,
                10
            ).until(
                EC.element_to_be_clickable(
                    (
                        By.ID,
                        "com.whatsapp:id/caption"
                    )
                )
            )

            _log(
                sesion,
                "[OK] Campo caption encontrado."
            )

            campo_caption.send_keys(
                caption
            )

            _log(
                sesion,
                "[OK] Caption escrito."
            )

        except Exception as e:

            _log(
                sesion,
                f"[ERROR] No se pudo escribir caption: {e}"
            )

            return False

    return True

# ============================================================
# ENVIAR MULTIMEDIA
# ============================================================
def enviar_video_media(sesion):

    driver = sesion.driver

    _log(sesion, "")
    _log(
        sesion,
        "Buscando botón de envío multimedia..."
    )

    try:

        boton = WebDriverWait(
            driver,
            15
        ).until(
            EC.element_to_be_clickable(
                (
                    By.ID,
                    "com.whatsapp:id/send_media_btn"
                )
            )
        )

        boton.click()

        _log(
            sesion,
            "[OK] Botón Enviar multimedia pulsado."
        )

        # Se conserva para permitir que WhatsApp
        # procese la subida antes de continuar.
        time.sleep(5)

        return True

    except Exception as e:

        _log(
            sesion,
            f"[ERROR] No se encontró Enviar multimedia: {e}"
        )

        return False

# ============================================================
# ESPERAR CONFIRMACIÓN
# ============================================================
def esperar_confirmacion_envio(
    sesion,
    timeout=120
):

    driver = sesion.driver

    _log(sesion, "")
    _log(sesion, "=" * 60)
    _log(sesion, "ESPERANDO CONFIRMACIÓN DE ENVÍO")
    _log(sesion, "=" * 60)

    inicio = time.time()

    while True:

        transcurrido = int(
            time.time() - inicio
        )

        if transcurrido >= timeout:

            _log(
                sesion,
                f"[ERROR] Se agotó el tiempo de espera "
                f"({timeout} segundos)."
            )

            _log(
                sesion,
                "[ERROR] No se pudo confirmar que "
                "el archivo fue enviado."
            )

            return False

        # ----------------------------------------------------
        # XML
        # ----------------------------------------------------

        try:

            xml = driver.page_source

        except Exception as e:

            _log(
                sesion,
                f"[AVISO] No se pudo obtener "
                f"page_source: {e}"
            )

            time.sleep(2)

            continue

        # ----------------------------------------------------
        # REINTENTAR
        # ----------------------------------------------------

        if "Reintentar" in xml:

            _log(
                sesion,
                "[ERROR] WhatsApp mostró 'Reintentar'."
            )

            _log(
                sesion,
                "[ERROR] El archivo NO se considera enviado."
            )

            return False

        # ----------------------------------------------------
        # BOTÓN
        # ----------------------------------------------------

        try:

            boton_enviar = driver.find_elements(
                By.ID,
                "com.whatsapp:id/send_media_btn"
            )

        except Exception:

            boton_enviar = []

        # ----------------------------------------------------
        # ENVÍO TERMINADO
        # ----------------------------------------------------

        if not boton_enviar:

            _log(
                sesion,
                "[OK] La pantalla de previsualización "
                "ya desapareció."
            )

            _log(
                sesion,
                "[OK] El envío parece haber terminado."
            )

            _log(
                sesion,
                "Esperando confirmación adicional..."
            )

            time.sleep(3)

            try:

                xml_final = driver.page_source

            except Exception:

                xml_final = ""

            if "Reintentar" in xml_final:

                _log(
                    sesion,
                    "[ERROR] Se detectó 'Reintentar' "
                    "después del envío."
                )

                return False

            _log(
                sesion,
                "[OK] No se detectó ningún error de envío."
            )

            _log(
                sesion,
                "[OK] Envío confirmado."
            )

            return True

        _log(
            sesion,
            f"Esperando envío... "
            f"{transcurrido}s / {timeout}s"
        )

        time.sleep(2)

# ============================================================
# ENVÍO COMPLETO DE VIDEO
# ============================================================
def enviar_video(
    sesion,
    ruta,
    caption=None
):

    archivo = None

    try:

        # ----------------------------------------------------
        # VALIDAR
        # ----------------------------------------------------

        _log(sesion, "")
        _log(sesion, "=" * 60)
        _log(sesion, "ENVÍO DE VIDEO")
        _log(sesion, "=" * 60)

        _log(
            sesion,
            f"Video solicitado: {ruta}"
        )

        if not ruta:

            _log(
                sesion,
                "[ERROR] No se recibió una ruta de video."
            )

            return False

        if not os.path.isfile(ruta):

            _log(
                sesion,
                "[ERROR] El archivo no existe en la computadora."
            )

            _log(
                sesion,
                f"Ruta: {ruta}"
            )

            return False

        # ----------------------------------------------------
        # INFORMACIÓN PC
        # ----------------------------------------------------

        try:

            fecha_modificacion = os.path.getmtime(
                ruta
            )

            _log(
                sesion,
                "[OK] Archivo encontrado en PC."
            )

            _log(
                sesion,
                f"[INFO] Tamaño: "
                f"{os.path.getsize(ruta)} bytes"
            )

            _log(
                sesion,
                f"[INFO] Timestamp PC: "
                f"{fecha_modificacion}"
            )

        except Exception as e:

            _log(
                sesion,
                f"[AVISO] No se pudo obtener "
                f"información adicional del archivo: {e}"
            )

        # ----------------------------------------------------
        # WHATSAPP
        # ----------------------------------------------------

        _log(
            sesion,
            ""
        )

        _log(
            sesion,
            "Abriendo WhatsApp..."
        )

        if not abrir_whatsapp(sesion):

            _log(
                sesion,
                "[ERROR] No se pudo abrir WhatsApp."
            )

            return False

        # ----------------------------------------------------
        # FECHA DE REFERENCIA Y COPIA
        # ----------------------------------------------------

        _log(
            sesion,
            ""
        )

        _log(
            sesion,
            "Copiando video al dispositivo..."
        )

        # Se captura justo antes de copiar.
        # El selector compartido utiliza esta referencia
        # para descartar medios anteriores.
        fecha_referencia = datetime.now()

        archivo = copiar_al_dispositivo(
            sesion.device_id,
            ruta,
            sesion
        )

        if not archivo:

            _log(
                sesion,
                "[ERROR] No se pudo copiar "
                "el video al dispositivo."
            )

            return False

        _log(
            sesion,
            "[OK] Video copiado al dispositivo."
        )

        _log(
            sesion,
            f"[INFO] Archivo temporal: "
            f"{archivo.get('temporal')}"
        )

        ruta_dispositivo = archivo.get("ruta")

        _log(
            sesion,
            f"[INFO] Ruta dispositivo: "
            f"{ruta_dispositivo}"
        )

        if not ruta_dispositivo:

            _log(
                sesion,
                "[ERROR] No se recibió la ruta "
                "del video en el dispositivo."
            )

            return False

        _log(
            sesion,
            f"[INFO] Fecha de referencia: "
            f"{fecha_referencia}"
        )

        # ----------------------------------------------------
        # ADJUNTOS
        # ----------------------------------------------------

        _log(
            sesion,
            ""
        )

        _log(
            sesion,
            "Abriendo menú de adjuntos..."
        )

        if not abrir_menu_adjuntos(sesion):

            _log(
                sesion,
                "[ERROR] No se pudo abrir "
                "el menú de adjuntos."
            )

            return False

        # ----------------------------------------------------
        # GALERÍA
        # ----------------------------------------------------

        _log(
            sesion,
            "Abriendo galería..."
        )

        if not abrir_galeria(sesion):

            _log(
                sesion,
                "[ERROR] No se pudo abrir la galería."
            )

            return False

        # ----------------------------------------------------
        # SELECTOR DE CARPETAS
        # ----------------------------------------------------

        _log(
            sesion,
            "Abriendo selector de carpetas..."
        )

        try:

            spinner = WebDriverWait(
                sesion.driver,
                10
            ).until(
                EC.element_to_be_clickable(
                    (
                        By.ID,
                        "com.whatsapp:id/gallery_spinner"
                    )
                )
            )

            spinner.click()

            time.sleep(1)

            _log(
                sesion,
                "[OK] Selector de galería abierto."
            )

        except Exception as e:

            _log(
                sesion,
                f"[ERROR] No se pudo abrir "
                f"el selector de galería: {e}"
            )

            return False

        # ----------------------------------------------------
        # SELECCIONAR CARPETA DE GALERÍA
        # ----------------------------------------------------

        carpetas_galeria = [
            "Descargas",
            "Downloads",
            "Recientes",
            "Recents"
        ]

        carpeta_seleccionada = False

        for carpeta in carpetas_galeria:

            _log(
                sesion,
                f"[INFO] Intentando seleccionar carpeta: {carpeta}"
            )

            if seleccionar_carpeta_galeria(
                sesion,
                carpeta
            ):

                _log(
                    sesion,
                    f"[OK] Carpeta seleccionada: {carpeta}"
                )

                carpeta_seleccionada = True
                break

            _log(
                sesion,
                f"[INFO] No se encontró la carpeta: {carpeta}"
            )

        if not carpeta_seleccionada:

            _log(
                sesion,
                "[ERROR] No se encontró ninguna carpeta compatible: "
                "Descargas, Downloads o Recientes."
            )

            return False

        # ----------------------------------------------------
        # SELECCIONAR VIDEO
        # ----------------------------------------------------

        _log(
            sesion,
            ""
        )

        _log(
            sesion,
            "Buscando el video recién copiado..."
        )

        if not seleccionar_media_mas_reciente(
            sesion,
            "video",
            fecha_referencia,
            ruta_dispositivo
        ):

            _log(
                sesion,
                "[ERROR] No se pudo localizar "
                "o seleccionar el video."
            )

            return False

        _log(
            sesion,
            "[OK] Video seleccionado."
        )

        # ----------------------------------------------------
        # PREPARAR
        # ----------------------------------------------------

        if not preparar_envio_video(
            sesion,
            caption=caption
        ):

            _log(
                sesion,
                "[ERROR] No se pudo preparar "
                "el envío del video."
            )

            return False

        # ----------------------------------------------------
        # ENVIAR
        # ----------------------------------------------------

        if not enviar_video_media(sesion):

            _log(
                sesion,
                "[ERROR] No se pudo enviar "
                "el video."
            )

            return False

        # ----------------------------------------------------
        # CONFIRMAR
        # ----------------------------------------------------

        resultado = esperar_confirmacion_envio(
            sesion,
            timeout=120
        )

        if resultado:

            _log(
                sesion,
                ""
            )

            _log(
                sesion,
                "[OK] VIDEO ENVIADO CORRECTAMENTE."
            )

        else:

            _log(
                sesion,
                ""
            )

            _log(
                sesion,
                "[ERROR] EL VIDEO NO PUDO SER CONFIRMADO."
            )

        return resultado

    except Exception as e:

        _log(
            sesion,
            f"[ERROR] Error inesperado enviando video: {e}"
        )

        return False

    finally:

        # ----------------------------------------------------
        # LIMPIEZA
        # ----------------------------------------------------

        if archivo:

            _log(
                sesion,
                ""
            )

            _log(
                sesion,
                "Limpiando video temporal del dispositivo..."
            )

            try:

                eliminado = eliminar_archivo_del_dispositivo(
                    sesion.device_id,
                    archivo
                )

                if eliminado:

                    _log(
                        sesion,
                        "[OK] Video temporal eliminado."
                    )

                else:

                    _log(
                        sesion,
                        "[AVISO] No se pudo confirmar "
                        "la eliminación del temporal."
                    )

            except Exception as e:

                _log(
                    sesion,
                    f"[AVISO] Error limpiando "
                    f"video temporal: {e}"
                )