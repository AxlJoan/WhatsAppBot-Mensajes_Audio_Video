import os
import time

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from media.copiar import copiar_al_dispositivo
from media.limpieza import eliminar_archivo_del_dispositivo

from whatsapp.navegacion import (
    abrir_whatsapp,
    abrir_menu_adjuntos,
)


def _log(sesion, mensaje):
    """
    Sistema de logging sencillo.

    Si DeviceSession tiene una función logger, la utiliza.
    De lo contrario, imprime en terminal.
    """

    logger = getattr(
        sesion,
        "logger",
        None
    )

    if logger:
        logger(mensaje)
    else:
        print(mensaje)


def abrir_documento(sesion):
    """
    Abre:

        Adjuntar
            ↓
        Documento
            ↓
        Busca un audio
    """

    driver = sesion.driver

    _log(
        sesion,
        "Buscando opción 'Documento'..."
    )

    try:

        documento = WebDriverWait(
            driver,
            15
        ).until(
            EC.element_to_be_clickable(
                (
                    By.ID,
                    "com.whatsapp:id/pickfiletype_document_holder"
                )
            )
        )

        documento.click()

        _log(
            sesion,
            "[OK] Opción 'Documento' seleccionada."
        )

    except Exception as e:

        _log(
            sesion,
            f"[ERROR] No se pudo seleccionar 'Documento': {e}"
        )

        return False

    # ------------------------------------------------------------
    # Esperar pantalla Documento
    # ------------------------------------------------------------

    _log(
        sesion,
        "Esperando pantalla Documento..."
    )

    try:

        WebDriverWait(
            driver,
            15
        ).until(
            EC.presence_of_element_located(
                (
                    By.ID,
                    "com.whatsapp:id/audio_browser_row"
                )
            )
        )

        _log(
            sesion,
            "[OK] Pantalla Documento abierta."
        )

    except Exception:

        _log(
            sesion,
            "[ERROR] No apareció la pantalla Documento."
        )

        return False

    # ------------------------------------------------------------
    # Seleccionar "Busca un audio"
    # ------------------------------------------------------------

    _log(
        sesion,
        "Buscando opción 'Busca un audio'..."
    )

    try:

        fila_audio = WebDriverWait(
            driver,
            15
        ).until(
            EC.element_to_be_clickable(
                (
                    By.ID,
                    "com.whatsapp:id/audio_browser_row"
                )
            )
        )

        fila_audio.click()

        _log(
            sesion,
            "[OK] Opción 'Busca un audio' seleccionada."
        )

    except Exception as e:

        _log(
            sesion,
            f"[ERROR] No se pudo seleccionar "
            f"'Busca un audio': {e}"
        )

        return False

    # ------------------------------------------------------------
    # Confirmar selector de audios
    # ------------------------------------------------------------

    _log(
        sesion,
        "Esperando selector de audios..."
    )

    try:

        WebDriverWait(
            driver,
            15
        ).until(
            EC.presence_of_element_located(
                (
                    By.ID,
                    "com.whatsapp:id/audio_picker_layout"
                )
            )
        )

        _log(
            sesion,
            "[OK] Selector de audios abierto."
        )

        return True

    except Exception:

        _log(
            sesion,
            "[ERROR] No apareció el selector de audios."
        )

        return False


