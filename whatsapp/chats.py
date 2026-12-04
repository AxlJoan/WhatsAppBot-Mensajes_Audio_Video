import time
import os
import sys
import json
from datetime import datetime
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from registro import registrar, registrar_excepcion
from selenium.webdriver.support import expected_conditions as EC
from config import WHATSAPP_PACKAGE
import subprocess
import time
from rutas import ADB_EXE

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
# RUTA BASE DEL PROGRAMA
# ============================================================

def obtener_directorio_programa():

    if getattr(
        sys,
        "frozen",
        False
    ):

        return os.path.dirname(
            sys.executable
        )

    return os.path.dirname(
        os.path.abspath(__file__)
    )

# ============================================================
# RECUPERAR CONEXIÓN ADB
# ============================================================

def recuperar_conexion_adb(sesion, intentos=5, espera=3):

    dispositivo = sesion.device_id

    def ejecutar_adb(argumentos, timeout=10):

        return subprocess.run(
            [ADB_EXE] + argumentos,
            capture_output=True,
            text=True,
            timeout=timeout,
            creationflags=getattr(
                subprocess,
                "CREATE_NO_WINDOW",
                0
            )
        )

    _log(
        sesion,
        f"[ADB] Comprobando conexión con {dispositivo}..."
    )

    # --------------------------------------------------------
    # COMPROBAR ESTADO ACTUAL
    # --------------------------------------------------------

    for intento in range(1, intentos + 1):

        try:

            resultado = ejecutar_adb([
                "-s",
                dispositivo,
                "get-state"
            ])

            estado = resultado.stdout.strip().lower()

            if resultado.returncode == 0 and estado == "device":

                _log(
                    sesion,
                    f"[ADB] Dispositivo conectado: {dispositivo}"
                )

                return True

            _log(
                sesion,
                f"[ADB] Intento {intento}/{intentos}: "
                f"estado actual: {estado or 'no disponible'}"
            )

        except Exception as e:

            _log(
                sesion,
                f"[ADB] Error consultando dispositivo: {e}"
            )

        # ----------------------------------------------------
        # INTENTAR RECONEXIÓN
        # ----------------------------------------------------

        if intento == 1:

            try:

                _log(
                    sesion,
                    "[ADB] Ejecutando adb reconnect offline..."
                )

                ejecutar_adb(
                    ["reconnect", "offline"],
                    timeout=15
                )

            except Exception as e:

                _log(
                    sesion,
                    f"[ADB] Error durante reconnect: {e}"
                )

        time.sleep(espera)

    _log(
        sesion,
        f"[ADB][ERROR] No se pudo recuperar {dispositivo}."
    )

    return False

# ============================================================
# RUTA DE CARPETA DE GRUPOS
# ============================================================

def obtener_directorio_grupos():

    directorio_programa = (
        obtener_directorio_programa()
    )

    directorio_grupos = os.path.join(
        directorio_programa,
        "grupos"
    )

    os.makedirs(
        directorio_grupos,
        exist_ok=True
    )

    return directorio_grupos


# ============================================================
# RUTA DEL ARCHIVO DE UN DISPOSITIVO
# ============================================================

def obtener_archivo_grupos(
    device_id
):

    if not device_id:

        return None

    directorio_grupos = (
        obtener_directorio_grupos()
    )

    return os.path.join(
        directorio_grupos,
        f"{device_id}.json"
    )


# ============================================================
# COMPROBAR SI EXISTE LISTA GUARDADA
# ============================================================

def existe_lista_grupos(
    device_id
):

    archivo = obtener_archivo_grupos(
        device_id
    )

    if not archivo:

        return False

    return os.path.isfile(
        archivo
    )


# ============================================================
# GUARDAR GRUPOS DE UN DISPOSITIVO
# ============================================================

def guardar_grupos_dispositivo(
    device_id,
    chats
):

    if not device_id:

        return False

    if chats is None:

        chats = []

    archivo = obtener_archivo_grupos(
        device_id
    )

    if not archivo:

        return False

    datos = {
        "device_id": device_id,
        "ultimo_escaneo": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
        "total_chats": len(chats),
        "chats": chats
    }

    try:

        with open(
            archivo,
            "w",
            encoding="utf-8"
        ) as f:

            json.dump(
                datos,
                f,
                ensure_ascii=False,
                indent=4
            )

        return True

    except Exception as e:

        print(
            f"[ERROR] No se pudieron guardar los grupos "
            f"del dispositivo {device_id}: {e}"
        )

        return False


