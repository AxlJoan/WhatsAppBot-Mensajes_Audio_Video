import os
import time
import re
import subprocess
from datetime import datetime
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from .navegacion import (
    abrir_whatsapp,
    abrir_menu_adjuntos,
    abrir_galeria,
)
from media.copiar import copiar_al_dispositivo
from media.galeria import seleccionar_media_mas_reciente
from media.limpieza import eliminar_archivo_del_dispositivo
from rutas import ADB_EXE

# ============================================================
# CONFIGURACIÓN
# ============================================================
TIMEOUT_BUSQUEDA_MEDIA = 15
INTERVALO_BUSQUEDA_MEDIA = 0.5
TIEMPO_REESCANEO = 3
TIMEOUT_REESCANEO_ADB = 15

ID_MEDIA_ITEM = "com.whatsapp:id/media_item_view"
ID_CARPETA_TITULO = "com.whatsapp:id/title"
ID_GALERIA_SPINNER = "com.whatsapp:id/gallery_spinner"
ID_BOTON_ENVIAR = "com.whatsapp:id/send_media_btn"
ID_CAPTION = "com.whatsapp:id/caption"

# ============================================================
# LOG
# ============================================================
def _log(sesion, mensaje):

    logger = getattr(sesion, "logger", None)

    if logger:
        logger(mensaje)
    else:
        print(mensaje)

# ============================================================
# SELECCIONAR CARPETA GALERÍA
# ============================================================
def seleccionar_carpeta_galeria(
    sesion,
    nombre_carpeta
):

    try:

        titulo = WebDriverWait(
            sesion.driver,
            10,
            poll_frequency=INTERVALO_BUSQUEDA_MEDIA
        ).until(
            lambda driver: next(
                (
                    elemento
                    for elemento in driver.find_elements(
                        By.ID,
                        ID_CARPETA_TITULO
                    )
                    if (
                        elemento.get_attribute("text") or ""
                    ).strip().lower() == nombre_carpeta.lower()
                ),
                False
            )
        )

        rect = titulo.rect

        x = rect["x"] + rect["width"] // 2
        y = rect["y"] + rect["height"] // 2

        sesion.driver.execute_script(
            "mobile: clickGesture",
            {
                "x": x,
                "y": y
            }
        )

        _log(
            sesion,
            f"[OK] Carpeta '{nombre_carpeta}' seleccionada."
        )

        return True

    except TimeoutException:

        _log(
            sesion,
            f"[ERROR] No apareció la carpeta '{nombre_carpeta}'."
        )

        return False

    except Exception as e:

        _log(
            sesion,
            f"[ERROR] No se pudo seleccionar la carpeta: {e}"
        )

        return False

# ============================================================
# ESCRIBIR CAPTION
# ============================================================
def escribir_caption(
    sesion,
    texto
):

    if not texto:
        return True

    try:

        caption = WebDriverWait(
            sesion.driver,
            10
        ).until(
            EC.element_to_be_clickable(
                (By.ID, ID_CAPTION)
            )
        )

        caption.send_keys(texto)

        return True

    except Exception as e:

        _log(
            sesion,
            f"[ERROR] No se pudo escribir el caption: {e}"
        )

        return False

# ============================================================
# ENVIAR IMAGEN
# ============================================================
def enviar_imagen_media(sesion):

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
                (By.ID, ID_BOTON_ENVIAR)
            )
        )

        boton.click()

        _log(
            sesion,
            "[OK] Botón Enviar multimedia pulsado."
        )

        time.sleep(5)

        return True

    except Exception as e:

        _log(
            sesion,
            f"[ERROR] No se encontró Enviar multimedia: {e}"
        )

        return False

