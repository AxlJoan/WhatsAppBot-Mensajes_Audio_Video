# ============================================================
# GENERADOR DE REPORTES DE EJECUCIÓN
# ============================================================

import os
import re
import sys
import time
import threading
from datetime import datetime

from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

from PIL import Image


# ============================================================
# RUTA BASE DEL PROGRAMA
# ============================================================

def obtener_directorio_base():
    """
    Devuelve la carpeta donde se encuentra el programa.

    En desarrollo:
        carpeta del proyecto

    En EXE:
        carpeta donde se encuentra el .exe
    """

    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)

    return os.path.dirname(os.path.abspath(__file__))


# ============================================================
# LIMPIEZA DE NOMBRES
# ============================================================

def limpiar_nombre(nombre):
    """
    Limpia un nombre para poder utilizarlo como archivo o carpeta.
    """

    if nombre is None:
        return "Sin_nombre"

    nombre = str(nombre).strip()

    if not nombre:
        return "Sin_nombre"

    # Caracteres no permitidos en Windows
    nombre = re.sub(r'[<>:"/\\|?*]', "_", nombre)

    # Evitar nombres problemáticos
    nombre = nombre.rstrip(". ")

    if not nombre:
        return "Sin_nombre"

    return nombre


# ============================================================
# REPORTE DE EJECUCIÓN
# ============================================================