# ============================================================
# CARGAR GRUPOS DE UN DISPOSITIVO
# ============================================================

def cargar_grupos_dispositivo(
    device_id
):

    if not device_id:

        return None

    archivo = obtener_archivo_grupos(
        device_id
    )

    if not archivo:

        return None

    if not os.path.isfile(
        archivo
    ):

        return None

    try:

        with open(
            archivo,
            "r",
            encoding="utf-8"
        ) as f:

            datos = json.load(
                f
            )

        chats = datos.get(
            "chats"
        )

        if not isinstance(
            chats,
            list
        ):

            return None

        chats_limpios = []

        for chat in chats:

            if not isinstance(
                chat,
                str
            ):

                continue

            chat = chat.strip()

            if not chat:

                continue

            if chat not in chats_limpios:

                chats_limpios.append(
                    chat
                )

        return chats_limpios

    except Exception as e:

        print(
            f"[ERROR] No se pudieron cargar los grupos "
            f"del dispositivo {device_id}: {e}"
        )

        return None

# ============================================================
# CERRAR WHATSAPP
# ============================================================

def cerrar_whatsapp(sesion):

    driver = sesion.driver

    _log(sesion, "")
    _log(sesion, "=" * 60)
    _log(sesion, "CERRANDO WHATSAPP")
    _log(sesion, "=" * 60)

    try:

        driver.terminate_app(
            WHATSAPP_PACKAGE
        )

        _log(
            sesion,
            "[OK] WhatsApp cerrado."
        )

        time.sleep(1)

        return True

    except Exception as e:

        _log(
            sesion,
            f"[ERROR] WhatsApp no se pudo cerrar: "
            f"{type(e).__name__}: {e}"
        )

        registrar_excepcion(
            f"Error cerrando WhatsApp "
            f"en dispositivo {sesion.device_id}"
        )

        return False

# ============================================================
# REABRIR WHATSAPP
# ============================================================
def reabrir_whatsapp(sesion):

    driver = sesion.driver

    _log(sesion, "")
    _log(sesion, "=" * 60)
    _log(sesion, "REABRIENDO WHATSAPP")
    _log(sesion, "=" * 60)

    try:

        # ----------------------------------------------------
        # ACTIVAR WHATSAPP
        # ----------------------------------------------------

        _log(
            sesion,
            "[INFO] Solicitando apertura de WhatsApp..."
        )

        driver.activate_app(
            WHATSAPP_PACKAGE
        )

        _log(
            sesion,
            "[OK] Solicitud de apertura enviada."
        )

        # ----------------------------------------------------
        # ESPERAR LISTA DE CHATS
        # ----------------------------------------------------

        _log(
            sesion,
            "[INFO] Esperando lista principal de chats..."
        )

        wait = WebDriverWait(
            driver,
            30
        )

        elemento = wait.until(
            EC.presence_of_element_located(
                (
                    By.ID,
                    "com.whatsapp:id/conversation_list_view_host"
                )
            )
        )

        _log(
            sesion,
            "[OK] Lista principal de chats detectada."
        )

        return True

    except Exception as e:

        _log(
            sesion,
            f"[ERROR] WhatsApp no quedó listo: "
            f"{type(e).__name__}: {e}"
        )

        registrar_excepcion(
            f"Error reabriendo WhatsApp "
            f"en dispositivo {sesion.device_id}"
        )

        return False

# ============================================================
# REINICIAR WHATSAPP CON RECUPERACIÓN ADB
# ============================================================