# ============================================================
# ESPERAR CONFIRMACIÓN DE ENVÍO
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

    inicio = time.monotonic()

    while True:

        transcurrido = int(
            time.monotonic() - inicio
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
                "la imagen fue enviada."
            )

            return False

        try:

            xml = driver.page_source

        except Exception as e:

            _log(
                sesion,
                f"[AVISO] No se pudo obtener page_source: {e}"
            )

            time.sleep(2)
            continue

        if "Reintentar" in xml:

            _log(
                sesion,
                "[ERROR] WhatsApp mostró 'Reintentar'."
            )

            _log(
                sesion,
                "[ERROR] La imagen NO se considera enviada."
            )

            return False

        try:

            boton_enviar = driver.find_elements(
                By.ID,
                ID_BOTON_ENVIAR
            )

        except Exception:

            boton_enviar = []

        if not boton_enviar:

            _log(
                sesion,
                "[OK] La pantalla de previsualización "
                "ya desapareció."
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

                _log(
                    sesion,
                    "[ERROR] La imagen NO se considera enviada."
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
            f"Esperando envío... {transcurrido}s / {timeout}s"
        )

        time.sleep(2)

# ============================================================
# ENVÍO COMPLETO DE IMAGEN
# ============================================================
def enviar_imagen(
    sesion,
    ruta,
    caption=None
):

    archivo = None

    try:

        _log(sesion, "")
        _log(sesion, "=" * 60)
        _log(sesion, "ENVÍO DE IMAGEN")
        _log(sesion, "=" * 60)

        _log(
            sesion,
            f"Imagen solicitada: {ruta}"
        )

        if not ruta:

            _log(
                sesion,
                "[ERROR] No se recibió una ruta de imagen."
            )

            return False

        if not os.path.isfile(ruta):

            _log(
                sesion,
                "[ERROR] El archivo no existe en la computadora."
            )

            return False

        # ----------------------------------------------------
        # INFORMACIÓN DEL ARCHIVO
        # ----------------------------------------------------

        try:

            fecha_modificacion = os.path.getmtime(ruta)

            _log(
                sesion,
                "[OK] Archivo encontrado en PC."
            )

            _log(
                sesion,
                f"[INFO] Tamaño: {os.path.getsize(ruta)} bytes"
            )

            _log(
                sesion,
                f"[INFO] Timestamp PC: {fecha_modificacion}"
            )

        except Exception:
            pass

        # ----------------------------------------------------
        # ABRIR WHATSAPP
        # ----------------------------------------------------

        _log(sesion, "")
        _log(sesion, "Abriendo WhatsApp...")

        if not abrir_whatsapp(sesion):

            _log(
                sesion,
                "[ERROR] No se pudo abrir WhatsApp."
            )

            return False

        # ----------------------------------------------------
        # COPIAR AL DISPOSITIVO
        # ----------------------------------------------------

        _log(sesion, "")
        _log(
            sesion,
            "Copiando imagen al dispositivo..."
        )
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
                "la imagen al dispositivo."
            )

            return False

        # La referencia se toma después de copiar y actualizar
        # la fecha del archivo en el dispositivo.
        fecha_referencia = datetime.now()

        _log(
            sesion,
            "[OK] Imagen copiada al dispositivo."
        )

        _log(
            sesion,
            f"[INFO] Archivo temporal: {archivo.get('temporal')}"
        )

        _log(
            sesion,
            f"[INFO] Ruta dispositivo: {archivo.get('ruta')}"
        )

        _log(
            sesion,
            f"[INFO] Referencia de fecha: {fecha_referencia}"
        )

        # ----------------------------------------------------
        # ABRIR ADJUNTOS
        # ----------------------------------------------------

        if not abrir_menu_adjuntos(sesion):

            _log(
                sesion,
                "[ERROR] No se pudo abrir el menú de adjuntos."
            )

            return False

        if not abrir_galeria(sesion):

            _log(
                sesion,
                "[ERROR] No se pudo abrir la galería."
            )

            return False

        # ----------------------------------------------------
        # ABRIR SELECTOR DE CARPETAS
        # ----------------------------------------------------

        try:

            spinner = WebDriverWait(
                sesion.driver,
                10
            ).until(
                EC.element_to_be_clickable(
                    (By.ID, ID_GALERIA_SPINNER)
                )
            )

            spinner.click()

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
        # BUSCAR IMAGEN
        # ----------------------------------------------------

        if not seleccionar_media_mas_reciente(
            sesion,
            tipo="foto",
            fecha_referencia=fecha_referencia,
            ruta_dispositivo=archivo.get("ruta"),
            timeout=15
        ):

            _log(
                sesion,
                "[ERROR] No se pudo encontrar "
                "la imagen recién copiada."
            )

            return False

        # ----------------------------------------------------
        # ESPERAR PANTALLA DE ENVÍO
        # ----------------------------------------------------

        try:

            WebDriverWait(
                sesion.driver,
                10
            ).until(
                EC.presence_of_element_located(
                    (By.ID, ID_BOTON_ENVIAR)
                )
            )

        except TimeoutException:

            _log(
                sesion,
                "[ERROR] No apareció send_media_btn."
            )

            return False

        # ----------------------------------------------------
        # CAPTION
        # ----------------------------------------------------

        if caption:

            if not escribir_caption(
                sesion,
                caption
            ):

                _log(
                    sesion,
                    "[ERROR] No se pudo escribir caption."
                )

                return False

        # ----------------------------------------------------
        # ENVIAR
        # ----------------------------------------------------

        if not enviar_imagen_media(sesion):

            _log(
                sesion,
                "[ERROR] No se pudo iniciar "
                "el envío de la imagen."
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

            _log(sesion, "")
            _log(
                sesion,
                "[OK] IMAGEN ENVIADA CORRECTAMENTE."
            )

        else:

            _log(sesion, "")
            _log(
                sesion,
                "[ERROR] LA IMAGEN NO PUDO SER CONFIRMADA."
            )

        return resultado

    except TimeoutException as e:

        _log(
            sesion,
            f"[ERROR] Tiempo de espera agotado: {e}"
        )

        return False

    except Exception as e:

        _log(
            sesion,
            f"[ERROR] Error enviando imagen: {e}"
        )

        return False

    finally:

        if archivo:

            try:

                eliminado = eliminar_archivo_del_dispositivo(
                    sesion.device_id,
                    archivo
                )

                if eliminado:

                    _log(
                        sesion,
                        "[OK] Imagen temporal eliminada."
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
                    f"imagen temporal: {e}"
                )