def buscar_audio_especifico(
    sesion,
    nombre_archivo
):

    driver = sesion.driver

    _log(
        sesion,
        ""
    )

    _log(
        sesion,
        "============================================================"
    )

    _log(
        sesion,
        "BUSCANDO AUDIO ESPECÍFICO"
    )

    _log(
        sesion,
        "============================================================"
    )

    nombre_base = os.path.splitext(
        os.path.basename(nombre_archivo)
    )[0]

    nombre_base_lower = nombre_base.lower()

    _log(
        sesion,
        f"Nombre buscado: {nombre_base}"
    )

    # ------------------------------------------------------------
    # PASO 1
    # Abrir botón de búsqueda
    # ------------------------------------------------------------

    _log(
        sesion,
        ""
    )

    _log(
        sesion,
        "Buscando botón de búsqueda..."
    )

    try:

        buscador = WebDriverWait(
            driver,
            10
        ).until(
            EC.element_to_be_clickable(
                (
                    By.ID,
                    "com.whatsapp:id/menuitem_search"
                )
            )
        )

        _log(
            sesion,
            "[OK] Botón de búsqueda encontrado."
        )

        buscador.click()

        time.sleep(1)

        _log(
            sesion,
            "[OK] Buscador abierto."
        )

    except Exception as e:

        _log(
            sesion,
            f"[ERROR] No se pudo abrir el buscador: {e}"
        )

        return False

    # ------------------------------------------------------------
    # PASO 2
    # Buscar campo de texto
    # ------------------------------------------------------------

    _log(
        sesion,
        "Buscando campo de búsqueda..."
    )

    buscador_texto = None

    selectores_busqueda = [
        "com.whatsapp:id/search_src_text",
        "com.whatsapp:id/search_view_edit_text",
    ]

    for selector in selectores_busqueda:

        _log(
            sesion,
            f"Probando campo: {selector}"
        )

        try:

            buscador_texto = WebDriverWait(
                driver,
                5
            ).until(
                EC.element_to_be_clickable(
                    (
                        By.ID,
                        selector
                    )
                )
            )

            _log(
                sesion,
                f"[OK] Campo encontrado: {selector}"
            )

            break

        except Exception:

            _log(
                sesion,
                f"[AVISO] No disponible: {selector}"
            )

    if buscador_texto is None:

        _log(
            sesion,
            "[ERROR] No se encontró ningún campo de búsqueda."
        )

        return False

    # ------------------------------------------------------------
    # PASO 3
    # Escribir nombre
    # ------------------------------------------------------------

    try:

        buscador_texto.click()

        try:

            buscador_texto.clear()

        except Exception:

            pass

        buscador_texto.send_keys(
            nombre_base
        )

        _log(
            sesion,
            f"[OK] Nombre escrito en el buscador: {nombre_base}"
        )

        time.sleep(2)

    except Exception as e:

        _log(
            sesion,
            f"[ERROR] No se pudo escribir en el buscador: {e}"
        )

        return False

    # ------------------------------------------------------------
    # PASO 4
    # Buscar filas seleccionables
    # ------------------------------------------------------------

    _log(
        sesion,
        ""
    )

    _log(
        sesion,
        "Buscando filas seleccionables..."
    )

    try:

        filas = driver.find_elements(
            By.XPATH,
            "//android.widget.LinearLayout[@clickable='true']"
        )

        _log(
            sesion,
            f"Filas seleccionables encontradas: {len(filas)}"
        )

    except Exception as e:

        _log(
            sesion,
            f"[ERROR] No se pudieron obtener las filas: {e}"
        )

        return False

    if not filas:

        _log(
            sesion,
            "[ERROR] No se encontraron filas seleccionables."
        )

        return False

    # ------------------------------------------------------------
    # PASO 5
    # Buscar audio por content-desc
    # ------------------------------------------------------------

    fila_encontrada = None

    _log(
        sesion,
        ""
    )

    _log(
        sesion,
        "Analizando filas de resultados..."
    )

    for indice, fila in enumerate(
        filas,
        1
    ):

        try:

            descripcion = (
                fila.get_attribute(
                    "content-desc"
                )
                or ""
            ).strip()

            if not descripcion:

                continue

            _log(
                sesion,
                f"[{indice}] {descripcion}"
            )

            descripcion_lower = (
                descripcion.lower()
            )

            if nombre_base_lower in descripcion_lower:

                fila_encontrada = fila

                _log(
                    sesion,
                    ""
                )

                _log(
                    sesion,
                    "[OK] Fila del audio encontrada."
                )

                _log(
                    sesion,
                    f"Descripción: {descripcion}"
                )

                break

        except Exception as e:

            _log(
                sesion,
                f"[AVISO] No se pudo leer la fila "
                f"{indice}: {e}"
            )

    # ------------------------------------------------------------
    # PASO 6
    # No encontrado
    # ------------------------------------------------------------

    if fila_encontrada is None:

        _log(
            sesion,
            ""
        )

        _log(
            sesion,
            "[ERROR] No se encontró la fila "
            "correspondiente al audio."
        )

        _log(
            sesion,
            f"Nombre buscado: {nombre_base}"
        )

        _log(
            sesion,
            ""
        )

        _log(
            sesion,
            "Por seguridad NO se seleccionará "
            "ningún audio."
        )

        return False

    # ------------------------------------------------------------
    # PASO 7
    # Seleccionar audio
    # ------------------------------------------------------------

    _log(
        sesion,
        ""
    )

    _log(
        sesion,
        "Seleccionando audio..."
    )

    try:

        fila_encontrada.click()

    except Exception as e:

        _log(
            sesion,
            f"[ERROR] No se pudo hacer click "
            f"en la fila: {e}"
        )

        return False

    _log(
        sesion,
        "[OK] Audio seleccionado."
    )

    time.sleep(2)

    return True

