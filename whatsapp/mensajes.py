from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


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


def escribir_mensaje(
    sesion,
    texto
):

    if not texto:

        _log(
            sesion,
            "[AVISO] El mensaje está vacío."
        )

        return False

    driver = sesion.driver

    _log(
        sesion,
        "Buscando campo de mensaje..."
    )

    try:

        campo = WebDriverWait(
            driver,
            10
        ).until(
            EC.element_to_be_clickable(
                (
                    By.ID,
                    "com.whatsapp:id/entry"
                )
            )
        )

        _log(
            sesion,
            "[OK] Campo de mensaje encontrado."
        )

        campo.click()
        campo.send_keys(texto)

        _log(
            sesion,
            "[OK] Mensaje escrito."
        )

        return True

    except Exception as e:

        _log(
            sesion,
            f"[ERROR] No se pudo escribir el mensaje: {e}"
        )

        return False


def enviar_mensaje(
    sesion
):

    driver = sesion.driver

    _log(
        sesion,
        "Buscando botón Enviar..."
    )

    try:

        boton = WebDriverWait(
            driver,
            10
        ).until(
            EC.element_to_be_clickable(
                (
                    By.ID,
                    "com.whatsapp:id/send"
                )
            )
        )

        _log(
            sesion,
            "[OK] Botón Enviar encontrado."
        )

        boton.click()

        _log(
            sesion,
            "[OK] Mensaje enviado."
        )

        return True

    except Exception as e:

        _log(
            sesion,
            f"[ERROR] No se pudo enviar el mensaje: {e}"
        )

        return False


def enviar_texto(
    sesion,
    texto
):

    if not escribir_mensaje(
        sesion,
        texto
    ):

        return False

    return enviar_mensaje(
        sesion
    )