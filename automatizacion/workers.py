# ============================================================
# WORKERS DE DISPOSITIVOS
# ============================================================

import time
import threading

from dispositivos import listar_dispositivos
from sesiones import DeviceSession

from automatizacion.secuencia import procesar_chat
from automatizacion.cola_chats import ColaChats

from whatsapp.chats import (
    reiniciar_whatsapp,
    obtener_filas_chats_visibles,
    obtener_nombre_fila_chat,
    abrir_fila_chat,
    volver_a_lista_chats,
)


# ============================================================
# CONFIGURACIÓN
# ============================================================

SYSTEM_PORT_BASE = 8200

# Número máximo de reintentos para un mismo chat.
#
# El primer intento NO cuenta como reintento.
#
# Ejemplo:
#
#   Intento inicial
#   Reintento 1
#   Reintento 2
#   Reintento 3
#
MAX_REINTENTOS_CHAT = 3

# Número máximo de veces que intentaremos hacer scroll sin
# conseguir avanzar realmente en la lista.
MAX_SCROLL_SIN_AVANCE = 2

# Distancia vertical del scroll.
SCROLL_START_PERCENT = 0.80
SCROLL_END_PERCENT = 0.30


# ============================================================
# WORKER
# ============================================================

class Worker:

    def __init__(
        self,
        device_id,
        system_port,
        trabajos=None,
        reporte=None,
        alias_dispositivo=None
    ):

        self.device_id = device_id
        self.system_port = system_port

        self.cola = ColaChats(
            trabajos or []
        )

        self.sesion = DeviceSession(
            device_id,
            system_port
        )

        # ====================================================
        # REPORTE
        # ====================================================

        self.reporte = reporte

        self.alias_dispositivo = alias_dispositivo

        self.activo = False

        # ====================================================
        # CONTROL DEL HILO
        # ====================================================

        self.thread = None

        self.detener_evento = threading.Event()

        self.resultado = False

        # ====================================================
        # MODO TODOS
        # ====================================================

        # False:
        #   Utiliza la ColaChats tradicional.
        #
        # True:
        #   Descubre los chats dinámicamente desde WhatsApp.
        #
        # Esta propiedad será activada posteriormente desde
        # la interfaz cuando el usuario seleccione "Todos".

        self.modo_todos = False

        self.modo_prueba_todos = False

        # Secuencia que se utilizará cuando modo_todos=True.

        self.secuencia_todos = []

        # ====================================================
        # ESTADO DINÁMICO DE "TODOS"
        # ====================================================

        # Chats que terminaron correctamente.
        #
        # IMPORTANTE:
        # Un chat solamente entra aquí cuando TODA su secuencia
        # terminó correctamente.

        self.chats_procesados = set()

        # Chats que agotaron todos sus reintentos.
        #
        # No se consideran procesados correctamente, pero se
        # guardan aquí para evitar entrar en un ciclo infinito
        # intentando el mismo chat una y otra vez.

        self.chats_error = set()

    # ========================================================
    # INFORMACIÓN
    # ========================================================

    def _log(self, mensaje):

        print(
            f"[WORKER {self.device_id}] {mensaje}"
        )

    # ========================================================
    # CONFIGURAR MODO TODOS
    # ========================================================

    def configurar_modo_todos(
        self,
        secuencia
    ):

        self.modo_todos = True

        self.secuencia_todos = list(
            secuencia or []
        )

        # Limpiar estado de una ejecución anterior.

        self.chats_procesados.clear()
        self.chats_error.clear()

        self._log(
            "[OK] Modo 'Todos' configurado."
        )

        self._log(
            f"[INFO] Acciones por chat: "
            f"{len(self.secuencia_todos)}"
        )

    def configurar_modo_prueba_todos(self):
        self.modo_prueba_todos = True
        self.modo_todos = False

        self.chats_procesados.clear()
        self.chats_error.clear()

        self._log(
            "[TEST] Modo PRUEBA TODOS activado."
        )
        self._log(
            "[TEST] No se ejecutarán acciones ni se enviarán mensajes."
        )

    def procesar_chat_prueba(self, nombre, fila):
        self._log("")
        self._log("=" * 60)
        self._log(f"[TEST] PROBANDO CHAT: {nombre}")
        self._log("=" * 60)

        if fila is None:
            self._log(
                f"[TEST][ERROR] No se encontró la fila de: {nombre}"
            )
            return False

        if not abrir_fila_chat(
            self.sesion,
            fila,
            nombre
        ):
            self._log(
                f"[TEST][ERROR] No se pudo abrir: {nombre}"
            )
            return False

        self._log(
            f"[TEST][OK] Chat abierto: {nombre}"
        )

        self._log(
            "[TEST] No se ejecutará ninguna acción."
        )

        self._log(
            "[TEST] No se enviará ningún mensaje."
        )

        time.sleep(1)

        if not volver_a_lista_chats(
            self.sesion
        ):
            self._log(
                "[TEST][ERROR] No se pudo regresar a la lista."
            )
            return False

        self._log(
            f"[TEST][OK] Regresó a la lista: {nombre}"
        )

        return True

    def procesar_todos_prueba(self):
        self._log("")
        self._log("=" * 60)
        self._log("PRUEBA: RECORRIDO DE TODOS LOS CHATS")
        self._log("=" * 60)

        self.chats_procesados.clear()
        self.chats_error.clear()

        intentos_sin_avance = 0

        while not self.detencion_solicitada():

            filas = obtener_filas_chats_visibles(
                self.sesion
            )

            chat_encontrado = False

            for fila in filas:

                if self.detencion_solicitada():
                    break

                nombre = obtener_nombre_fila_chat(
                    self.sesion,
                    fila
                )

                if not nombre:
                    continue

                self._log(
                    f"[TEST] Chat visible detectado: {nombre}"
                )

                if nombre in self.chats_procesados:
                    continue

                if nombre in self.chats_error:
                    continue

                chat_encontrado = True

                exito = self.procesar_chat_prueba(
                    nombre,
                    fila
                )

                if exito:

                    self.chats_procesados.add(
                        nombre
                    )

                    self._log(
                        f"[TEST][OK] Marcado como procesado: {nombre}"
                    )

                else:

                    self.chats_error.add(
                        nombre
                    )

                    self._log(
                        f"[TEST][ERROR] Marcado como error: {nombre}"
                    )

                # Muy importante:
                # después de volver a la lista NO seguimos
                # usando las filas que acabamos de obtener.
                #
                # Volvemos a escanear desde cero porque
                # WhatsApp puede haber reordenado la lista.
                break

            if self.detencion_solicitada():
                break

            if chat_encontrado:
                intentos_sin_avance = 0
                continue

            # No encontramos ningún chat nuevo visible.
            self._log(
                "[TEST] No hay chats nuevos visibles."
            )

            firma_antes = self.obtener_firma_chats_visibles()

            if not self.hacer_scroll_lista():

                self._log(
                    "[TEST] No se pudo hacer más scroll."
                )

                break

            time.sleep(1)

            firma_despues = self.obtener_firma_chats_visibles()

            if firma_antes == firma_despues:

                intentos_sin_avance += 1

                self._log(
                    f"[TEST] Scroll sin avance "
                    f"({intentos_sin_avance}/2)."
                )

            else:

                intentos_sin_avance = 0

            if intentos_sin_avance >= 2:

                self._log(
                    "[TEST] No hay más chats por recorrer."
                )

                break

        self._log("")
        self._log("=" * 60)
        self._log("PRUEBA FINALIZADA")
        self._log("=" * 60)

        self._log(
            f"[TEST] Chats abiertos correctamente: "
            f"{len(self.chats_procesados)}"
        )

        self._log(
            f"[TEST] Chats con error: "
            f"{len(self.chats_error)}"
        )

        return len(self.chats_error) == 0

    # ========================================================
    # SOLICITAR DETENCIÓN
    # ========================================================

    def solicitar_detencion(self):

        self._log(
            "[INFO] Solicitud de detención recibida."
        )

        self.detener_evento.set()

        try:

            pendientes = (
                self.cola.cantidad_pendientes()
            )

            self.cola.pendientes.clear()

            self._log(
                f"[OK] Se cancelaron "
                f"{pendientes} trabajo(s) pendientes."
            )

        except Exception as e:

            self._log(
                f"[AVISO] No se pudo limpiar "
                f"la cola: {e}"
            )

    # ========================================================
    # ESTADO DE DETENCIÓN
    # ========================================================

    def detencion_solicitada(self):

        return self.detener_evento.is_set()

    # ========================================================
    # CONECTAR
    # ========================================================

    def conectar(self):

        if self.detencion_solicitada():

            self._log(
                "[INFO] Conexión cancelada."
            )

            return False

        self._log("")
        self._log("=" * 60)
        self._log("CONECTANDO WORKER")
        self._log("=" * 60)

        self._log(
            f"Dispositivo : {self.device_id}"
        )

        self._log(
            f"System Port : {self.system_port}"
        )

        try:

            self.sesion.conectar()

            if self.detencion_solicitada():

                self._log(
                    "[INFO] Detención solicitada "
                    "después de conectar."
                )

                return False

            self.activo = True

            self._log(
                "[OK] Sesión Appium conectada."
            )

            return True

        except Exception as e:

            self._log(
                f"[ERROR] No se pudo conectar: {e}"
            )

            self.activo = False

            return False

    # ========================================================
    # RECUPERAR WHATSAPP
    # ========================================================

    def recuperar_whatsapp(self):

        if self.detencion_solicitada():

            self._log(
                "[INFO] Recuperación cancelada "
                "por solicitud de detención."
            )

            return False

        self._log("")
        self._log("=" * 60)
        self._log("RECUPERACIÓN DE WHATSAPP")
        self._log("=" * 60)

        self._log(
            "[INFO] Reiniciando WhatsApp..."
        )

        try:

            resultado = reiniciar_whatsapp(
                self.sesion
            )

        except Exception as e:

            self._log(
                f"[ERROR] Excepción reiniciando WhatsApp: {e}"
            )

            return False

        if not resultado:

            self._log(
                "[ERROR] No se pudo reiniciar WhatsApp."
            )

            return False

        self._log(
            "[OK] WhatsApp recuperado correctamente."
        )

        return True

    # ========================================================
    # OBTENER CHATS VISIBLES
    # ========================================================

    def obtener_chats_visibles_actuales(self):

        filas = obtener_filas_chats_visibles(
            self.sesion
        )

        resultado = []

        for fila in filas:

            if self.detencion_solicitada():
                break

            nombre = obtener_nombre_fila_chat(
                self.sesion,
                fila
            )

            if not nombre:
                continue

            resultado.append(
                {
                    "nombre": nombre,
                    "fila": fila
                }
            )

        return resultado

    # ========================================================
    # OBTENER FIRMA DE LOS CHATS VISIBLES
    # ========================================================

    def obtener_firma_chats_visibles(self):

        chats = self.obtener_chats_visibles_actuales()

        return tuple(
            item["nombre"]
            for item in chats
        )

    # ========================================================
    # HACER SCROLL DE LA LISTA
    # ========================================================

    def hacer_scroll_lista(self):

        if self.detencion_solicitada():
            return False

        driver = self.sesion.driver

        if driver is None:
            return False

        try:

            size = driver.get_window_size()

            width = size["width"]
            height = size["height"]

            x = int(
                width / 2
            )

            y_inicio = int(
                height * SCROLL_START_PERCENT
            )

            y_fin = int(
                height * SCROLL_END_PERCENT
            )

            self._log(
                "[INFO] Desplazando lista de chats..."
            )

            driver.swipe(
                x,
                y_inicio,
                x,
                y_fin,
                600
            )

            time.sleep(1)

            return True

        except Exception as e:

            self._log(
                f"[ERROR] No se pudo desplazar la lista: {e}"
            )

            return False

    # ========================================================
    # BUSCAR FILA DENTRO DE LOS CHATS VISIBLES
    # ========================================================

    def encontrar_fila_chat_visible(
        self,
        nombre
    ):

        chats = self.obtener_chats_visibles_actuales()

        for item in chats:

            if item["nombre"] == nombre:

                return item["fila"]

        return None

    # ========================================================
    # ENCONTRAR CHAT PARA REINTENTO
    # ========================================================

    def encontrar_chat_para_reintento(
        self,
        nombre
    ):

        # ----------------------------------------------------
        # IMPORTANTE:
        #
        # No utilizamos la búsqueda de WhatsApp.
        #
        # Solamente inspeccionamos las filas que están
        # actualmente visibles.
        # ----------------------------------------------------

        self._log(
            f"[INFO] Buscando nuevamente la fila visible "
            f"del chat: {nombre}"
        )

        fila = self.encontrar_fila_chat_visible(
            nombre
        )

        if fila is not None:

            return fila

        # ----------------------------------------------------
        # Si el chat no está actualmente visible, avanzamos
        # mediante scroll.
        #
        # No reutilizamos ninguna fila anterior porque podría
        # ser un WebElement inválido después del reinicio.
        # ----------------------------------------------------

        firma_anterior = (
            self.obtener_firma_chats_visibles()
        )

        sin_avance = 0

        while not self.detencion_solicitada():

            if self.encontrar_fila_chat_visible(
                nombre
            ) is not None:

                return self.encontrar_fila_chat_visible(
                    nombre
                )

            if not self.hacer_scroll_lista():

                return None

            firma_nueva = (
                self.obtener_firma_chats_visibles()
            )

            if firma_nueva == firma_anterior:

                sin_avance += 1

            else:

                sin_avance = 0

            firma_anterior = firma_nueva

            if sin_avance >= MAX_SCROLL_SIN_AVANCE:

                break

        return None

    # ========================================================
    # PROCESAR CHAT CON REINTENTOS
    # ========================================================

    def procesar_chat_con_reintentos(
        self,
        chat,
        secuencia,
        fila_inicial=None,
        usar_cola=False,
        trabajo=None
    ):

        self._log("")
        self._log("=" * 60)
        self._log("PROCESANDO CHAT")
        self._log("=" * 60)

        self._log(
            f"Chat: {chat}"
        )

        self._log(
            f"Acciones: {len(secuencia)}"
        )

        inicio_total = time.time()

        # ====================================================
        # ESTADO DEL CHAT
        # ====================================================

        inicio_accion = 1

        reintentos = 0

        fila_actual = fila_inicial

        # ====================================================
        # INTENTOS
        # ====================================================

        while True:

            if self.detencion_solicitada():

                self._log(
                    "[INFO] Chat cancelado por "
                    "solicitud de detención: "
                    f"{chat}"
                )

                if usar_cola and trabajo is not None:

                    self.cola.marcar_error(
                        trabajo
                    )

                return False

            # ------------------------------------------------
            # MOSTRAR ESTADO DEL INTENTO
            # ------------------------------------------------

            if reintentos == 0:

                self._log("")
                self._log(
                    "[INTENTO INICIAL] "
                    f"Procesando chat: {chat}"
                )

            else:

                self._log("")
                self._log(
                    "=" * 60
                )

                self._log(
                    f"[REINTENTO {reintentos}/"
                    f"{MAX_REINTENTOS_CHAT}] "
                    f"Chat: {chat}"
                )

                self._log(
                    f"[INFO] Reanudando desde "
                    f"acción {inicio_accion}."
                )

                self._log(
                    "=" * 60
                )

            # ------------------------------------------------
            # SI ES UN REINTENTO, LA FILA DEBE SER NUEVA
            # ------------------------------------------------

            if reintentos > 0:

                fila_actual = (
                    self.encontrar_chat_para_reintento(
                        chat
                    )
                )

                if fila_actual is None:

                    self._log(
                        "[ERROR] No se encontró nuevamente "
                        f"el chat visible: {chat}"
                    )

                    resultado = {
                        "exito": False,
                        "etapa": "preparacion",
                        "accion_fallida": None,
                        "acciones_completadas": (
                            inicio_accion - 1
                        )
                    }

                else:

                    resultado = None

            else:

                resultado = None

            # ------------------------------------------------
            # PROCESAR CHAT
            # ------------------------------------------------

            inicio_intento = time.time()

            if resultado is None:

                try:

                    resultado = procesar_chat(
                        self.sesion,
                        chat,
                        secuencia,
                        fila=fila_actual,
                        reporte=self.reporte,
                        alias_dispositivo=self.alias_dispositivo,
                        inicio_accion=inicio_accion
                    )

                except Exception as e:

                    self._log(
                        f"[ERROR] Excepción procesando chat: {e}"
                    )

                    resultado = {
                        "exito": False,
                        "etapa": "accion",
                        "accion_fallida": inicio_accion,
                        "acciones_completadas": (
                            inicio_accion - 1
                        )
                    }

            duracion_intento = int(
                time.time() - inicio_intento
            )

            # =================================================
            # NORMALIZAR RESULTADO
            # =================================================

            if isinstance(
                resultado,
                dict
            ):

                exito = resultado.get(
                    "exito",
                    False
                )

                etapa = resultado.get(
                    "etapa"
                )

                accion_fallida = resultado.get(
                    "accion_fallida"
                )

                acciones_completadas = resultado.get(
                    "acciones_completadas",
                    0
                )

            else:

                exito = bool(
                    resultado
                )

                if exito:

                    etapa = "completada"
                    accion_fallida = None
                    acciones_completadas = len(
                        secuencia
                    )

                else:

                    etapa = "accion"
                    accion_fallida = inicio_accion
                    acciones_completadas = (
                        inicio_accion - 1
                    )

            # =================================================
            # MOSTRAR RESULTADO
            # =================================================

            self._log(
                f"[RESULTADO] Etapa: {etapa}"
            )

            self._log(
                f"[RESULTADO] Acciones completadas: "
                f"{acciones_completadas}/{len(secuencia)}"
            )

            if accion_fallida is not None:

                self._log(
                    f"[RESULTADO] Acción fallida: "
                    f"{accion_fallida}"
                )

            # =================================================
            # CHAT COMPLETADO
            # =================================================

            if exito:

                if usar_cola and trabajo is not None:

                    self.cola.marcar_completado(
                        trabajo
                    )

                self._log("")
                self._log(
                    "=" * 60
                )

                self._log(
                    f"[OK] Chat completado: {chat}"
                )

                self._log(
                    f"Tiempo del intento: "
                    f"{duracion_intento} segundos"
                )

                self._log(
                    f"Tiempo total: "
                    f"{int(time.time() - inicio_total)} segundos"
                )

                self._log(
                    "=" * 60
                )

                return True

            # =================================================
            # TODAS LAS ACCIONES COMPLETADAS PERO NO VOLVIÓ
            # =================================================

            if (
                etapa == "volver_lista"
                and acciones_completadas >= len(secuencia)
            ):

                self._log("")
                self._log(
                    "=" * 60
                )

                self._log(
                    "[INFO] Todas las acciones del chat "
                    "ya fueron completadas."
                )

                self._log(
                    "[INFO] El problema ocurrió únicamente "
                    "al regresar a la lista."
                )

                self._log(
                    "[INFO] NO se repetirá ninguna acción."
                )

                if self.recuperar_whatsapp():

                    self._log(
                        "[OK] WhatsApp recuperado después "
                        "del problema de navegación."
                    )

                    self._log(
                        "[OK] El chat se considera completado."
                    )

                    if usar_cola and trabajo is not None:

                        self.cola.marcar_completado(
                            trabajo
                        )

                    self._log(
                        "=" * 60
                    )

                    return True

                self._log(
                    "[ERROR] No se pudo recuperar WhatsApp."
                )

                self._log(
                    "[ERROR] El chat no podrá continuar."
                )

                self._log(
                    "[IMPORTANTE] No se repetirán las acciones "
                    "ya completadas."
                )

                if usar_cola and trabajo is not None:

                    self.cola.marcar_error(
                        trabajo
                    )

                return False

            # =================================================
            # CHAT FALLÓ DURANTE UNA ACCIÓN
            # =================================================

            self._log("")
            self._log(
                "=" * 60
            )

            self._log(
                f"[ERROR] Chat falló: {chat}"
            )

            # -------------------------------------------------
            # DETERMINAR DESDE DÓNDE REANUDAR
            # -------------------------------------------------

            if etapa == "accion":

                if accion_fallida is not None:

                    try:

                        inicio_accion = int(
                            accion_fallida
                        )

                    except (
                        TypeError,
                        ValueError
                    ):

                        inicio_accion = 1

                    if inicio_accion < 1:

                        inicio_accion = 1

                    if inicio_accion > len(secuencia):

                        inicio_accion = 1

                    self._log(
                        f"[ERROR] Acción fallida: "
                        f"{inicio_accion}"
                    )

                    self._log(
                        f"[INFO] Acciones ya completadas: "
                        f"{max(0, inicio_accion - 1)}"
                    )

                    self._log(
                        f"[REINTENTO] Se reanudará desde "
                        f"la acción {inicio_accion}."
                    )

                else:

                    inicio_accion = 1

                    self._log(
                        "[AVISO] Se detectó fallo de acción, "
                        "pero no se recibió el número."
                    )

                    self._log(
                        "[INFO] Se reanudará desde la acción 1."
                    )

            elif etapa == "preparacion":

                inicio_accion = 1

                self._log(
                    "[INFO] El fallo ocurrió durante "
                    "la preparación del chat."
                )

                self._log(
                    "[REINTENTO] Se comenzará desde "
                    "la acción 1."
                )

            else:

                if accion_fallida is not None:

                    try:

                        inicio_accion = int(
                            accion_fallida
                        )

                    except (
                        TypeError,
                        ValueError
                    ):

                        inicio_accion = 1

                    if inicio_accion < 1:

                        inicio_accion = 1

                    self._log(
                        f"[AVISO] Etapa desconocida: {etapa}"
                    )

                    self._log(
                        f"[REINTENTO] Se utilizará la acción "
                        f"{inicio_accion}."
                    )

                else:

                    inicio_accion = 1

                    self._log(
                        f"[AVISO] Etapa desconocida: {etapa}"
                    )

                    self._log(
                        "[REINTENTO] Se comenzará desde "
                        "la acción 1."
                    )

            self._log(
                f"Tiempo del intento: "
                f"{duracion_intento} segundos"
            )

            # =================================================
            # ¿YA SE AGOTARON LOS REINTENTOS?
            # =================================================

            if reintentos >= MAX_REINTENTOS_CHAT:

                self._log("")
                self._log(
                    "=" * 60
                )

                self._log(
                    f"[ERROR] Se agotaron los "
                    f"{MAX_REINTENTOS_CHAT} reintentos "
                    f"para el chat: {chat}"
                )

                self._log(
                    f"[ERROR] Última acción a reintentar: "
                    f"{inicio_accion}"
                )

                self._log(
                    "[ERROR] El chat se marcará "
                    "como error definitivo."
                )

                if usar_cola and trabajo is not None:

                    self.cola.marcar_error(
                        trabajo
                    )

                return False

            # =================================================
            # PREPARAR REINTENTO
            # =================================================

            reintentos += 1

            self._log("")
            self._log(
                "=" * 60
            )

            self._log(
                f"[RECUPERACIÓN] Preparando "
                f"reintento {reintentos}/"
                f"{MAX_REINTENTOS_CHAT}"
            )

            self._log(
                f"[INFO] Chat: {chat}"
            )

            self._log(
                f"[INFO] Acción a reanudar: "
                f"{inicio_accion}"
            )

            self._log(
                "=" * 60
            )

            # ------------------------------------------------
            # SOFT RESET
            # ------------------------------------------------

            if not self.recuperar_whatsapp():

                self._log(
                    "[ERROR] No fue posible recuperar "
                    "WhatsApp."
                )

                self._log(
                    "[INFO] Se conservará el punto de "
                    "reanudación: acción "
                    f"{inicio_accion}."
                )

                continue

            # ------------------------------------------------
            # ESPERA PEQUEÑA
            # ------------------------------------------------

            if self.detener_evento.wait(
                timeout=1
            ):

                self._log(
                    "[INFO] Reintento cancelado "
                    "por solicitud de detención."
                )

                if usar_cola and trabajo is not None:

                    self.cola.marcar_error(
                        trabajo
                    )

                return False

            self._log(
                "[OK] Recuperación completada."
            )

            self._log(
                f"[INFO] Reintentando chat "
                f"desde acción {inicio_accion}..."
            )

            # ------------------------------------------------
            # IMPORTANTE:
            #
            # NO reutilizamos fila_actual.
            #
            # En el siguiente ciclo se buscará nuevamente una
            # fila válida después del reinicio.
            # ------------------------------------------------

            fila_actual = None

    # ========================================================
    # PROCESAR UN CHAT DE LA COLA TRADICIONAL
    # ========================================================

    def procesar_siguiente(self):

        if self.detencion_solicitada():

            self._log(
                "[INFO] Worker detenido antes "
                "de tomar el siguiente chat."
            )

            return False

        trabajo = self.cola.siguiente()

        if trabajo is None:

            self._log(
                "[INFO] No hay chats pendientes."
            )

            return False

        chat = trabajo.get(
            "chat"
        )

        secuencia = trabajo.get(
            "secuencia",
            []
        )

        # ----------------------------------------------------
        # Modo tradicional.
        #
        # El Worker todavía puede procesar trabajos que le
        # fueron entregados explícitamente.
        # ----------------------------------------------------

        return self.procesar_chat_con_reintentos(
            chat=chat,
            secuencia=secuencia,
            fila_inicial=None,
            usar_cola=True,
            trabajo=trabajo
        )

    # ========================================================
    # PROCESAR TODOS LOS CHATS DINÁMICAMENTE
    # ========================================================

    def procesar_todos(self):

        secuencia = self.secuencia_todos

        if not secuencia:

            self._log(
                "[ERROR] No existe una secuencia configurada "
                "para el modo 'Todos'."
            )

            return False

        self._log("")
        self._log("=" * 60)
        self._log("INICIANDO RECORRIDO DINÁMICO")
        self._log("=" * 60)

        self._log(
            "[INFO] Los chats se descubrirán directamente "
            "desde la lista de WhatsApp."
        )

        self._log(
            "[INFO] No se utilizará una lista JSON."
        )

        self._log(
            "[INFO] No se utilizará la búsqueda de WhatsApp."
        )

        self._log(
            f"[INFO] Acciones por chat: {len(secuencia)}"
        )

        # ----------------------------------------------------
        # Estado temporal de scroll.
        # ----------------------------------------------------

        firma_anterior = None
        scroll_sin_avance = 0

        while not self.detencion_solicitada():

            # =================================================
            # OBTENER FILAS ACTUALES
            # =================================================

            chats_visibles = (
                self.obtener_chats_visibles_actuales()
            )

            if not chats_visibles:

                self._log(
                    "[INFO] No se encontraron chats visibles."
                )

                break

            self._log("")
            self._log(
                f"[INFO] Chats visibles actualmente: "
                f"{len(chats_visibles)}"
            )

            # =================================================
            # PROCESAR CHATS VISIBLES
            # =================================================

            se_proceso_chat = False

            for item in chats_visibles:

                if self.detencion_solicitada():

                    break

                nombre = item["nombre"]
                fila = item["fila"]

                # ------------------------------------------------
                # Si ya terminó correctamente, se ignora.
                # ------------------------------------------------

                if nombre in self.chats_procesados:

                    self._log(
                        f"[SKIP] Chat ya procesado: {nombre}"
                    )

                    continue

                # ------------------------------------------------
                # Si agotó sus reintentos, también se ignora.
                #
                # Esto evita un ciclo infinito.
                # ------------------------------------------------

                if nombre in self.chats_error:

                    self._log(
                        f"[SKIP] Chat con error definitivo: "
                        f"{nombre}"
                    )

                    continue

                # ------------------------------------------------
                # IMPORTANTE:
                #
                # La fila pertenece a la pantalla actual.
                #
                # La usamos inmediatamente y nunca la
                # guardamos para después de navegar.
                # ------------------------------------------------

                self._log("")
                self._log(
                    "=" * 60
                )

                self._log(
                    f"[NUEVO CHAT] {nombre}"
                )

                self._log(
                    "[INFO] Abriendo la fila detectada "
                    "directamente."
                )

                resultado = (
                    self.procesar_chat_con_reintentos(
                        chat=nombre,
                        secuencia=secuencia,
                        fila_inicial=fila,
                        usar_cola=False,
                        trabajo=None
                    )
                )

                se_proceso_chat = True

                # ------------------------------------------------
                # ÉXITO
                # ------------------------------------------------

                if resultado:

                    self.chats_procesados.add(
                        nombre
                    )

                    self._log(
                        f"[OK] Chat agregado a "
                        f"chats_procesados: {nombre}"
                    )

                # ------------------------------------------------
                # ERROR DEFINITIVO
                # ------------------------------------------------

                else:

                    self.chats_error.add(
                        nombre
                    )

                    self._log(
                        f"[ERROR] Chat agregado a "
                        f"chats_error: {nombre}"
                    )

                # ------------------------------------------------
                # IMPORTANTE:
                #
                # Después de procesar un chat, WhatsApp puede
                # haberlo movido al inicio de la lista.
                #
                # Por eso NO seguimos utilizando las filas de
                # chats_visibles.
                #
                # Salimos y volvemos a adquirir todas las filas.
                # ------------------------------------------------

                break

            # =================================================
            # DETENCIÓN
            # =================================================

            if self.detencion_solicitada():

                self._log(
                    "[INFO] Recorrido dinámico detenido."
                )

                break

            # =================================================
            # SI PROCESAMOS UN CHAT, VOLVEMOS A ESCANEAR
            # =================================================

            if se_proceso_chat:

                firma_anterior = None
                scroll_sin_avance = 0

                if self.detener_evento.wait(
                    timeout=1
                ):

                    break

                continue

            # =================================================
            # TODOS LOS VISIBLES YA FUERON PROCESADOS
            # =================================================

            firma_actual = tuple(
                item["nombre"]
                for item in chats_visibles
            )

            self._log("")
            self._log(
                "[INFO] No quedan chats nuevos "
                "en la vista actual."
            )

            # =================================================
            # SCROLL
            # =================================================

            if firma_anterior == firma_actual:

                scroll_sin_avance += 1

            else:

                scroll_sin_avance = 0

            if scroll_sin_avance >= MAX_SCROLL_SIN_AVANCE:

                self._log(
                    "[INFO] El scroll ya no produce cambios "
                    "en la lista."
                )

                self._log(
                    "[INFO] Se considera alcanzado el final "
                    "del recorrido."
                )

                break

            firma_anterior = firma_actual

            if not self.hacer_scroll_lista():

                self._log(
                    "[ERROR] No fue posible continuar "
                    "el recorrido mediante scroll."
                )

                break

        # ====================================================
        # RESULTADO
        # ====================================================

        self._log("")
        self._log("=" * 60)
        self._log("RECORRIDO DINÁMICO FINALIZADO")
        self._log("=" * 60)

        self._log(
            f"Chats completados: "
            f"{len(self.chats_procesados)}"
        )

        self._log(
            f"Chats con error: "
            f"{len(self.chats_error)}"
        )

        if self.chats_procesados:

            self._log(
                "[OK] Chats procesados correctamente:"
            )

            for chat in self.chats_procesados:

                self._log(
                    f"  - {chat}"
                )

        if self.chats_error:

            self._log(
                "[ERROR] Chats con error definitivo:"
            )

            for chat in self.chats_error:

                self._log(
                    f"  - {chat}"
                )

        return (
            not self.detencion_solicitada()
            and len(self.chats_error) == 0
        )

    # ========================================================
    # EJECUTAR WORKER
    # ========================================================

    def ejecutar(self):

        if self.detencion_solicitada():

            self._log(
                "[INFO] Worker cancelado antes de comenzar."
            )

            self.resultado = False

            return False

        # ----------------------------------------------------
        # CONECTAR
        # ----------------------------------------------------

        if not self.activo:

            if not self.conectar():

                self.resultado = False

                return False

        # ====================================================
        # REINICIAR WHATSAPP
        # ====================================================

        self._log("")
        self._log("=" * 60)
        self._log("PREPARANDO WHATSAPP")
        self._log("=" * 60)

        if self.detencion_solicitada():

            self._log(
                "[INFO] Preparación de WhatsApp "
                "cancelada por solicitud de detención."
            )

            self.resultado = False

            return False

        self._log(
            "[INFO] Reiniciando WhatsApp..."
        )

        if not reiniciar_whatsapp(
            self.sesion
        ):

            self._log(
                "[ERROR] No se pudo reiniciar WhatsApp."
            )

            self.resultado = False

            return False

        self._log(
            "[OK] WhatsApp preparado correctamente."
        )

        # ----------------------------------------------------
        # COMPROBAR DETENCIÓN
        # ----------------------------------------------------

        if self.detencion_solicitada():

            self._log(
                "[INFO] Ejecución cancelada "
                "después de preparar WhatsApp."
            )

            self.resultado = False

            return False
        
        # ====================================================
        # MODO PRUEBA TODOS
        # ====================================================

        if self.modo_prueba_todos:

            self.resultado = (
                self.procesar_todos_prueba()
            )

            return self.resultado

        # ====================================================
        # MODO TODOS
        # ====================================================

        if self.modo_todos:

            self._log("")
            self._log("=" * 60)
            self._log("MODO 'TODOS'")
            self._log("=" * 60)

            self.resultado = (
                self.procesar_todos()
            )

            return self.resultado

        # ====================================================
        # MODO COLA TRADICIONAL
        # ====================================================

        self._log("")
        self._log("=" * 60)
        self._log("INICIANDO COLA DEL WORKER")
        self._log("=" * 60)

        self._log(
            f"Chats pendientes: "
            f"{self.cola.cantidad_pendientes()}"
        )

        # ====================================================
        # PROCESAR COLA
        # ====================================================

        while self.cola.hay_pendientes():

            if self.detencion_solicitada():

                self._log(
                    "[INFO] Detención solicitada. "
                    "No se procesarán más chats."
                )

                break

            self.procesar_siguiente()

            if self.detencion_solicitada():

                self._log(
                    "[INFO] Detención solicitada "
                    "después del chat actual."
                )

                break

            if self.cola.hay_pendientes():

                self._log(
                    "Esperando antes del siguiente chat..."
                )

                if self.detener_evento.wait(
                    timeout=2
                ):

                    self._log(
                        "[INFO] Espera interrumpida "
                        "por solicitud de detención."
                    )

                    break

        # ====================================================
        # FINALIZACIÓN DE COLA
        # ====================================================

        self._log("")
        self._log("=" * 60)
        self._log("COLA DEL WORKER FINALIZADA")
        self._log("=" * 60)

        self.cola.mostrar_estado()

        if self.detencion_solicitada():

            self.resultado = False

        else:

            self.resultado = (
                self.cola.cantidad_errores() == 0
                and self.cola.cantidad_pendientes() == 0
            )

        return self.resultado

    # ========================================================
    # INICIAR WORKER EN UN HILO
    # ========================================================

    def iniciar_hilo(self):

        if self.thread is not None:

            if self.thread.is_alive():

                self._log(
                    "[AVISO] El Worker ya está ejecutándose."
                )

                return False

        self.detener_evento.clear()

        self.resultado = False

        self._log("")
        self._log("=" * 60)
        self._log("INICIANDO HILO DEL WORKER")
        self._log("=" * 60)

        self.thread = threading.Thread(
            target=self.ejecutar,
            name=f"Worker-{self.device_id}",
            daemon=True
        )

        self.thread.start()

        self._log(
            f"[OK] Hilo iniciado: "
            f"{self.thread.name}"
        )

        return True

    # ========================================================
    # ESPERAR AL WORKER
    # ========================================================

    def esperar(
        self,
        timeout=None
    ):

        if self.thread is None:

            self._log(
                "[AVISO] El Worker no tiene "
                "un hilo iniciado."
            )

            return True

        self._log(
            "[INFO] Esperando finalización del Worker..."
        )

        self.thread.join(
            timeout=timeout
        )

        if self.thread.is_alive():

            self._log(
                "[AVISO] El Worker todavía "
                "está ejecutándose."
            )

            return False

        self._log(
            "[OK] Hilo del Worker finalizado."
        )

        return True

    # ========================================================
    # ESTADO DEL HILO
    # ========================================================

    def esta_ejecutando(self):

        if self.thread is None:

            return False

        return self.thread.is_alive()

    # ========================================================
    # CERRAR
    # ========================================================

    def cerrar(
        self,
        timeout=5
    ):

        self._log("")
        self._log(
            "Cerrando sesión Appium..."
        )

        self.detener_evento.set()

        cierre_completado = threading.Event()

        def cerrar_sesion():

            try:

                self.sesion.cerrar()

            except Exception as e:

                self._log(
                    f"[AVISO] Error cerrando sesión: {e}"
                )

            finally:

                cierre_completado.set()

        hilo_cierre = threading.Thread(
            target=cerrar_sesion,
            name=f"Close-{self.device_id}",
            daemon=True
        )

        hilo_cierre.start()

        if not cierre_completado.wait(
            timeout=timeout
        ):

            self._log(
                "[AVISO] La sesión Appium no respondió "
                "dentro del tiempo de cierre."
            )

            self._log(
                "[INFO] Se continuará con el cierre "
                "del Worker."
            )

        else:

            self._log(
                "[OK] Sesión Appium cerrada."
            )

        self.activo = False

        self._log(
            "[OK] Worker cerrado."
        )


