from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


def esperar_elemento(
    sesion,
    by,
    valor,
    timeout=15
):
    return WebDriverWait(
        sesion.driver,
        timeout
    ).until(
        EC.presence_of_element_located(
            (by, valor)
        )
    )


def esperar_clickable(
    sesion,
    by,
    valor,
    timeout=15
):
    return WebDriverWait(
        sesion.driver,
        timeout
    ).until(
        EC.element_to_be_clickable(
            (by, valor)
        )
    )


def hacer_click(
    sesion,
    by,
    valor,
    timeout=15
):
    elemento = esperar_clickable(
        sesion,
        by,
        valor,
        timeout
    )

    elemento.click()

    return elemento