def reiniciar_whatsapp(sesion):

    driver = sesion.driver

    _log(sesion, "")
    _log(sesion, "=" * 60)
    _log(sesion, "REINICIANDO WHATSAPP")
    _log(sesion, "=" * 60)

    # --------------------------------------------------------
    # INTENTO NORMAL
    # --------------------------------------------------------

    _log(sesion, "[INFO] Intentando cerrar WhatsApp...")

    if cerrar_whatsapp(sesion):

        _log(sesion, "[OK] WhatsApp cerrado.")

        time.sleep(1)

        _log(sesion, "[INFO] Intentando reabrir WhatsApp...")

        if reabrir_whatsapp(sesion):

            _log(
                sesion,
                "[OK] Reinicio normal completado."
            )

            return True

    _log(
        sesion,
        "[AVISO] Falló el reinicio normal. "
        "Iniciando recuperación..."
    )

    # --------------------------------------------------------
    # RECUPERAR ADB
    # --------------------------------------------------------

    if not recuperar_conexion_adb(sesion):

        _log(
            sesion,
            "[ERROR] No fue posible recuperar la conexión ADB."
        )

        return False

    # --------------------------------------------------------
    # COMPROBAR SESIÓN APPIUM
    # --------------------------------------------------------

    try:

        _log(
            sesion,
            "[INFO] Comprobando sesión Appium..."
        )

        paquete_actual = driver.current_package

        _log(
            sesion,
            f"[ADB] Paquete actual: {paquete_actual}"
        )

    except Exception as e:

        _log(
            sesion,
            "[ERROR] ADB respondió, pero la sesión Appium "
            f"no responde: {type(e).__name__}: {e}"
        )

        return False

    # --------------------------------------------------------
    # RECUPERAR WHATSAPP
    # --------------------------------------------------------

    try:

        _log(
            sesion,
            "[INFO] Intentando activar WhatsApp..."
        )

        driver.activate_app(WHATSAPP_PACKAGE)

        WebDriverWait(
            driver,
            30
        ).until(
            EC.presence_of_element_located(
                (
                    By.ID,
                    "com.whatsapp:id/conversation_list_view_host"
                )
            )
        )

        _log(
            sesion,
            "[OK] WhatsApp recuperado correctamente."
        )

        return True

    except Exception as e:

        _log(
            sesion,
            "[AVISO] No se pudo recuperar la interfaz "
            f"mediante Appium: {type(e).__name__}: {e}"
        )

    # --------------------------------------------------------
    # ÚLTIMA COMPROBACIÓN ADB
    # --------------------------------------------------------

    if recuperar_conexion_adb(
        sesion,
        intentos=3,
        espera=3
    ):

        _log(
            sesion,
            "[AVISO] ADB volvió a responder, pero WhatsApp "
            "no pudo recuperarse."
        )

    _log(
        sesion,
        "[ERROR] No se pudo recuperar WhatsApp."
    )

    return False

# ============================================================
# VERIFICAR LISTA PRINCIPAL
# ============================================================

def esta_en_lista_chats(sesion):

    driver = sesion.driver

    try:

        WebDriverWait(
            driver,
            5
        ).until(
            EC.presence_of_element_located(
                (
                    By.ID,
                    "com.whatsapp:id/conversation_list_view_host"
                )
            )
        )

        return True

    except Exception:

        return False

# ============================================================
# OBTENER FILAS DE CHATS VISIBLES
#
# Devuelve las filas actuales de la lista principal.
#
# IMPORTANTE:
# Las filas se obtienen nuevamente cada vez que se llama
# esta función. No se deben guardar para reutilizarlas
# después de entrar a un chat.
# ============================================================

def obtener_filas_chats_visibles(sesion):

    driver = sesion.driver

    try:

        filas = driver.find_elements(
            By.ID,
            "com.whatsapp:id/contact_row_container"
        )

        return filas

    except Exception as e:

        _log(
            sesion,
            f"[ERROR] No se pudieron obtener las filas "
            f"de chats visibles: {e}"
        )

        return []


# ============================================================
# OBTENER NOMBRE DE UNA FILA
# ============================================================

def obtener_nombre_fila_chat(
    sesion,
    fila
):

    try:

        elementos_nombre = fila.find_elements(
            By.ID,
            "com.whatsapp:id/conversations_row_contact_name"
        )

    except Exception:

        return None

    if not elementos_nombre:

        return None

    try:

        nombre = elementos_nombre[0].get_attribute(
            "text"
        )

    except Exception:

        return None

    if not nombre:

        return None

    nombre = nombre.strip()

    if not nombre:

        return None

    return nombre