class ReporteEjecucion:

    def __init__(self):
        """
        Crea un nuevo reporte para una ejecución.

        Estructura:

        reportes/
        └── ejecucion_YYYY-MM-DD_HH-MM-SS/
            ├── Reporte_General.docx
            └── capturas/
        """

        self.lock = threading.Lock()

        self.directorio_base = obtener_directorio_base()

        self.directorio_reportes = os.path.join(
            self.directorio_base,
            "reportes"
        )

        # Timestamp de la ejecución
        self.timestamp = datetime.now().strftime(
            "%Y-%m-%d_%H-%M-%S"
        )

        self.nombre_ejecucion = f"ejecucion_{self.timestamp}"

        self.directorio_ejecucion = os.path.join(
            self.directorio_reportes,
            self.nombre_ejecucion
        )

        self.directorio_capturas = os.path.join(
            self.directorio_ejecucion,
            "capturas"
        )

        self.archivo_word = os.path.join(
            self.directorio_ejecucion,
            "Reporte_General.docx"
        )

        # ----------------------------------------------------
        # CONFIGURACIÓN DE CAPTURAS
        # ----------------------------------------------------

        # Tiempo que se espera después de confirmar la acción
        # antes de tomar la captura.
        #
        # Esto permite que WhatsApp termine de actualizar
        # visualmente la interfaz.
        self.espera_estabilizacion = 0.8

        # Dimensiones máximas de la captura dentro de Word.
        #
        # El ancho máximo evita que la imagen se salga
        # horizontalmente.
        #
        # El alto máximo evita que una captura vertical
        # ocupe más espacio del disponible en la página.
        self.ancho_maximo_captura = 5.8
        self.alto_maximo_captura = 7.8

        # Crear carpetas
        os.makedirs(
            self.directorio_capturas,
            exist_ok=True
        )

        # Crear documento Word
        self.documento = Document()

        self._configurar_documento()

        self._crear_encabezado()

        self._guardar_documento()

    # ========================================================
    # CONFIGURACIÓN WORD
    # ========================================================

    def _configurar_documento(self):

        estilos = self.documento.styles

        estilo_normal = estilos["Normal"]

        estilo_normal.font.name = "Arial"
        estilo_normal.font.size = Pt(10)

    # ========================================================
    # ENCABEZADO
    # ========================================================

    def _crear_encabezado(self):

        titulo = self.documento.add_paragraph()

        titulo.alignment = WD_ALIGN_PARAGRAPH.CENTER

        run = titulo.add_run(
            "Reporte General de WhatsApp Automation"
        )

        run.bold = True
        run.font.size = Pt(18)

        self.documento.add_paragraph()

        info = self.documento.add_paragraph()

        info.add_run(
            "Fecha de ejecución: "
        ).bold = True

        info.add_run(
            datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        )

        self.documento.add_paragraph()

    # ========================================================
    # OBTENER CARPETA DEL DISPOSITIVO
    # ========================================================

    def _obtener_carpeta_dispositivo(self, dispositivo):

        nombre = limpiar_nombre(dispositivo)

        carpeta = os.path.join(
            self.directorio_capturas,
            nombre
        )

        os.makedirs(
            carpeta,
            exist_ok=True
        )

        return carpeta

    # ========================================================
    # OBTENER NOMBRE DE CAPTURA
    # ========================================================

    def _obtener_nombre_captura(
        self,
        numero_accion,
        tipo,
        chat,
        numero_mensaje=None
    ):
        tipo = limpiar_nombre(tipo).replace(" ", "_")
        chat = limpiar_nombre(chat).replace(" ", "_")

        if tipo.lower() == "texto":
            nombre_accion = (
                f"Mensaje{numero_mensaje}"
                if numero_mensaje is not None
                else f"Mensaje_Accion{numero_accion}"
            )
        elif tipo.lower() == "imagen":
            nombre_accion = (
                f"Imagen{numero_mensaje}"
                if numero_mensaje is not None
                else f"Imagen_Accion{numero_accion}"
            )
        elif tipo.lower() == "video":
            nombre_accion = (
                f"Video{numero_mensaje}"
                if numero_mensaje is not None
                else f"Video_Accion{numero_accion}"
            )
        elif tipo.lower() == "audio":
            nombre_accion = (
                f"Audio{numero_mensaje}"
                if numero_mensaje is not None
                else f"Audio_Accion{numero_accion}"
            )
        else:
            nombre_accion = f"{tipo}_Accion{numero_accion}"

        return (
            f"{numero_accion:03d}_"
            f"{nombre_accion}_"
            f"{chat[:60]}.png"
        )

    # ========================================================
    # OBTENER DIMENSIONES DE LA CAPTURA
    # ========================================================

    def _obtener_dimensiones_captura(
        self,
        ruta
    ):
        """
        Calcula las dimensiones que tendrá la captura dentro
        del documento Word.

        Mantiene la relación de aspecto original.

        Devuelve:

            ancho_en_pulgadas,
            alto_en_pulgadas
        """

        try:

            with Image.open(ruta) as imagen:

                ancho_original, alto_original = (
                    imagen.size
                )

            if ancho_original <= 0 or alto_original <= 0:
                return (
                    self.ancho_maximo_captura,
                    self.alto_maximo_captura
                )

            ancho = float(
                self.ancho_maximo_captura
            )

            alto = (
                alto_original
                * ancho
                / ancho_original
            )

            # ------------------------------------------------
            # Si supera el alto máximo, reducir ambos
            # ------------------------------------------------

            if alto > self.alto_maximo_captura:

                alto = float(
                    self.alto_maximo_captura
                )

                ancho = (
                    ancho_original
                    * alto
                    / alto_original
                )

            return ancho, alto

        except Exception as e:

            print(
                "[REPORTE] No se pudieron obtener las "
                f"dimensiones de la captura: {e}"
            )

            return (
                self.ancho_maximo_captura,
                self.alto_maximo_captura
            )

    # ========================================================
    # CAPTURAR PANTALLA
    # ========================================================

    def capturar_pantalla(
        self,
        sesion,
        dispositivo,
        numero_accion,
        tipo,
        chat,
        numero_mensaje=None
    ):
        """
        Captura la pantalla actual del dispositivo.

        Se espera un breve periodo de estabilización antes
        de tomar la captura para evitar capturar la interfaz
        durante una transición de WhatsApp.

        La función debe ser llamada por el Worker después
        de haber confirmado que la acción fue enviada
        correctamente.
        """

        try:

            # ------------------------------------------------
            # ESPERAR A QUE LA INTERFAZ SE ESTABILICE
            # ------------------------------------------------

            if self.espera_estabilizacion > 0:

                time.sleep(
                    self.espera_estabilizacion
                )

            # ------------------------------------------------
            # CARPETA
            # ------------------------------------------------

            carpeta = self._obtener_carpeta_dispositivo(
                dispositivo
            )

            # ------------------------------------------------
            # NOMBRE
            # ------------------------------------------------

            nombre_archivo = self._obtener_nombre_captura(
                numero_accion,
                tipo,
                chat,
                numero_mensaje
            )

            ruta = os.path.join(
                carpeta,
                nombre_archivo
            )

            # ------------------------------------------------
            # DRIVER
            # ------------------------------------------------

            driver = getattr(
                sesion,
                "driver",
                None
            )

            if driver is None:

                print(
                    "[REPORTE] No existe driver para "
                    "capturar pantalla."
                )

                return None

            # ------------------------------------------------
            # CAPTURA
            # ------------------------------------------------

            resultado = driver.save_screenshot(
                ruta
            )

            if not resultado:

                print(
                    "[REPORTE] No se pudo guardar "
                    "la captura."
                )

                return None

            # ------------------------------------------------
            # VALIDAR ARCHIVO
            # ------------------------------------------------

            if not os.path.isfile(ruta):

                print(
                    "[REPORTE] La captura fue reportada "
                    "como exitosa pero el archivo no existe."
                )

                return None

            if os.path.getsize(ruta) <= 0:

                print(
                    "[REPORTE] La captura generada está vacía."
                )

                return None

            print(
                f"[REPORTE] Captura guardada: {ruta}"
            )

            return ruta

        except Exception as e:

            print(
                f"[REPORTE] Error capturando pantalla: {e}"
            )

            return None

    # ========================================================
    # TEXTO DE LA ACCIÓN
    # ========================================================

    def _texto_accion(
        self,
        tipo,
        chat
    ):

        tipo = str(tipo).strip().lower()

        if tipo == "texto":
            return f'Mensaje enviado a "{chat}"'

        if tipo == "imagen":
            return f'Imagen enviada a "{chat}"'

        if tipo == "video":
            return f'Video enviado a "{chat}"'

        if tipo == "audio":
            return f'Audio enviado a "{chat}"'

        return f'Acción "{tipo}" ejecutada en "{chat}"'

    # ========================================================
    # REGISTRAR ACCIÓN
    # ========================================================

    def registrar_accion(
        self,
        sesion,
        dispositivo,
        chat,
        numero_accion,
        tipo,
        alias=None
    ):

        # ----------------------------------------------------
        # CAPTURA
        # ----------------------------------------------------

        ruta_captura = self.capturar_pantalla(
            sesion=sesion,
            dispositivo=dispositivo,
            numero_accion=numero_accion,
            tipo=tipo,
            chat=chat
        )

        if not ruta_captura:

            print(
                "[REPORTE] No se pudo generar la captura."
            )

            return False

        # ----------------------------------------------------
        # INSERTAR ÚNICAMENTE LA IMAGEN
        # ----------------------------------------------------

        with self.lock:

            try:

                parrafo = self.documento.add_paragraph()

                parrafo.alignment = (
                    WD_ALIGN_PARAGRAPH.CENTER
                )

                ancho, alto = (
                    self._obtener_dimensiones_captura(
                        ruta_captura
                    )
                )

                parrafo.add_run().add_picture(
                    ruta_captura,
                    width=Inches(ancho),
                    height=Inches(alto)
                )

                # Una captura por página
                parrafo.paragraph_format.page_break_before = (
                    self.documento.paragraphs.__len__() > 1
                )

                if not self._guardar_documento():

                    return False

                print(
                    f"[REPORTE] Captura agregada: {ruta_captura}"
                )

                return True

            except Exception as e:

                print(
                    f"[REPORTE] Error agregando captura: {e}"
                )

                return False

    # ========================================================
    # GUARDAR DOCUMENTO
    # ========================================================

    def _guardar_documento(self):

        try:

            self.documento.save(
                self.archivo_word
            )

            return True

        except Exception as e:

            print(
                f"[REPORTE][ERROR] No se pudo guardar el Word: {e}"
            )

            return False

    # ========================================================
    # FINALIZAR REPORTE
    # ========================================================

    def finalizar(self):

        with self.lock:

            try:

                self._guardar_documento()

                print()
                print("=" * 60)
                print("REPORTE FINALIZADO")
                print("=" * 60)

                print(
                    f"Word: {self.archivo_word}"
                )

                print(
                    f"Capturas: {self.directorio_capturas}"
                )

                print("=" * 60)

                return True

            except Exception as e:

                print(
                    f"[REPORTE] Error finalizando reporte: {e}"
                )

                return False