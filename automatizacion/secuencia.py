# ============================================================
# SECUENCIA DE PROCESAMIENTO DE UN CHAT
# ============================================================

from whatsapp.chats import (
    abrir_fila_chat,
    volver_a_lista_chats,
    esta_en_lista_chats,
)

from whatsapp.mensajes import enviar_texto
from whatsapp.imagenes import enviar_imagen
from whatsapp.videos import enviar_video
from whatsapp.audios import enviar_audio


# ============================================================
# LOG
# ============================================================

def _log(
    sesion,
    mensaje
):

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
# RESULTADOS
# ============================================================

def _resultado_exito(
    acciones_completadas
):

    return {
        "exito": True,
        "etapa": "completada",
        "accion_fallida": None,
        "acciones_completadas": acciones_completadas
    }


def _resultado_error_preparacion(
    acciones_completadas=0
):

    return {
        "exito": False,
        "etapa": "preparacion",
        "accion_fallida": None,
        "acciones_completadas": acciones_completadas
    }


def _resultado_error_accion(
    accion_fallida,
    acciones_completadas
):

    return {
        "exito": False,
        "etapa": "accion",
        "accion_fallida": accion_fallida,
        "acciones_completadas": acciones_completadas
    }


def _resultado_error_volver_lista(
    acciones_completadas
):

    return {
        "exito": False,
        "etapa": "volver_lista",
        "accion_fallida": None,
        "acciones_completadas": acciones_completadas
    }


# ============================================================
# RECUPERAR LISTA DE CHATS
# ============================================================

def recuperar_lista_chats(
    sesion
):

    _log(
        sesion,
        ""
    )

    _log(
        sesion,
        "=" * 60
    )

    _log(
        sesion,
        "RECUPERANDO LISTA DE CHATS"
    )

    _log(
        sesion,
        "=" * 60
    )

    # --------------------------------------------------------
    # Ya estamos en la lista
    # --------------------------------------------------------

    if esta_en_lista_chats(
        sesion
    ):

        _log(
            sesion,
            "[OK] Ya estamos en la lista principal."
        )

        return True

    # --------------------------------------------------------
    # Intentar volver
    # --------------------------------------------------------

    _log(
        sesion,
        "[INFO] Intentando volver a la lista..."
    )

    if volver_a_lista_chats(
        sesion
    ):

        _log(
            sesion,
            "[OK] Lista de chats recuperada."
        )

        return True

    _log(
        sesion,
        "[ERROR] No se pudo recuperar la lista de chats."
    )

    return False


# ============================================================
# EJECUTAR UNA ACCIÓN
# ============================================================

def ejecutar_accion(
    sesion,
    accion,
    numero
):

    # --------------------------------------------------------
    # Validar estructura
    # --------------------------------------------------------

    if not isinstance(
        accion,
        dict
    ):

        _log(
            sesion,
            "[ERROR] La acción no tiene formato válido."
        )

        return False

    tipo = accion.get(
        "tipo"
    )

    if not tipo:

        _log(
            sesion,
            "[ERROR] La acción no tiene definido el tipo."
        )

        return False

    tipo = (
        str(tipo)
        .strip()
        .lower()
    )

    # --------------------------------------------------------
    # Encabezado
    # --------------------------------------------------------

    _log(
        sesion,
        ""
    )

    _log(
        sesion,
        "=" * 60
    )

    _log(
        sesion,
        f"[ACCIÓN {numero}] Tipo: {tipo}"
    )

    _log(
        sesion,
        "=" * 60
    )

    # ========================================================
    # TEXTO
    # ========================================================

    if tipo == "texto":

        texto = accion.get(
            "texto"
        )

        if not texto:

            _log(
                sesion,
                "[ERROR] La acción de texto no contiene contenido."
            )

            return False

        _log(
            sesion,
            "[INFO] Enviando texto..."
        )

        resultado = enviar_texto(
            sesion,
            texto
        )

        if resultado:

            _log(
                sesion,
                "[OK] Texto enviado."
            )

            return True

        _log(
            sesion,
            "[ERROR] No se pudo enviar el texto."
        )

        return False

    # ========================================================
    # IMAGEN
    # ========================================================

    if tipo == "imagen":

        ruta = accion.get(
            "archivo"
        )

        if not ruta:

            _log(
                sesion,
                "[ERROR] La acción de imagen no contiene archivo."
            )

            return False

        caption = accion.get(
            "caption"
        )

        _log(
            sesion,
            f"[INFO] Enviando imagen: {ruta}"
        )

        resultado = enviar_imagen(
            sesion,
            ruta,
            caption=caption
        )

        if resultado:

            _log(
                sesion,
                "[OK] Imagen enviada."
            )

            return True

        _log(
            sesion,
            "[ERROR] No se pudo enviar la imagen."
        )

        return False

    # ========================================================
    # VIDEO
    # ========================================================

    elif tipo == "video":

        ruta = accion.get(
            "archivo"
        )

        caption = accion.get(
            "caption"
        )

        if not ruta:

            _log(
                sesion,
                "[ERROR] Acción de video sin archivo."
            )

            return False

        _log(
            sesion,
            f"[INFO] Enviando video: {ruta}"
        )

        resultado = enviar_video(
            sesion,
            ruta,
            caption=caption
        )

        if resultado:

            _log(
                sesion,
                "[OK] Video enviado."
            )

            return True

        _log(
            sesion,
            "[ERROR] No se pudo enviar el video."
        )

        return False

    # ========================================================
    # AUDIO
    # ========================================================

    if tipo == "audio":

        ruta = accion.get(
            "archivo"
        )

        if not ruta:

            _log(
                sesion,
                "[ERROR] La acción de audio no contiene archivo."
            )

            return False

        _log(
            sesion,
            f"[INFO] Enviando audio: {ruta}"
        )

        # ----------------------------------------------------
        # Enviar audio
        # ----------------------------------------------------

        resultado = enviar_audio(
            sesion,
            ruta
        )

        if resultado:

            _log(
                sesion,
                "[OK] Audio enviado."
            )

            return True

        _log(
            sesion,
            "[ERROR] No se pudo enviar el audio."
        )

        return False

    # ========================================================
    # TIPO DESCONOCIDO
    # ========================================================

    _log(
        sesion,
        f"[ERROR] Tipo de acción desconocido: {tipo}"
    )

    return False