# ============================================================
# ABRIR FILA DE CHAT
#
# Esta función NO busca el chat por nombre.
#
# Recibe directamente la fila que acaba de ser detectada
# en la lista principal y la abre.
# ============================================================

def abrir_fila_chat(
    sesion,
    fila,
    nombre=None
):

    if fila is None:

        _log(
            sesion,
            "[ERROR] La fila del chat es inválida."
        )

        return False

    if nombre:

        _log(
            sesion,
            f"[INFO] Abriendo chat directamente: {nombre}"
        )

    else:

        _log(
            sesion,
            "[INFO] Abriendo chat directamente desde la fila."
        )

    try:

        clickable = fila.get_attribute(
            "clickable"
        )

        _log(
            sesion,
            f"[INFO] Fila clickable: {clickable}"
        )

    except Exception:

        pass

    try:

        fila.click()

        _log(
            sesion,
            "[OK] Chat seleccionado directamente."
        )

        time.sleep(3)

        return True

    except Exception as e:

        _log(
            sesion,
            f"[ERROR] No se pudo abrir el chat: {e}"
        )

        return False

# ============================================================
# OBTENER CHATS VISIBLES
#
# Devuelve únicamente los nombres de los chats que están
# visibles actualmente en pantalla.
#
# No distingue entre grupos y chats individuales.
# ============================================================

def obtener_chats_visibles(sesion):

    filas = obtener_filas_chats_visibles(
        sesion
    )

    chats = []

    for fila in filas:

        nombre = obtener_nombre_fila_chat(
            sesion,
            fila
        )

        if not nombre:

            continue

        if nombre not in chats:

            chats.append(
                nombre
            )

    return chats

# ============================================================
# OBTENER TODOS LOS CHATS
#
# Recorre la lista principal mediante scroll hasta que
# dejan de aparecer chats nuevos.
#
# Esta función NO abre ningún chat.
# ============================================================

