import time
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from .acciones import hacer_click
from config import WHATSAPP_PACKAGE

TIMEOUT_ADJUNTOS = 10
TIMEOUT_GALERIA = 12
INTERVALO_REINTENTO = 0.5

def _log(sesion, mensaje):
    logger = getattr(sesion, "logger", None)

    if logger:
        logger(mensaje)
    else:
        print(mensaje)

def _esperar_elemento(
    sesion,
    by,
    valor,
    timeout=10
):
    return WebDriverWait(
        sesion.driver,
        timeout,
        poll_frequency=INTERVALO_REINTENTO
    ).until(
        EC.presence_of_element_located(
            (by, valor)
        )
    )

def abrir_whatsapp(sesion):

    if not sesion.asegurar_conexion():
        return False

    try:
        _log(sesion, "Abriendo WhatsApp...")

        sesion.driver.activate_app(
            WHATSAPP_PACKAGE
        )

        # Dar tiempo a la animación inicial y carga de chats.
        time.sleep(3)

        # Comprobar que WhatsApp quedó en primer plano.
        paquete_actual = sesion.driver.current_package

        if paquete_actual != WHATSAPP_PACKAGE:
            _log(
                sesion,
                f"WhatsApp no quedó en primer plano. "
                f"Paquete actual: {paquete_actual}"
            )
            return False

        _log(sesion, "WhatsApp abierto correctamente.")

        return True

    except Exception as e:
        _log(sesion, f"Error abriendo WhatsApp: {e}")
        return False

def abrir_menu_adjuntos(sesion):

    try:
        _log(
            sesion,
            "Abriendo menú de adjuntos..."
        )

        hacer_click(
            sesion,
            By.ID,
            "com.whatsapp:id/input_attach_button",
            timeout=TIMEOUT_ADJUNTOS
        )

        _esperar_elemento(
            sesion,
            By.ID,
            "com.whatsapp:id/pickfiletype_gallery_holder",
            timeout=TIMEOUT_ADJUNTOS
        )

        _log(
            sesion,
            "Menú de adjuntos disponible."
        )

        return True

    except TimeoutException:
        _log(
            sesion,
            "No apareció la opción de galería."
        )

        return False

    except Exception as e:
        _log(
            sesion,
            f"Error abriendo menú de adjuntos: {e}"
        )

        return False

def abrir_galeria(sesion):

    try:
        _log(
            sesion,
            "Abriendo galería de WhatsApp..."
        )

        hacer_click(
            sesion,
            By.ID,
            "com.whatsapp:id/pickfiletype_gallery_holder",
            timeout=TIMEOUT_GALERIA
        )

        _esperar_elemento(
            sesion,
            By.ID,
            "com.whatsapp:id/gallery_spinner",
            timeout=TIMEOUT_GALERIA
        )

        _log(
            sesion,
            "Selector de galería abierto."
        )

        return True

    except TimeoutException:
        _log(
            sesion,
            "No apareció el indicador del selector de galería."
        )

        return False

    except Exception as e:
        _log(
            sesion,
            f"Error abriendo galería: {e}"
        )

        return False

def abrir_documento(sesion):

    try:
        _log(
            sesion,
            "Abriendo selector de documentos..."
        )

        hacer_click(
            sesion,
            By.ID,
            "com.whatsapp:id/pickfiletype_document_holder",
            timeout=TIMEOUT_ADJUNTOS
        )

        _log(
            sesion,
            "Selector de documentos abierto."
        )

        return True

    except Exception as e:
        _log(
            sesion,
            f"Error abriendo documentos: {e}"
        )

        return False