# ============================================================
# EJECUTAR SECUENCIA
# ============================================================

def ejecutar_secuencia(
    sesion,
    secuencia,
    nombre_chat=None,
    reporte=None,
    alias_dispositivo=None,
    inicio_accion=1
):

    # --------------------------------------------------------
    # Validar secuencia
    # --------------------------------------------------------

    if not isinstance(
        secuencia,
        list
    ):

        _log(
            sesion,
            "[ERROR] La secuencia debe ser una lista."
        )

        return _resultado_error_preparacion()

    if not secuencia:

        _log(
            sesion,
            "[ERROR] La secuencia está vacía."
        )

        return _resultado_error_preparacion()

    # --------------------------------------------------------
    # Validar acción inicial
    # --------------------------------------------------------

    try:

        inicio_accion = int(
            inicio_accion
        )

    except (TypeError, ValueError):

        _log(
            sesion,
            "[AVISO] inicio_accion no es válido. "
            "Se utilizará 1."
        )

        inicio_accion = 1

    if inicio_accion < 1:

        inicio_accion = 1

    total = len(
        secuencia
    )

    if inicio_accion > total:

        _log(
            sesion,
            "[ERROR] La acción inicial está fuera "
            "del rango de la secuencia."
        )

        return _resultado_error_preparacion()

    # --------------------------------------------------------
    # Determinar acciones ya completadas
    # --------------------------------------------------------

    acciones_completadas = inicio_accion - 1

    # --------------------------------------------------------
    # Encabezado
    # --------------------------------------------------------

    _log(
        sesion,
        ""
    )

    _log(
        sesion,
        "=" * 60
    )

    _log(
        sesion,
        f"INICIANDO SECUENCIA DE {total} ACCIONES"
    )

    if inicio_accion > 1:

        _log(
            sesion,
            f"[INFO] Reanudando desde la acción "
            f"{inicio_accion}."
        )

        _log(
            sesion,
            f"[INFO] Acciones ya completadas: "
            f"{acciones_completadas}."
        )

    _log(
        sesion,
        "=" * 60
    )

    # ========================================================
    # PROCESAR ACCIONES
    # ========================================================

    for indice, accion in enumerate(
        secuencia,
        1
    ):

        # ----------------------------------------------------
        # Saltar acciones ya completadas
        # ----------------------------------------------------

        if indice < inicio_accion:

            _log(
                sesion,
                f"[INFO] Acción {indice} ya completada "
                f"anteriormente. Se omite."
            )

            continue

        _log(
            sesion,
            ""
        )

        _log(
            sesion,
            f"PROCESANDO ACCIÓN {indice}/{total}"
        )

        # ----------------------------------------------------
        # Ejecutar acción
        # ----------------------------------------------------

        resultado = ejecutar_accion(
            sesion,
            accion,
            indice
        )

        # ----------------------------------------------------
        # Acción fallida
        # ----------------------------------------------------

        if not resultado:

            _log(
                sesion,
                ""
            )

            _log(
                sesion,
                f"[ERROR] Falló la acción "
                f"{indice}/{total}."
            )

            _log(
                sesion,
                f"[ERROR] Acciones completadas antes "
                f"del fallo: {indice - 1}."
            )

            _log(
                sesion,
                f"[REINTENTO] El próximo intento debe "
                f"reanudar desde la acción {indice}."
            )

            _log(
                sesion,
                "[ERROR] La secuencia se detendrá."
            )

            return _resultado_error_accion(
                accion_fallida=indice,
                acciones_completadas=indice - 1
            )

        # ----------------------------------------------------
        # Acción exitosa
        # ----------------------------------------------------

        acciones_completadas = indice

        _log(
            sesion,
            "[OK] Acción completada correctamente."
        )

        _log(
            sesion,
            f"[PROGRESO] {acciones_completadas}/{total} "
            f"acciones completadas."
        )

        # ----------------------------------------------------
        # Obtener tipo para el reporte
        # ----------------------------------------------------

        tipo = accion.get(
            "tipo"
        )

        if tipo:

            tipo = (
                str(tipo)
                .strip()
                .lower()
            )

        # ----------------------------------------------------
        # Registrar en reporte
        # ----------------------------------------------------

        if reporte is not None:

            _log(
                sesion,
                "[REPORTE] Capturando pantalla..."
            )

            try:

                registrado = reporte.registrar_accion(
                    sesion=sesion,
                    dispositivo=sesion.device_id,
                    chat=nombre_chat,
                    numero_accion=indice,
                    tipo=tipo,
                    alias=alias_dispositivo
                )

                if registrado:

                    _log(
                        sesion,
                        "[OK] Acción registrada en el reporte."
                    )

                else:

                    _log(
                        sesion,
                        "[AVISO] La acción se completó, "
                        "pero no pudo registrarse en el reporte."
                    )

            except Exception as e:

                _log(
                    sesion,
                    f"[AVISO] Error generando reporte: {e}"
                )

        # ----------------------------------------------------
        # Separador antes de la siguiente acción
        # ----------------------------------------------------

        if indice < total:

            _log(
                sesion,
                ""
            )

            _log(
                sesion,
                "[INFO] Continuando con la siguiente acción..."
            )

    # ========================================================
    # TODAS LAS ACCIONES COMPLETADAS
    # ========================================================

    _log(
        sesion,
        ""
    )

    _log(
        sesion,
        "=" * 60
    )

    _log(
        sesion,
        "[OK] TODAS LAS ACCIONES FUERON COMPLETADAS."
    )

    _log(
        sesion,
        f"[OK] Progreso final: {acciones_completadas}/{total}."
    )

    _log(
        sesion,
        "=" * 60
    )

    return _resultado_exito(
        acciones_completadas=acciones_completadas
    )