def obtener_todos_los_chats(
    sesion,
    device_id=None,
    max_intentos_sin_nuevos=3,
    pausa_scroll=1.5
):

    driver = sesion.driver

    _log(sesion, "")
    _log(sesion, "=" * 60)
    _log(sesion, "OBTENIENDO TODOS LOS CHATS")
    _log(sesion, "=" * 60)

    # --------------------------------------------------------
    # Verificar que estamos en la lista
    # --------------------------------------------------------

    if not esta_en_lista_chats(sesion):

        _log(
            sesion,
            "[ERROR] No estamos en la lista principal de chats."
        )

        return []

    # --------------------------------------------------------
    # Lista final sin duplicados
    # --------------------------------------------------------

    todos_los_chats = []

    intentos_sin_nuevos = 0
    numero_scroll = 0

    # --------------------------------------------------------
    # Obtener posición inicial
    # --------------------------------------------------------

    try:

        lista = WebDriverWait(
            driver,
            10
        ).until(
            EC.presence_of_element_located(
                (
                    By.ID,
                    "com.whatsapp:id/"
                    "conversation_list_view_host"
                )
            )
        )

    except Exception as e:

        _log(
            sesion,
            "[ERROR] No se encontró el contenedor de chats."
        )

        _log(
            sesion,
            f"Detalle: {e}"
        )

        return []

    # ========================================================
    # RECORRER LISTA
    # ========================================================

    while True:

        # ----------------------------------------------------
        # Leer chats actualmente visibles
        # ----------------------------------------------------

        visibles = obtener_chats_visibles(
            sesion
        )

        nuevos = 0

        for chat in visibles:

            if chat not in todos_los_chats:

                todos_los_chats.append(
                    chat
                )

                nuevos += 1

        # ----------------------------------------------------
        # Mostrar resultado de esta lectura
        # ----------------------------------------------------

        _log(
            sesion,
            ""
        )

        _log(
            sesion,
            f"[INFO] Chats visibles actualmente: "
            f"{len(visibles)}"
        )

        if nuevos > 0:

            _log(
                sesion,
                f"[OK] Chats nuevos encontrados: "
                f"{nuevos}"
            )

        else:

            _log(
                sesion,
                "[INFO] No aparecieron chats nuevos."
            )

        _log(
            sesion,
            f"[INFO] Total acumulado: "
            f"{len(todos_los_chats)}"
        )

        # ----------------------------------------------------
        # Control de intentos sin nuevos
        # ----------------------------------------------------

        if nuevos == 0:

            intentos_sin_nuevos += 1

        else:

            intentos_sin_nuevos = 0

        # ----------------------------------------------------
        # Si llevamos varios intentos sin encontrar nuevos,
        # consideramos que llegamos al final.
        # ----------------------------------------------------

        if (
            intentos_sin_nuevos
            >= max_intentos_sin_nuevos
        ):

            _log(
                sesion,
                ""
            )

            _log(
                sesion,
                "[OK] No aparecen chats nuevos después de "
                f"{max_intentos_sin_nuevos} intentos."
            )

            _log(
                sesion,
                "[OK] Se considera alcanzado el final de la lista."
            )

            break

        # ----------------------------------------------------
        # Hacer scroll
        # ----------------------------------------------------

        numero_scroll += 1

        _log(
            sesion,
            ""
        )

        _log(
            sesion,
            f"[SCROLL {numero_scroll}] "
            f"Desplazando lista hacia abajo..."
        )

        try:

            driver.execute_script(
                "mobile: swipeGesture",
                {
                    "left": 100,
                    "top": 300,
                    "width": 880,
                    "height": 1500,
                    "direction": "up",
                    "percent": 0.75
                }
            )

            _log(
                sesion,
                "[OK] Swipe ejecutado."
            )

        except Exception as e:

            _log(
                sesion,
                f"[ERROR] No se pudo desplazar la lista: {e}"
            )

            break

        # ----------------------------------------------------
        # Esperar a que WhatsApp actualice la lista
        # ----------------------------------------------------

        time.sleep(
            pausa_scroll
        )

    # ========================================================
    # RESULTADO
    # ========================================================

    _log(sesion, "")
    _log(sesion, "=" * 60)
    _log(sesion, "RESULTADO DE DETECCIÓN")
    _log(sesion, "=" * 60)

    _log(
        sesion,
        f"[OK] Total de chats detectados: "
        f"{len(todos_los_chats)}"
    )

    for indice, chat in enumerate(
        todos_los_chats,
        1
    ):

        _log(
            sesion,
            f"[{indice}] {chat}"
        )

    _log(sesion, "=" * 60)

    # ========================================================
    # GUARDAR RESULTADO DEL ESCANEO
    # ========================================================

    if device_id:

        if guardar_grupos_dispositivo(
            device_id,
            todos_los_chats
        ):

            _log(
                sesion,
                f"[OK] Lista de chats guardada para "
                f"el dispositivo {device_id}."
            )

        else:

            _log(
                sesion,
                "[AVISO] No se pudo guardar la lista "
                "de chats del dispositivo."
            )

    return todos_los_chats


# ============================================================
# ABRIR BUSCADOR
# ============================================================

def abrir_busqueda(sesion):

    driver = sesion.driver

    _log(sesion, "")
    _log(sesion, "=" * 60)
    _log(sesion, "ABRIENDO BÚSQUEDA DE CHATS")
    _log(sesion, "=" * 60)

    try:

        buscador = WebDriverWait(
            driver,
            10
        ).until(
            EC.element_to_be_clickable(
                (
                    By.ID,
                    "com.whatsapp:id/search_text"
                )
            )
        )

        _log(
            sesion,
            "[OK] Botón de búsqueda encontrado."
        )

        buscador.click()

        _log(
            sesion,
            "[OK] Búsqueda abierta."
        )

        time.sleep(1)

        return True

    except Exception as e:

        _log(
            sesion,
            f"[ERROR] No se pudo abrir la búsqueda: {e}"
        )

        return False


# ============================================================
# BUSCAR CHAT
# ============================================================