def enviar_audio(
    sesion,
    ruta
):
    """
    Envía un audio desde la computadora hacia WhatsApp.

    Flujo:

        Archivo local
            ↓
        Copiar al dispositivo
            ↓
        MediaStore
            ↓
        Documento
            ↓
        Busca un audio
            ↓
        Buscar archivo temporal
            ↓
        Seleccionar
            ↓
        Enviar
            ↓
        Eliminar archivo temporal
    """

    driver = sesion.driver

    archivo_temporal = None
    archivo_para_eliminar = None

    # ============================================================
    # ENCABEZADO
    # ============================================================

    _log(
        sesion,
        ""
    )

    _log(
        sesion,
        "============================================================"
    )

    _log(
        sesion,
        "PREPARANDO AUDIO"
    )

    _log(
        sesion,
        "============================================================"
    )

    _log(
        sesion,
        f"[INFO] Archivo solicitado: {ruta}"
    )

    # ============================================================
    # VALIDAR ARCHIVO LOCAL
    # ============================================================

    if not ruta:

        _log(
            sesion,
            "[ERROR] No se proporcionó una ruta de audio."
        )

        return False

    if not os.path.isfile(ruta):

        _log(
            sesion,
            f"[ERROR] El archivo no existe: {ruta}"
        )

        return False

    _log(
        sesion,
        "[OK] Archivo local encontrado."
    )

    try:

        # ========================================================
        # COPIAR AL DISPOSITIVO
        # ========================================================

        _log(
            sesion,
            ""
        )

        _log(
            sesion,
            "Copiando audio al dispositivo..."
        )

        archivo = copiar_al_dispositivo(
            sesion.device_id,
            ruta,
            sesion
        )

        if not archivo:

            _log(
                sesion,
                "[ERROR] No se pudo copiar el audio al dispositivo."
            )

            return False
        
        archivo_para_eliminar = archivo

        archivo_temporal = archivo.get(
            "temporal"
        )

        ruta_dispositivo = archivo.get(
            "ruta"
        )

        _log(
            sesion,
            "[OK] Audio copiado al dispositivo."
        )

        _log(
            sesion,
            f"[INFO] Nombre temporal: {archivo_temporal}"
        )

        _log(
            sesion,
            f"[INFO] Ruta en dispositivo: {ruta_dispositivo}"
        )

        if not archivo_temporal:

            _log(
                sesion,
                "[ERROR] La copia no devolvió nombre temporal."
            )

            return False

        # ========================================================
        # ABRIR WHATSAPP
        # ========================================================

        _log(
            sesion,
            ""
        )

        _log(
            sesion,
            "Abriendo WhatsApp..."
        )

        if not abrir_whatsapp(
            sesion
        ):

            _log(
                sesion,
                "[ERROR] No se pudo abrir WhatsApp."
            )

            return False

        # ========================================================
        # ABRIR ADJUNTOS
        # ========================================================

        _log(
            sesion,
            "Abriendo menú de adjuntos..."
        )

        if not abrir_menu_adjuntos(
            sesion
        ):

            _log(
                sesion,
                "[ERROR] No se pudo abrir el menú de adjuntos."
            )

            return False

        # ========================================================
        # DOCUMENTO
        # ========================================================

        if not abrir_documento(
            sesion
        ):

            _log(
                sesion,
                "[ERROR] No se pudo abrir el selector de audios."
            )

            return False

        # ========================================================
        # BUSCAR AUDIO TEMPORAL
        # ========================================================

        _log(
            sesion,
            ""
        )

        _log(
            sesion,
            "Buscando audio copiado al dispositivo..."
        )

        _log(
            sesion,
            f"[INFO] Nombre utilizado para búsqueda: "
            f"{archivo_temporal}"
        )

        if not buscar_audio_especifico(
            sesion,
            archivo_temporal
        ):

            _log(
                sesion,
                "[ERROR] No se encontró el audio."
            )

            return False

        _log(
            sesion,
            "[OK] Audio seleccionado."
        )

        # ========================================================
        # BOTÓN ENVIAR
        # ========================================================

        _log(
            sesion,
            ""
        )

        _log(
            sesion,
            "Buscando botón Enviar..."
        )

        boton_enviar = None

        selectores_enviar = [
            "com.whatsapp:id/send",
            "com.whatsapp:id/fab",
        ]

        for selector in selectores_enviar:

            _log(
                sesion,
                f"Probando botón: {selector}"
            )

            try:

                boton_enviar = WebDriverWait(
                    driver,
                    5
                ).until(
                    EC.element_to_be_clickable(
                        (
                            By.ID,
                            selector
                        )
                    )
                )

                _log(
                    sesion,
                    f"[OK] Botón Enviar encontrado: {selector}"
                )

                break

            except Exception:

                _log(
                    sesion,
                    f"[AVISO] No disponible: {selector}"
                )

        if boton_enviar is None:

            _log(
                sesion,
                "[ERROR] No se encontró ningún botón Enviar."
            )

            return False

        # ========================================================
        # PRIMER ENVÍO
        # ========================================================

        _log(
            sesion,
            ""
        )

        _log(
            sesion,
            "Preparando envío del audio..."
        )

        boton_enviar.click()

        _log(
            sesion,
            "[OK] Botón Enviar pulsado."
        )

        _log(
            sesion,
            "Esperando confirmación de envío..."
        )

        # ========================================================
        # CONFIRMACIÓN
        # ========================================================

        try:

            WebDriverWait(
                driver,
                10
            ).until(
                EC.presence_of_element_located(
                    (
                        By.ID,
                        "android:id/message"
                    )
                )
            )

            _log(
                sesion,
                "[OK] Confirmación de envío encontrada."
            )

        except Exception as e:

            _log(
                sesion,
                "[ERROR] No apareció la confirmación de envío."
            )

            _log(
                sesion,
                f"Detalle: {e}"
            )

            return False

        # ========================================================
        # BOTÓN ENVIAR DEFINITIVO
        # ========================================================

        _log(
            sesion,
            ""
        )

        _log(
            sesion,
            "Buscando botón 'Enviar' de confirmación..."
        )

        try:

            boton_confirmar = WebDriverWait(
                driver,
                10
            ).until(
                EC.element_to_be_clickable(
                    (
                        By.ID,
                        "android:id/button1"
                    )
                )
            )

            _log(
                sesion,
                "[OK] Botón 'Enviar' de confirmación encontrado."
            )

        except Exception as e:

            _log(
                sesion,
                "[ERROR] No se encontró el botón "
                "'Enviar' de confirmación."
            )

            _log(
                sesion,
                f"Detalle: {e}"
            )

            return False

        # ========================================================
        # CONFIRMAR ENVÍO
        # ========================================================

        _log(
            sesion,
            ""
        )

        _log(
            sesion,
            "Confirmando envío..."
        )

        try:

            boton_confirmar.click()

        except Exception as e:

            _log(
                sesion,
                f"[ERROR] No se pudo confirmar el envío: {e}"
            )

            return False

        _log(
            sesion,
            "[OK] Envío confirmado."
        )

        # ========================================================
        # ESPERAR PROCESAMIENTO
        # ========================================================

        _log(
            sesion,
            "Esperando a que WhatsApp procese el audio..."
        )

        time.sleep(3)

        _log(
            sesion,
            "[OK] Audio enviado definitivamente."
        )

        return True

        # ========================================================
        # ESPERAR REGRESO AL CHAT
        # ========================================================

        _log(
            sesion,
            "Esperando regreso al chat..."
        )

        time.sleep(2)

        _log(
            sesion,
            "[OK] Regreso al chat detectado."
        )

        time.sleep(2)

        _log(
            sesion,
            ""
        )

        _log(
            sesion,
            "[OK] Audio enviado definitivamente."
        )

        return True

    except Exception as e:

        _log(
            sesion,
            ""
        )

        _log(
            sesion,
            f"[ERROR] No se pudo completar el envío: {e}"
        )

        return False

    finally:

        # ========================================================
        # LIMPIAR ARCHIVO TEMPORAL
        # ========================================================

        if archivo_para_eliminar:

                _log(
                    sesion,
                    ""
                )

                _log(
                    sesion,
                    "Limpiando audio temporal..."
                )

                try:

                    eliminar_archivo_del_dispositivo(
                        sesion.device_id,
                        archivo_para_eliminar,
                        sesion
                    )

                except Exception as e:

                    _log(
                        sesion,
                        f"[AVISO] No se pudo eliminar el audio temporal: {e}"
                    )