# ============================================================
# PROCESAR CHAT
# ============================================================

def procesar_chat(
    sesion,
    nombre,
    secuencia,
    fila=None,
    reporte=None,
    alias_dispositivo=None,
    inicio_accion=1
):

    _log(
        sesion,
        ""
    )

    _log(
        sesion,
        "=" * 60
    )

    _log(
        sesion,
        f"INICIANDO SECUENCIA: {nombre}"
    )

    _log(
        sesion,
        "=" * 60
    )

    # ========================================================
    # PASO 1 - ASEGURAR LISTA
    # ========================================================

    _log(
        sesion,
        ""
    )

    _log(
        sesion,
        "[PASO 1] Verificando lista de chats..."
    )

    if not recuperar_lista_chats(
        sesion
    ):

        _log(
            sesion,
            "[ERROR] No se pudo iniciar la secuencia."
        )

        return _resultado_error_preparacion(
            acciones_completadas=0
        )

    # ========================================================
    # PASO 2 - ABRIR FILA DETECTADA
    # ========================================================

    _log(
        sesion,
        ""
    )

    _log(
        sesion,
        "[PASO 2] Abriendo chat detectado..."
    )

    # --------------------------------------------------------
    # La fila debe haber sido obtenida directamente de la
    # lista principal mediante obtener_filas_chats_visibles().
    #
    # No se realiza búsqueda por nombre.
    # --------------------------------------------------------

    if fila is None:

        _log(
            sesion,
            "[ERROR] No se recibió una fila de chat."
        )

        _log(
            sesion,
            "[ERROR] No se abrirá el chat mediante búsqueda."
        )

        return _resultado_error_preparacion(
            acciones_completadas=0
        )

    if not abrir_fila_chat(
        sesion,
        fila,
        nombre
    ):

        _log(
            sesion,
            "[ERROR] Falló la apertura directa del chat."
        )

        _log(
            sesion,
            "[RECUPERACIÓN] Intentando regresar a la lista..."
        )

        recuperar_lista_chats(
            sesion
        )

        return _resultado_error_preparacion(
            acciones_completadas=0
        )

    _log(
        sesion,
        ""
    )

    _log(
        sesion,
        "[OK] Chat abierto correctamente."
    )

    # ========================================================
    # PASO 3 - EJECUTAR SECUENCIA
    # ========================================================

    _log(
        sesion,
        ""
    )

    _log(
        sesion,
        "[PASO 3] Ejecutando acciones..."
    )

    resultado_secuencia = ejecutar_secuencia(
        sesion,
        secuencia,
        nombre_chat=nombre,
        reporte=reporte,
        alias_dispositivo=alias_dispositivo,
        inicio_accion=inicio_accion
    )

    # --------------------------------------------------------
    # Secuencia fallida
    # --------------------------------------------------------

    if not resultado_secuencia.get(
        "exito",
        False
    ):

        _log(
            sesion,
            ""
        )

        _log(
            sesion,
            "[ERROR] La secuencia falló."
        )

        accion_fallida = resultado_secuencia.get(
            "accion_fallida"
        )

        etapa = resultado_secuencia.get(
            "etapa"
        )

        acciones_completadas = resultado_secuencia.get(
            "acciones_completadas",
            0
        )

        if etapa == "accion":

            _log(
                sesion,
                f"[ERROR] Etapa del fallo: {etapa}."
            )

            _log(
                sesion,
                f"[ERROR] Acción que falló: "
                f"{accion_fallida}."
            )

            _log(
                sesion,
                f"[ERROR] Acciones completadas: "
                f"{acciones_completadas}."
            )

            _log(
                sesion,
                f"[REINTENTO] Se debe reanudar desde "
                f"la acción {accion_fallida}."
            )

        else:

            _log(
                sesion,
                f"[ERROR] Etapa del fallo: {etapa}."
            )

        _log(
            sesion,
            "[RECUPERACIÓN] Intentando volver a la lista..."
        )

        recuperar_lista_chats(
            sesion
        )

        return resultado_secuencia

    # ========================================================
    # PASO 4 - VOLVER A LISTA
    # ========================================================

    _log(
        sesion,
        ""
    )

    _log(
        sesion,
        "[PASO 4] Volviendo a lista de chats..."
    )

    if not volver_a_lista_chats(
        sesion
    ):

        _log(
            sesion,
            "[ERROR] No se pudo volver a la lista."
        )

        # ----------------------------------------------------
        # Intentar recuperar la lista
        # ----------------------------------------------------

        if recuperar_lista_chats(
            sesion
        ):

            _log(
                sesion,
                "[OK] Lista recuperada después del error."
            )

            _log(
                sesion,
                "[OK] Todas las acciones ya estaban "
                "completadas."
            )

            _log(
                sesion,
                "[INFO] No se repetirá ninguna acción."
            )

            # ------------------------------------------------
            # Las acciones ya fueron enviadas.
            #
            # El Worker puede considerar este chat como
            # completado.
            # ------------------------------------------------

            return _resultado_exito(
                acciones_completadas=len(secuencia)
            )

        else:

            _log(
                sesion,
                "[ERROR] No fue posible recuperar la lista."
            )

            _log(
                sesion,
                "[INFO] Todas las acciones ya fueron completadas."
            )

            _log(
                sesion,
                "[INFO] No se debe repetir ninguna acción."
            )

            return _resultado_error_volver_lista(
                acciones_completadas=len(secuencia)
            )

    # ========================================================
    # FIN
    # ========================================================

    _log(
        sesion,
        ""
    )

    _log(
        sesion,
        "=" * 60
    )

    _log(
        sesion,
        f"[OK] SECUENCIA COMPLETADA: {nombre}"
    )

    _log(
        sesion,
        f"[OK] Acciones completadas: "
        f"{len(secuencia)}/{len(secuencia)}."
    )

    _log(
        sesion,
        "=" * 60
    )

    return _resultado_exito(
        acciones_completadas=len(secuencia)
    )