def buscar_chat(sesion, nombre):

    if not nombre:

        _log(
            sesion,
            "[ERROR] El nombre del chat está vacío."
        )

        return False

    driver = sesion.driver

    _log(sesion, "")
    _log(sesion, "=" * 60)
    _log(sesion, "BUSCANDO CHAT")
    _log(sesion, "=" * 60)

    _log(
        sesion,
        f"Chat buscado: {nombre}"
    )

    if not abrir_busqueda(sesion):

        return False

    try:

        campo_busqueda = WebDriverWait(
            driver,
            10
        ).until(
            EC.presence_of_element_located(
                (
                    By.ID,
                    "com.whatsapp:id/search_input"
                )
            )
        )

        _log(
            sesion,
            "[OK] Campo de búsqueda encontrado."
        )

        campo_busqueda.click()

        campo_busqueda.clear()

        campo_busqueda.send_keys(
            nombre
        )

        _log(
            sesion,
            f"[OK] Texto de búsqueda escrito: {nombre}"
        )

        time.sleep(2)

        return True

    except Exception as e:

        _log(
            sesion,
            f"[ERROR] No se pudo escribir en la búsqueda: {e}"
        )

        return False


# ============================================================
# COMPROBAR NOMBRE DE CHAT
#
# WhatsApp puede mostrar nombres largos truncados en el
# resultado de búsqueda.
#
# Ejemplo:
#
# Nombre real:
# GdCG18: OSTIA, QUE VIVA ESPAÑA
#
# Nombre mostrado:
# GdCG18: OSTIA, QUE VIVA ESPAÑA...
# ============================================================

def _coincide_nombre_chat(
    nombre_buscado,
    nombre_mostrado
):

    nombre_buscado = (
        nombre_buscado
        or ""
    ).strip()

    nombre_mostrado = (
        nombre_mostrado
        or ""
    ).strip()

    if not nombre_buscado or not nombre_mostrado:
        return False

    # --------------------------------------------------------
    # Coincidencia exacta
    # --------------------------------------------------------

    if nombre_mostrado == nombre_buscado:

        return True

    # --------------------------------------------------------
    # Comprobar si WhatsApp truncó el nombre
    # --------------------------------------------------------

    truncado = (
        nombre_mostrado.endswith("...")
        or nombre_mostrado.endswith("…")
    )

    if not truncado:

        return False

    # --------------------------------------------------------
    # Eliminar los puntos suspensivos
    # --------------------------------------------------------

    if nombre_mostrado.endswith("..."):

        parte_visible = (
            nombre_mostrado[:-3]
            .rstrip()
        )

    else:

        parte_visible = (
            nombre_mostrado[:-1]
            .rstrip()
        )

    if not parte_visible:

        return False

    # --------------------------------------------------------
    # El texto visible debe ser el inicio del nombre real
    # --------------------------------------------------------

    return nombre_buscado.startswith(
        parte_visible
    )


# ============================================================
# ABRIR CHAT
# ============================================================

def abrir_chat(sesion, nombre):

    if not nombre:

        _log(
            sesion,
            "[ERROR] El nombre del chat está vacío."
        )

        return False

    driver = sesion.driver

    _log(sesion, "")
    _log(sesion, "=" * 60)
    _log(sesion, "ABRIENDO CHAT")
    _log(sesion, "=" * 60)

    _log(
        sesion,
        f"Chat solicitado: {nombre}"
    )

    try:

        filas = WebDriverWait(
            driver,
            10
        ).until(
            EC.presence_of_all_elements_located(
                (
                    By.ID,
                    "com.whatsapp:id/contact_row_container"
                )
            )
        )

        _log(
            sesion,
            f"[INFO] Filas de chat encontradas: {len(filas)}"
        )

    except Exception as e:

        _log(
            sesion,
            "[ERROR] No se encontraron filas de chats."
        )

        _log(
            sesion,
            f"Detalle: {e}"
        )

        return False

    fila_encontrada = None

    for indice, fila in enumerate(
        filas,
        1
    ):

        try:

            elementos_nombre = fila.find_elements(
                By.ID,
                "com.whatsapp:id/conversations_row_contact_name"
            )

            if not elementos_nombre:

                _log(
                    sesion,
                    f"[FILA {indice}] No tiene nombre."
                )

                continue

            texto = (
                elementos_nombre[0]
                .get_attribute("text")
                or ""
            )

            texto = texto.strip()

            _log(
                sesion,
                f"[FILA {indice}] Texto encontrado: '{texto}'"
            )

            _log(
                sesion,
                f"[FILA {indice}] Texto buscado:   '{nombre}'"
            )

            # ------------------------------------------------
            # COMPARAR NOMBRE
            # ------------------------------------------------

            if _coincide_nombre_chat(
                nombre,
                texto
            ):

                fila_encontrada = fila

                if texto == nombre:

                    _log(
                        sesion,
                        f"[OK] Coincidencia exacta en fila {indice}."
                    )

                else:

                    _log(
                        sesion,
                        f"[OK] Coincidencia por nombre truncado "
                        f"en fila {indice}."
                    )

                break

        except Exception as e:

            _log(
                sesion,
                f"[AVISO] Error leyendo fila {indice}: {e}"
            )

            continue

    if fila_encontrada is None:

        _log(
            sesion,
            f"[ERROR] No se encontró el chat '{nombre}'."
        )

        return False

    try:

        clickable = fila_encontrada.get_attribute(
            "clickable"
        )

        _log(
            sesion,
            f"[INFO] Fila clickable: {clickable}"
        )

    except Exception:

        pass

    try:

        fila_encontrada.click()

        _log(
            sesion,
            "[OK] Chat seleccionado."
        )

        time.sleep(3)

        return True

    except Exception as e:

        _log(
            sesion,
            f"[ERROR] No se pudo abrir el chat: {e}"
        )

        return False