# ============================================================
# CREAR WORKERS DESDE DISPOSITIVOS ADB
# ============================================================

def crear_workers(
    trabajos_por_dispositivo=None,
    reporte=None,
    alias_por_dispositivo=None
):

    if trabajos_por_dispositivo is None:

        trabajos_por_dispositivo = {}

    if alias_por_dispositivo is None:

        alias_por_dispositivo = {}

    dispositivos = listar_dispositivos()

    if not dispositivos:

        raise RuntimeError(
            "No se encontró ningún dispositivo Android "
            "disponible mediante ADB."
        )

    workers = []

    print()
    print("=" * 60)
    print("CREANDO WORKERS")
    print("=" * 60)

    print(
        f"Dispositivos detectados: "
        f"{len(dispositivos)}"
    )

    if reporte is not None:

        print(
            "[OK] Reporte de ejecución habilitado."
        )

    else:

        print(
            "[INFO] Reporte de ejecución no habilitado."
        )

    print()

    for indice, device_id in enumerate(
        dispositivos
    ):

        system_port = (
            SYSTEM_PORT_BASE + indice
        )

        trabajos = trabajos_por_dispositivo.get(
            device_id,
            []
        )

        alias_dispositivo = (
            alias_por_dispositivo.get(
                device_id
            )
        )

        worker = Worker(
            device_id=device_id,
            system_port=system_port,
            trabajos=trabajos,
            reporte=reporte,
            alias_dispositivo=alias_dispositivo
        )

        workers.append(
            worker
        )

        print(
            f"[WORKER {indice + 1}]"
        )

        print(
            f"  Dispositivo : {device_id}"
        )

        print(
            f"  System Port : {system_port}"
        )

        if alias_dispositivo:

            print(
                f"  Alias       : {alias_dispositivo}"
            )

        print(
            f"  Chats       : {len(trabajos)}"
        )

        print()

    print("=" * 60)

    return workers