# ============================================================
# VOLVER A LISTA DE CHATS
# ============================================================

def volver_a_lista_chats(sesion):

    driver = sesion.driver

    _log(sesion, "")
    _log(sesion, "=" * 60)
    _log(sesion, "VOLVIENDO A LISTA DE CHATS")
    _log(sesion, "=" * 60)

    # --------------------------------------------------------
    # Si ya estamos en la lista, no hacer ningún BACK
    # --------------------------------------------------------

    if esta_en_lista_chats(sesion):

        _log(
            sesion,
            "[OK] Ya estamos en la lista principal."
        )

        return True

    # --------------------------------------------------------
    # Intentar regresar mediante BACK
    #
    # Cuando el chat fue abierto desde el buscador, WhatsApp
    # puede necesitar más de un BACK:
    #
    #   Chat
    #      ↓
    #   Resultado búsqueda
    #      ↓
    #   Lista principal
    #
    # Por eso permitimos varios intentos.
    # --------------------------------------------------------

    max_intentos = 6

    for intento in range(
        1,
        max_intentos + 1
    ):

        _log(
            sesion,
            f"[INFO] Regresando a lista... "
            f"intento {intento}/{max_intentos}"
        )

        try:

            driver.back()

            _log(
                sesion,
                "[OK] Botón atrás ejecutado."
            )

        except Exception as e:

            _log(
                sesion,
                f"[ERROR] No se pudo ejecutar atrás: {e}"
            )

            return False

        # ----------------------------------------------------
        # Dar tiempo a WhatsApp para cambiar de pantalla
        # ----------------------------------------------------

        time.sleep(2)

        # ----------------------------------------------------
        # Comprobar si ya estamos en la lista
        # ----------------------------------------------------

        if esta_en_lista_chats(sesion):

            _log(
                sesion,
                "[OK] Lista principal de chats detectada."
            )

            return True

        _log(
            sesion,
            "[INFO] Todavía no estamos en la lista principal."
        )

    # --------------------------------------------------------
    # Se agotaron los intentos
    # --------------------------------------------------------

    _log(
        sesion,
        "[ERROR] No se pudo regresar a la lista principal "
        f"después de {max_intentos} intentos."
    )

    return False

# ============================================================
# CAPTURAR XML
#
# TEMPORAL
# Se eliminará después de terminar la auditoría.
# ============================================================

def capturar_xml(
    sesion,
    nombre_archivo="chats_principal.xml"
):

    driver = sesion.driver

    _log(sesion, "")
    _log(sesion, "=" * 60)
    _log(sesion, "CAPTURANDO XML DE WHATSAPP")
    _log(sesion, "=" * 60)

    try:

        xml = driver.page_source

        with open(
            nombre_archivo,
            "w",
            encoding="utf-8"
        ) as archivo:

            archivo.write(xml)

        _log(
            sesion,
            f"[OK] XML guardado: {nombre_archivo}"
        )

        _log(
            sesion,
            f"[OK] Caracteres capturados: {len(xml)}"
        )

        return xml

    except Exception as e:

        _log(
            sesion,
            f"[ERROR] No se pudo capturar XML: {e}"
        )

        return None