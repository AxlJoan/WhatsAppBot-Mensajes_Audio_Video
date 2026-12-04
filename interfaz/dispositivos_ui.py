# ============================================================
# INTERFAZ PRINCIPAL
# ============================================================
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import threading
import os
import sys
import json
import traceback
from dispositivos import listar_dispositivos
from appium_manager import AppiumManager
from reportes import ReporteEjecucion
from automatizacion.workers import Worker
from whatsapp.chats import (
    obtener_todos_los_chats,
    cargar_grupos_dispositivo
)
from interfaz.logs_ui import LogsUI
from interfaz.secuencia_ui import SecuenciaUI
from registro import registrar, registrar_excepcion

SYSTEM_PORT_BASE = 8200
class DispositivosUI:

    def __init__(self):
        self.root = tk.Tk()
        self.root.title(
            "WhatsApp Bot"
        )
        self.root.geometry(
            "1100x700"
        )
        self.root.minsize(
            900,
            600
        )
        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.cerrar
        )

        # ====================================================
        # ESTADO
        # ====================================================

        self.appium = None
        self.workers = []
        self.hilo_ejecucion = None
        self.ejecutando = False
        self.detener_solicitado = False

        # ====================================================
        # NOMBRES PERSONALIZADOS
        # ====================================================

        self.nombres_dispositivos = {}
        self.archivo_nombres = self.obtener_ruta_nombres()
        self.cargar_nombres_dispositivos()

        # ====================================================
        # CHECKBOXES DE DISPOSITIVOS
        # ====================================================

        self.dispositivos_vars = {}
        self.dispositivos_widgets = {}

        # ====================================================
        # TITULO
        # ====================================================

        titulo = ttk.Label(
            self.root,
            text="WHATSAPP BOT",
            font=(
                "Segoe UI",
                18,
                "bold"
            )
        )

        titulo.pack(
            pady=(15, 5)
        )

        # ====================================================
        # CONTENIDO
        # ====================================================

        contenido = ttk.Frame(
            self.root
        )

        contenido.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

        # ====================================================
        # PANEL SUPERIOR
        # ====================================================

        panel_superior = ttk.Frame(
            contenido
        )

        panel_superior.pack(
            fill="both",
            expand=True
        )

        # ====================================================
        # DISPOSITIVOS
        # ====================================================

        self.frame_dispositivos = ttk.LabelFrame(
            panel_superior,
            text="DISPOSITIVOS"
        )

        self.frame_dispositivos.pack(
            side="left",
            fill="y",
            padx=(0, 10)
        )

        # ----------------------------------------------------
        # CONTADOR
        # ----------------------------------------------------

        self.etiqueta_seleccion = ttk.Label(
            self.frame_dispositivos,
            text="0 de 0 seleccionados"
        )

        self.etiqueta_seleccion.pack(
            fill="x",
            padx=10,
            pady=(10, 5)
        )

        # ----------------------------------------------------
        # CONTENEDOR CON SCROLL
        # ----------------------------------------------------

        self.frame_lista = ttk.Frame(
            self.frame_dispositivos
        )

        self.frame_lista.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=5
        )

        self.canvas_dispositivos = tk.Canvas(
            self.frame_lista,
            width=320,
            highlightthickness=0
        )

        self.scrollbar_dispositivos = ttk.Scrollbar(
            self.frame_lista,
            orient="vertical",
            command=self.canvas_dispositivos.yview
        )

        self.canvas_dispositivos.configure(
            yscrollcommand=self.scrollbar_dispositivos.set
        )

        self.canvas_dispositivos.pack(
            side="left",
            fill="both",
            expand=True
        )

        self.scrollbar_dispositivos.pack(
            side="right",
            fill="y"
        )

        self.frame_checkboxes = ttk.Frame(
            self.canvas_dispositivos
        )

        self.canvas_window = (
            self.canvas_dispositivos.create_window(
                (0, 0),
                window=self.frame_checkboxes,
                anchor="nw"
            )
        )

        self.frame_checkboxes.bind(
            "<Configure>",
            self.actualizar_scroll
        )

        self.canvas_dispositivos.bind(
            "<Configure>",
            self.ajustar_ancho_canvas
        )

        # ----------------------------------------------------
        # BOTONES DE DISPOSITIVOS
        # ----------------------------------------------------

        frame_botones_dispositivos = ttk.Frame(
            self.frame_dispositivos
        )

        frame_botones_dispositivos.pack(
            fill="x",
            padx=10,
            pady=(5, 10)
        )

        ttk.Button(
            frame_botones_dispositivos,
            text="Seleccionar todos",
            command=self.seleccionar_todos
        ).pack(
            side="left",
            fill="x",
            expand=True
        )

        ttk.Button(
            frame_botones_dispositivos,
            text="Deseleccionar todos",
            command=self.deseleccionar_todos
        ).pack(
            side="left",
            fill="x",
            expand=True,
            padx=(5, 0)
        )

        ttk.Button(
            frame_botones_dispositivos,
            text="Actualizar",
            command=self.actualizar_dispositivos
        ).pack(
            side="left",
            fill="x",
            expand=True,
            padx=(5, 0)
        )

        ttk.Button(
            frame_botones_dispositivos,
            text="Reescanear grupos",
            command=self.reescanear_grupos
        ).pack(
            side="left",
            fill="x",
            expand=True,
            padx=(5, 0)
        )

        # ====================================================
        # SECUENCIA
        # ====================================================

        self.frame_secuencia = ttk.Frame(
            panel_superior
        )

        self.frame_secuencia.pack(
            side="left",
            fill="both",
            expand=True
        )

        self.secuencia_ui = SecuenciaUI(
            self.frame_secuencia
        )

        # ====================================================
        # LOGS
        # ====================================================

        self.logs_ui = LogsUI(
            contenido
        )

        # ====================================================
        # CONTROL
        # ====================================================

        frame_control = ttk.Frame(
            self.root
        )

        frame_control.pack(
            fill="x",
            padx=10,
            pady=(0, 10)
        )

        self.boton_ejecutar = ttk.Button(
            frame_control,
            text="Ejecutar",
            command=self.ejecutar
        )

        self.boton_ejecutar.pack(
            side="left"
        )

        self.boton_detener = ttk.Button(
            frame_control,
            text="Detener",
            command=self.detener,
            state="disabled"
        )

        self.boton_detener.pack(
            side="left",
            padx=10
        )

        self.estado = tk.StringVar(
            value="Listo"
        )

        ttk.Label(
            frame_control,
            textvariable=self.estado
        ).pack(
            side="right"
        )

        # ====================================================
        # DETECTAR DISPOSITIVOS
        # ====================================================

        self.actualizar_dispositivos()

    # ========================================================
    # RUTA DEL ARCHIVO DE NOMBRES
    # ========================================================

    def obtener_ruta_nombres(self):

        if getattr(
            sys,
            "frozen",
            False
        ):

            carpeta = os.path.dirname(
                sys.executable
            )

        else:

            carpeta = os.path.dirname(
                os.path.dirname(
                    os.path.abspath(__file__)
                )
            )

        return os.path.join(
            carpeta,
            "nombres_dispositivos.json"
        )

    # ========================================================
    # CARGAR NOMBRES
    # ========================================================

    def cargar_nombres_dispositivos(self):

        if not os.path.exists(
            self.archivo_nombres
        ):

            self.nombres_dispositivos = {}

            return

        try:

            with open(
                self.archivo_nombres,
                "r",
                encoding="utf-8"
            ) as archivo:

                datos = json.load(
                    archivo
                )

            if isinstance(
                datos,
                dict
            ):

                self.nombres_dispositivos = datos

            else:

                self.nombres_dispositivos = {}

        except Exception as e:

            self.nombres_dispositivos = {}

            print(
                f"[AVISO] No se pudieron cargar "
                f"los nombres de dispositivos: {e}"
            )

    # ========================================================
    # GUARDAR NOMBRES
    # ========================================================

    def guardar_nombres_dispositivos(self):

        try:

            with open(
                self.archivo_nombres,
                "w",
                encoding="utf-8"
            ) as archivo:

                json.dump(
                    self.nombres_dispositivos,
                    archivo,
                    ensure_ascii=False,
                    indent=4
                )

        except Exception as e:

            self.log(
                f"[AVISO] No se pudieron guardar "
                f"los nombres personalizados: {e}"
            )

    # ========================================================
    # OBTENER NOMBRE VISUAL
    # ========================================================

    def obtener_nombre_visual(
        self,
        dispositivo
    ):

        nombre = self.nombres_dispositivos.get(
            dispositivo
        )

        if nombre:

            return nombre

        return dispositivo

    # ========================================================
    # ACTUALIZAR SCROLL
    # ========================================================

    def actualizar_scroll(
        self,
        event=None
    ):

        self.canvas_dispositivos.configure(
            scrollregion=self.canvas_dispositivos.bbox(
                "all"
            )
        )

    # ========================================================
    # AJUSTAR ANCHO DEL CANVAS
    # ========================================================

    def ajustar_ancho_canvas(
        self,
        event
    ):

        self.canvas_dispositivos.itemconfigure(
            self.canvas_window,
            width=event.width
        )

    # ========================================================
    # ACTUALIZAR CONTADOR
    # ========================================================

    def actualizar_contador(self):

        total = len(
            self.dispositivos_vars
        )

        seleccionados = sum(
            1
            for variable in self.dispositivos_vars.values()
            if variable.get()
        )

        self.etiqueta_seleccion.config(
            text=(
                f"{seleccionados} de "
                f"{total} seleccionados"
            )
        )

    # ========================================================
    # CAMBIO DE CHECKBOX
    # ========================================================

    def dispositivo_cambiado(self):

        self.actualizar_contador()

    # ========================================================
    # RENOMBRAR DISPOSITIVO
    # ========================================================

    def renombrar_dispositivo(
        self,
        dispositivo
    ):

        nombre_actual = self.nombres_dispositivos.get(
            dispositivo,
            dispositivo
        )

        nuevo_nombre = simpledialog.askstring(
            "Renombrar dispositivo",
            (
                "Escribe el nombre que quieres "
                "mostrar para este dispositivo.\n\n"
                f"ID ADB:\n{dispositivo}"
            ),
            initialvalue=nombre_actual,
            parent=self.root
        )

        if nuevo_nombre is None:

            return

        nuevo_nombre = nuevo_nombre.strip()

        if not nuevo_nombre:

            # Si se deja vacío, eliminamos
            # el nombre personalizado y
            # mostramos nuevamente el ID.
            if dispositivo in self.nombres_dispositivos:

                del self.nombres_dispositivos[
                    dispositivo
                ]

                self.guardar_nombres_dispositivos()

                self.actualizar_dispositivos()

            return

        self.nombres_dispositivos[
            dispositivo
        ] = nuevo_nombre

        self.guardar_nombres_dispositivos()

        # Actualizamos solamente el texto
        # del checkbox correspondiente.
        widget = self.dispositivos_widgets.get(
            dispositivo
        )

        if widget is not None:

            widget.config(
                text=nuevo_nombre
            )

        self.log(
            f"[OK] Nombre actualizado: "
            f"{dispositivo} -> {nuevo_nombre}"
        )

    # ========================================================
    # CLICK DERECHO SOBRE DISPOSITIVO
    # ========================================================

    def mostrar_menu_dispositivo(
        self,
        event,
        dispositivo
    ):

        menu = tk.Menu(
            self.root,
            tearoff=0
        )

        menu.add_command(
            label="Renombrar dispositivo",
            command=lambda: self.renombrar_dispositivo(
                dispositivo
            )
        )

        menu.add_separator()

        menu.add_command(
            label="Mostrar ID ADB",
            command=lambda: messagebox.showinfo(
                "ID del dispositivo",
                dispositivo,
                parent=self.root
            )
        )

        try:

            menu.tk_popup(
                event.x_root,
                event.y_root
            )

        finally:

            menu.grab_release()

    # ========================================================
    # CREAR CHECKBOX DE DISPOSITIVO
    # ========================================================

    def crear_checkbox_dispositivo(
        self,
        dispositivo,
        seleccionado=False
    ):

        variable = tk.BooleanVar(
            value=seleccionado
        )

        nombre_visual = self.obtener_nombre_visual(
            dispositivo
        )

        checkbox = ttk.Checkbutton(
            self.frame_checkboxes,
            text=nombre_visual,
            variable=variable,
            command=self.dispositivo_cambiado
        )

        checkbox.pack(
            fill="x",
            padx=5,
            pady=3
        )

        # ----------------------------------------------------
        # CLICK DERECHO
        # ----------------------------------------------------

        checkbox.bind(
            "<Button-3>",
            lambda event, d=dispositivo:
                self.mostrar_menu_dispositivo(
                    event,
                    d
                )
        )

        # ----------------------------------------------------
        # TOOLTIP SIMPLE CON EL ID REAL
        # ----------------------------------------------------
        #
        # Dejamos el ID disponible mediante click derecho,
        # pero también podemos usar el texto del widget
        # para mostrar el nombre visual.
        #
        self.dispositivos_vars[
            dispositivo
        ] = variable

        self.dispositivos_widgets[
            dispositivo
        ] = checkbox

    # ========================================================
    # LOG
    # ========================================================

    def log(
        self,
        mensaje
    ):

        print(mensaje)

        try:

            self.root.after(
                0,
                lambda: self.logs_ui.escribir(
                    mensaje
                )
            )

        except Exception:

            pass

    # ========================================================
    # ACTUALIZAR ESTADO
    # ========================================================

    def actualizar_estado(
        self,
        texto
    ):

        try:

            self.root.after(
                0,
                lambda: self.estado.set(
                    texto
                )
            )

        except Exception:

            pass

    # ========================================================
    # ACTUALIZAR DISPOSITIVOS
    # ========================================================

    def actualizar_dispositivos(self):

        if (
            self.ejecutando
            and not self.detener_solicitado
        ):

            self.log(
                "[AVISO] No se pueden actualizar "
                "los dispositivos mientras existe "
                "un trabajo en ejecución."
            )

            return

        # ----------------------------------------------------
        # GUARDAR SELECCIONES ACTUALES
        # ----------------------------------------------------

        selecciones_actuales = {
            dispositivo
            for dispositivo, variable
            in self.dispositivos_vars.items()
            if variable.get()
        }

        # ----------------------------------------------------
        # LIMPIAR CHECKBOXES
        # ----------------------------------------------------

        for widget in (
            self.frame_checkboxes.winfo_children()
        ):

            widget.destroy()

        self.dispositivos_vars.clear()
        self.dispositivos_widgets.clear()

        # ----------------------------------------------------
        # DETECTAR DISPOSITIVOS
        # ----------------------------------------------------

        try:

            dispositivos = listar_dispositivos()

        except Exception as e:

            self.log(
                f"[ERROR] No se pudieron obtener "
                f"los dispositivos: {e}"
            )

            ttk.Label(
                self.frame_checkboxes,
                text="Error detectando dispositivos"
            ).pack(
                padx=5,
                pady=10
            )

            self.actualizar_contador()

            return

        # ----------------------------------------------------
        # SIN DISPOSITIVOS
        # ----------------------------------------------------

        if not dispositivos:

            ttk.Label(
                self.frame_checkboxes,
                text="No hay dispositivos"
            ).pack(
                padx=5,
                pady=10
            )

            self.actualizar_contador()

            self.log(
                "[INFO] No hay dispositivos ADB."
            )

            return

        # ----------------------------------------------------
        # CREAR CHECKBOXES
        # ----------------------------------------------------

        for dispositivo in dispositivos:

            seleccionado = (
                dispositivo
                in selecciones_actuales
            )

            self.crear_checkbox_dispositivo(
                dispositivo,
                seleccionado
            )

        # ----------------------------------------------------
        # ACTUALIZAR
        # ----------------------------------------------------

        self.actualizar_contador()
        self.actualizar_scroll()

        self.log(
            f"[OK] Dispositivos detectados: "
            f"{len(dispositivos)}"
        )

    # ========================================================
    # SELECCIONAR TODOS
    # ========================================================

    def seleccionar_todos(self):

        cantidad = len(
            self.dispositivos_vars
        )

        if cantidad == 0:

            return

        for variable in (
            self.dispositivos_vars.values()
        ):

            variable.set(True)

        self.actualizar_contador()

        self.log(
            f"[OK] Seleccionados "
            f"{cantidad} dispositivo(s)."
        )

    # ========================================================
    # DESELECCIONAR TODOS
    # ========================================================

    def deseleccionar_todos(self):

        cantidad = len(
            self.dispositivos_vars
        )

        if cantidad == 0:

            return

        for variable in (
            self.dispositivos_vars.values()
        ):

            variable.set(False)

        self.actualizar_contador()

        self.log(
            "[OK] Todos los dispositivos "
            "han sido deseleccionados."
        )

    # ========================================================
    # OBTENER DISPOSITIVOS SELECCIONADOS
    # ========================================================

    def obtener_dispositivos(self):

        dispositivos = []

        for dispositivo, variable in (
            self.dispositivos_vars.items()
        ):

            if variable.get():

                # IMPORTANTE:
                #
                # Aquí devolvemos el ID REAL.
                #
                # Nunca devolvemos el nombre visual.
                #
                dispositivos.append(
                    dispositivo
                )

        return dispositivos

    # ========================================================
    # REESCANEAR GRUPOS
    # ========================================================

    def reescanear_grupos(self):

        if self.ejecutando:

            self.log(
                "[AVISO] Ya existe un trabajo "
                "ejecutándose."
            )

            return

        dispositivos = self.obtener_dispositivos()

        if not dispositivos:

            messagebox.showwarning(
                "Dispositivos",
                "Debes seleccionar al menos "
                "un dispositivo.",
                parent=self.root
            )

            return

        self.detener_solicitado = False
        self.ejecutando = True
        self.workers = []

        self.log("")
        self.log("=" * 60)
        self.log("REESCANEO DE GRUPOS")
        self.log("=" * 60)

        self.log(
            f"Dispositivos seleccionados: "
            f"{len(dispositivos)}"
        )

        for indice, dispositivo in enumerate(
            dispositivos,
            1
        ):

            system_port = (
                SYSTEM_PORT_BASE + indice - 1
            )

            nombre_visual = (
                self.obtener_nombre_visual(
                    dispositivo
                )
            )

            self.log(
                f"  [{indice}] "
                f"{nombre_visual} "
                f"({dispositivo}) "
                f"-> systemPort {system_port}"
            )

        self.log("=" * 60)

        self.boton_ejecutar.config(
            state="disabled"
        )

        self.boton_detener.config(
            state="normal"
        )

        self.estado.set(
            "Reescaneando grupos..."
        )

        self.hilo_ejecucion = threading.Thread(
            target=self._ejecutar_reescaneo_grupos,
            args=(
                dispositivos,
            ),
            daemon=True
        )

        self.hilo_ejecucion.start()

    # ========================================================
    # EJECUTAR REESCANEO DE GRUPOS
    # ========================================================

    def _ejecutar_reescaneo_grupos(
        self,
        dispositivos
    ):

        appium = None
        workers = []

        try:

            # ====================================================
            # INICIAR APPIUM
            # ====================================================

            self.actualizar_estado(
                "Iniciando Appium..."
            )

            self.log(
                "[INFO] Comprobando servidor Appium..."
            )

            appium = AppiumManager()
            self.appium = appium

            if self.detener_solicitado:

                return

            if not appium.iniciar():

                self.log(
                    "[ERROR] No se pudo iniciar Appium."
                )

                self.actualizar_estado(
                    "Error Appium"
                )

                return

            self.log(
                "[OK] Appium disponible."
            )

            # ====================================================
            # CREAR WORKERS
            # ====================================================

            self.actualizar_estado(
                "Creando sesiones..."
            )

            self.log("")
            self.log("=" * 60)
            self.log("CREANDO WORKERS PARA REESCANEO")
            self.log("=" * 60)

            for indice, dispositivo in enumerate(
                dispositivos
            ):

                if self.detener_solicitado:

                    self.log(
                        "[INFO] Reescaneo cancelado."
                    )

                    return

                system_port = (
                    SYSTEM_PORT_BASE + indice
                )

                alias_dispositivo = (
                    self.obtener_nombre_visual(
                        dispositivo
                    )
                )

                self.log(
                    f"[INFO] Creando Worker para "
                    f"{dispositivo}"
                )

                self.log(
                    f"[INFO] systemPort: "
                    f"{system_port}"
                )

                worker = Worker(
                    dispositivo,
                    system_port,
                    [],
                    reporte=None,
                    alias_dispositivo=alias_dispositivo
                )

                worker.sesion.logger = self.log

                workers.append(
                    worker
                )

            self.workers = workers

            self.log(
                f"[OK] {len(workers)} Worker(s) creados."
            )

            self.log("=" * 60)

            # ====================================================
            # CONECTAR EN PARALELO
            # ====================================================

            self.actualizar_estado(
                "Conectando dispositivos..."
            )

            self.log("")
            self.log("=" * 60)
            self.log("CONECTANDO DISPOSITIVOS EN PARALELO")
            self.log("=" * 60)

            resultados_conexion = {}
            hilos_conexion = []

            for indice, worker in enumerate(
                workers,
                1
            ):

                if self.detener_solicitado:

                    self.log(
                        "[INFO] Conexión cancelada."
                    )

                    return

                hilo = threading.Thread(
                    target=self._conectar_worker,
                    args=(
                        worker,
                        indice,
                        resultados_conexion
                    ),
                    name=(
                        f"RescanConnect-"
                        f"{worker.device_id}"
                    ),
                    daemon=True
                )

                hilos_conexion.append(
                    hilo
                )

            for hilo in hilos_conexion:

                hilo.start()

            for hilo in hilos_conexion:

                hilo.join()

            # ====================================================
            # FILTRAR WORKERS CONECTADOS
            # ====================================================

            workers_conectados = []

            for worker in workers:

                conectado = (
                    resultados_conexion.get(
                        worker.device_id,
                        False
                    )
                    and
                    worker.sesion.conectado
                )

                if conectado:

                    workers_conectados.append(
                        worker
                    )

                else:

                    self.log(
                        f"[AVISO] Se omitirá el dispositivo "
                        f"{worker.device_id}."
                    )

                    try:

                        worker.cerrar(
                            timeout=5
                        )

                    except Exception as e:

                        self.log(
                            f"[AVISO] No se pudo cerrar "
                            f"Worker {worker.device_id}: "
                            f"{e}"
                        )

            workers = workers_conectados
            self.workers = workers

            if not workers:

                self.log(
                    "[ERROR] Ningún dispositivo "
                    "pudo conectarse."
                )

                self.actualizar_estado(
                    "Error de conexión"
                )

                return

            self.log("")
            self.log(
                f"[OK] Dispositivos conectados: "
                f"{len(workers)}"
            )

            self.log("=" * 60)

            # ====================================================
            # REESCANEAR EN PARALELO
            # ====================================================

            self.actualizar_estado(
                "Escaneando grupos..."
            )

            self.log("")
            self.log("=" * 60)
            self.log("ESCANEANDO GRUPOS EN PARALELO")
            self.log("=" * 60)

            self.log(
                f"[INFO] Iniciando escaneo simultáneo "
                f"de {len(workers)} dispositivo(s)..."
            )

            resultados_escaneo = {}
            hilos_escaneo = []

            for worker in workers:

                if self.detener_solicitado:

                    self.log(
                        "[INFO] Escaneo cancelado."
                    )

                    return

                hilo = threading.Thread(
                    target=self._reescanear_worker,
                    args=(
                        worker,
                        resultados_escaneo
                    ),
                    name=(
                        f"Rescan-"
                        f"{worker.device_id}"
                    ),
                    daemon=True
                )

                hilos_escaneo.append(
                    hilo
                )

            # ----------------------------------------------------
            # Iniciar TODOS los escaneos
            # ----------------------------------------------------

            for hilo in hilos_escaneo:

                hilo.start()

            # ----------------------------------------------------
            # Esperar a que TODOS terminen
            # ----------------------------------------------------

            for hilo in hilos_escaneo:

                hilo.join()

            # ====================================================
            # RESULTADOS
            # ====================================================

            exitosos = 0
            errores = 0

            self.log("")
            self.log("=" * 60)
            self.log("RESULTADO DEL REESCANEO")
            self.log("=" * 60)

            for worker in workers:

                resultado = resultados_escaneo.get(
                    worker.device_id,
                    False
                )

                nombre_visual = (
                    self.obtener_nombre_visual(
                        worker.device_id
                    )
                )

                if resultado:

                    exitosos += 1

                    self.log(
                        f"[OK] {nombre_visual} "
                        f"({worker.device_id})"
                    )

                else:

                    errores += 1

                    self.log(
                        f"[ERROR] {nombre_visual} "
                        f"({worker.device_id})"
                    )

            self.log("")
            self.log(
                f"[OK] Escaneos exitosos: "
                f"{exitosos}"
            )

            self.log(
                f"[ERROR] Escaneos con error: "
                f"{errores}"
            )

            self.log("=" * 60)

            if self.detener_solicitado:

                self.actualizar_estado(
                    "Detenido"
                )

            elif errores == 0:

                self.actualizar_estado(
                    "Reescaneo completado"
                )

                self.log(
                    "[OK] Reescaneo de grupos "
                    "completado."
                )

            elif exitosos > 0:

                self.actualizar_estado(
                    "Reescaneo parcial"
                )

                self.log(
                    "[AVISO] El reescaneo terminó "
                    "con algunos errores."
                )

            else:

                self.actualizar_estado(
                    "Error"
                )

                self.log(
                    "[ERROR] Ningún dispositivo "
                    "pudo completar el reescaneo."
                )

        except Exception as e:

            self.log(
                f"[ERROR] Excepción durante "
                f"el reescaneo: {e}"
            )

            self.actualizar_estado(
                "Error"
            )

        finally:

            # ====================================================
            # CERRAR WORKERS
            # ====================================================

            for worker in workers:

                try:

                    worker.cerrar(
                        timeout=5
                    )

                    self.log(
                        f"[OK] DeviceSession cerrada: "
                        f"{worker.device_id}"
                    )

                except Exception as e:

                    self.log(
                        f"[AVISO] Error cerrando "
                        f"Worker {worker.device_id}: "
                        f"{e}"
                    )

            # ====================================================
            # CERRAR APPIUM
            # ====================================================

            if appium is not None:

                try:

                    appium.cerrar()

                    self.log(
                        "[OK] Appium cerrado."
                    )

                except Exception as e:

                    self.log(
                        f"[AVISO] Error cerrando "
                        f"Appium: {e}"
                    )

            # ====================================================
            # LIMPIAR REFERENCIAS
            # ====================================================

            self.workers = []
            self.appium = None

            try:

                self.root.after(
                    0,
                    self._finalizar_ejecucion
                )

            except Exception:

                pass

    # ========================================================
    # REESCANEAR UN WORKER
    # ========================================================

    def _reescanear_worker(
        self,
        worker,
        resultados
    ):

        device_id = worker.device_id

        nombre_visual = (
            self.obtener_nombre_visual(
                device_id
            )
        )

        try:

            if self.detener_solicitado:

                resultados[
                    device_id
                ] = False

                return

            self.log("")
            self.log(
                f"[INFO] Iniciando escaneo de grupos: "
                f"{nombre_visual} "
                f"({device_id})"
            )

            self.log(
                f"[INFO] systemPort: "
                f"{worker.system_port}"
            )

            self.log(
                f"[INFO] Escaneando lista completa "
                f"de chats..."
            )

            chats = obtener_todos_los_chats(
                worker.sesion,
                device_id=device_id
            )

            if chats is None:

                self.log(
                    f"[ERROR] El escaneo de "
                    f"{device_id} no devolvió una lista."
                )

                resultados[
                    device_id
                ] = False

                return

            if not chats:

                self.log(
                    f"[AVISO] {device_id}: "
                    f"el escaneo terminó con "
                    f"0 chats."
                )

                # obtener_todos_los_chats ya guarda
                # la lista cuando recibe device_id.
                resultados[
                    device_id
                ] = True

                return

            self.log(
                f"[OK] {device_id}: "
                f"{len(chats)} chat(s) encontrados."
            )

            self.log(
                f"[OK] Lista guardada en "
                f"grupos\\{device_id}.json"
            )

            resultados[
                device_id
            ] = True

        except Exception as e:

            resultados[
                device_id
            ] = False

            self.log(
                f"[ERROR] Error escaneando "
                f"{device_id}: {e}"
            )

    # ========================================================
    # EJECUTAR
    # ========================================================

    def ejecutar(self):

        if self.ejecutando:

            self.log(
                "[AVISO] Ya existe un trabajo "
                "ejecutándose."
            )

            return

        trabajo = (
            self.secuencia_ui.obtener_trabajo()
        )

        destino = trabajo.get(
            "chat"
        )

        secuencia = trabajo.get(
            "secuencia",
            []
        )

        if not secuencia:

            messagebox.showwarning(
                "Secuencia",
                "Debes agregar al menos "
                "una acción.",
                parent=self.root
            )

            return

        dispositivos = (
            self.obtener_dispositivos()
        )

        if not dispositivos:

            messagebox.showwarning(
                "Dispositivos",
                "Debes seleccionar al menos "
                "un dispositivo.",
                parent=self.root
            )

            return

        self.detener_solicitado = False
        self.ejecutando = True
        self.workers = []

        self.log("")
        self.log("=" * 60)
        self.log("TRABAJO PREPARADO")
        self.log("=" * 60)
        self.log(
            f"Dispositivos seleccionados: "
            f"{len(dispositivos)}"
        )

        for indice, dispositivo in enumerate(
            dispositivos,
            1
        ):

            system_port = (
                SYSTEM_PORT_BASE + indice - 1
            )

            nombre_visual = (
                self.obtener_nombre_visual(
                    dispositivo
                )
            )

            self.log(
                f"  [{indice}] "
                f"{nombre_visual} "
                f"({dispositivo}) "
                f"-> systemPort {system_port}"
            )

        self.log(f"Destino: {destino}")
        self.log(
            f"Acciones configuradas: "
            f"{len(secuencia)}"
        )

        for indice, accion in enumerate(
            secuencia,
            1
        ):

            tipo = accion.get(
                "tipo",
                "desconocido"
            )

            self.log(
                f"  [{indice}] {tipo}"
            )

        self.log("=" * 60)

        self.boton_ejecutar.config(
            state="disabled"
        )

        self.boton_detener.config(
            state="normal"
        )

        self.estado.set(
            "Iniciando..."
        )

        self.hilo_ejecucion = threading.Thread(
            target=self._ejecutar_trabajo,
            args=(
                dispositivos,
                trabajo
            ),
            daemon=True
        )

        self.hilo_ejecucion.start()

    # ========================================================
    # EJECUTAR TRABAJO
    # ========================================================

    def _ejecutar_trabajo(
        self,
        dispositivos,
        trabajo
    ):

        appium = None
        workers = []
        reporte = None

        try:

            destino = trabajo.get(
                "chat"
            )

            secuencia = trabajo.get(
                "secuencia",
                []
            )

            self.actualizar_estado(
                "Iniciando Appium..."
            )

            self.log(
                "[INFO] Comprobando servidor Appium..."
            )

            appium = AppiumManager()
            self.appium = appium

            if self.detener_solicitado:

                return

            if not appium.iniciar():

                self.log(
                    "[ERROR] No se pudo iniciar Appium."
                )

                self.actualizar_estado(
                    "Error Appium"
                )

                return

            self.log(
                "[OK] Appium disponible."
            )

            # ====================================================
            # CREAR REPORTE DE EJECUCIÓN
            # ====================================================

            try:

                reporte = ReporteEjecucion()

                self.log(
                    f"[OK] Reporte creado: "
                    f"{reporte.archivo_word}"
                )

            except Exception as e:

                self.log(
                    f"[AVISO] No se pudo crear el reporte: {e}"
                )

                reporte = None

            # ====================================================
            # CREAR WORKERS
            # ====================================================

            self.actualizar_estado(
                "Creando sesiones..."
            )

            self.log("")
            self.log("=" * 60)
            self.log("CREANDO WORKERS")
            self.log("=" * 60)

            for indice, dispositivo in enumerate(
                dispositivos
            ):

                if self.detener_solicitado:

                    self.log(
                        "[INFO] Creación de Workers "
                        "cancelada."
                    )

                    return

                system_port = (
                    SYSTEM_PORT_BASE + indice
                )

                self.log(
                    f"[INFO] Creando Worker para "
                    f"{dispositivo}"
                )

                self.log(
                    f"[INFO] systemPort: "
                    f"{system_port}"
                )

                alias_dispositivo = self.obtener_nombre_visual(
                    dispositivo
                )

                worker = Worker(
                    dispositivo,
                    system_port,
                    [],
                    reporte=reporte,
                    alias_dispositivo=alias_dispositivo
                )

                worker.sesion.logger = self.log

                workers.append(
                    worker
                )

            self.workers = workers

            self.log(
                f"[OK] {len(workers)} Worker(s) creados."
            )

            self.log("=" * 60)

            # ====================================================
            # CONECTAR WORKERS EN PARALELO
            # ====================================================

            self.actualizar_estado(
                "Conectando dispositivos..."
            )

            self.log("")
            self.log("=" * 60)
            self.log("CONECTANDO DISPOSITIVOS EN PARALELO")
            self.log("=" * 60)

            self.log(
                f"[INFO] Iniciando conexión simultánea "
                f"de {len(workers)} dispositivo(s)..."
            )

            resultados_conexion = {}
            hilos_conexion = []

            # ----------------------------------------------------
            # Crear un hilo de conexión para cada Worker
            # ----------------------------------------------------

            for indice, worker in enumerate(
                workers,
                1
            ):

                if self.detener_solicitado:

                    self.log(
                        "[INFO] Conexión cancelada "
                        "por solicitud de detención."
                    )

                    return

                hilo = threading.Thread(
                    target=self._conectar_worker,
                    args=(
                        worker,
                        indice,
                        resultados_conexion
                    ),
                    name=(
                        f"Connect-{worker.device_id}"
                    ),
                    daemon=True
                )

                hilos_conexion.append(
                    hilo
                )

            # ----------------------------------------------------
            # Iniciar TODOS los hilos
            # ----------------------------------------------------

            for hilo in hilos_conexion:

                hilo.start()

            # ----------------------------------------------------
            # Esperar a que TODOS terminen de conectar
            # ----------------------------------------------------

            for hilo in hilos_conexion:

                hilo.join()

            # ====================================================
            # FILTRAR WORKERS CONECTADOS
            # ====================================================

            workers_conectados = []

            for worker in workers:

                conectado = (
                    resultados_conexion.get(
                        worker.device_id,
                        False
                    )
                    and
                    worker.sesion.conectado
                )

                if conectado:

                    workers_conectados.append(
                        worker
                    )

                else:

                    self.log(
                        f"[AVISO] Se omitirá el dispositivo "
                        f"{worker.device_id}."
                    )

                    try:

                        worker.cerrar(
                            timeout=5
                        )

                    except Exception as e:

                        self.log(
                            f"[AVISO] No se pudo cerrar "
                            f"Worker {worker.device_id}: "
                            f"{e}"
                        )

            self.workers = workers_conectados
            workers = workers_conectados

            if not workers:

                self.log(
                    "[ERROR] Ningún dispositivo "
                    "pudo conectarse."
                )

                self.actualizar_estado(
                    "Error de conexión"
                )

                return

            self.log("")
            self.log(
                f"[OK] Dispositivos conectados: "
                f"{len(workers)}"
            )

            self.log("=" * 60)

            # ====================================================
            # PREPARAR TRABAJOS EN PARALELO
            # ====================================================

            self.actualizar_estado(
                "Preparando chats..."
            )

            self.log("")
            self.log("=" * 60)
            self.log("PREPARANDO TRABAJOS EN PARALELO")
            self.log("=" * 60)

            self.log(
                f"[INFO] Preparando {len(workers)} "
                f"dispositivo(s) simultáneamente..."
            )

            resultados_preparacion = {}
            hilos_preparacion = []

            # ----------------------------------------------------
            # Crear un hilo por Worker
            # ----------------------------------------------------

            for worker in workers:

                if self.detener_solicitado:

                    self.log(
                        "[INFO] Preparación cancelada."
                    )

                    return

                hilo = threading.Thread(
                    target=self._preparar_worker,
                    args=(
                        worker,
                        destino,
                        secuencia,
                        resultados_preparacion
                    ),
                    name=(
                        f"Prepare-{worker.device_id}"
                    ),
                    daemon=True
                )

                hilos_preparacion.append(
                    hilo
                )

            # ----------------------------------------------------
            # Iniciar todos los escaneos
            # ----------------------------------------------------

            for hilo in hilos_preparacion:

                hilo.start()

            # ----------------------------------------------------
            # Esperar a que todos terminen
            # ----------------------------------------------------

            for hilo in hilos_preparacion:

                hilo.join()

            # ====================================================
            # COMPROBAR RESULTADOS
            # ====================================================

            workers_preparados = []

            for worker in workers:

                preparado = resultados_preparacion.get(
                    worker.device_id,
                    False
                )

                if preparado:

                    workers_preparados.append(
                        worker
                    )

                else:

                    self.log(
                        f"[AVISO] Worker {worker.device_id} "
                        f"no pudo preparar su trabajo."
                    )

            workers = workers_preparados
            self.workers = workers

            self.log("")
            self.log(
                f"[OK] Trabajos preparados para "
                f"{len(workers)} dispositivo(s)."
            )

            self.log("=" * 60)

            # ====================================================
            # IDENTIFICAR WORKERS CON TRABAJO
            # ====================================================

            workers_con_trabajo = []

            for worker in workers:

                if worker.modo_prueba_todos:

                    workers_con_trabajo.append(
                        worker
                    )

                    self.log(
                        f"[OK] {worker.device_id}: "
                        "modo PRUEBA TODOS activo."
                    )

                elif worker.modo_todos:

                    workers_con_trabajo.append(
                        worker
                    )

                    self.log(
                        f"[OK] {worker.device_id}: "
                        "modo TODOS los chats activo."
                    )

                else:

                    pendientes = (
                        worker.cola.cantidad_pendientes()
                    )

                    if pendientes > 0:

                        workers_con_trabajo.append(
                            worker
                        )

                        self.log(
                            f"[OK] {worker.device_id}: "
                            f"{pendientes} chat(s) pendientes."
                        )

                    else:

                        self.log(
                            f"[AVISO] {worker.device_id}: "
                            "sin chats pendientes."
                        )

                # En modo TODOS no existe una cola tradicional:
                # el Worker descubre y procesa los chats dinámicamente.
                if worker.modo_todos:

                    workers_con_trabajo.append(
                        worker
                    )

                    self.log(
                        f"[OK] {worker.device_id}: "
                        "modo TODOS los chats activo."
                    )

                    continue

                pendientes = (
                    worker.cola.cantidad_pendientes()
                )

                if pendientes > 0:

                    workers_con_trabajo.append(
                        worker
                    )

                    self.log(
                        f"[OK] {worker.device_id}: "
                        f"{pendientes} chat(s) pendientes."
                    )

                else:

                    self.log(
                        f"[AVISO] {worker.device_id}: "
                        f"sin chats pendientes."
                    )

            if not workers_con_trabajo:

                if not self.detener_solicitado:

                    self.log(
                        "[AVISO] No hay chats pendientes "
                        "para procesar."
                    )

                return

            # ====================================================
            # INICIAR EJECUCIÓN MULTI-DISPOSITIVO
            # ====================================================

            total_dispositivos = len(
                workers_con_trabajo
            )

            self.log("")
            self.log("=" * 60)
            self.log(
                "INICIANDO EJECUCIÓN "
                "MULTI-DISPOSITIVO"
            )
            self.log("=" * 60)

            self.log(
                f"Dispositivos activos: "
                f"{total_dispositivos}"
            )

            for worker in workers_con_trabajo:

                self.log(
                    f"[INFO] {worker.device_id} "
                    f"-> systemPort "
                    f"{worker.system_port}"
                )

            self.log("=" * 60)

            self.actualizar_estado(
                f"Procesando con "
                f"{total_dispositivos} dispositivo(s)..."
            )

            # ----------------------------------------------------
            # Iniciar todos los Workers
            # ----------------------------------------------------

            for worker in workers_con_trabajo:

                if self.detener_solicitado:

                    break

                worker.iniciar_hilo()

            # ----------------------------------------------------
            # Esperar a todos los Workers
            # ----------------------------------------------------

            for worker in workers_con_trabajo:

                if self.detener_solicitado:

                    worker.esperar(
                        timeout=2
                    )

                else:

                    worker.esperar()

            # ====================================================
            # RESULTADO: DETENIDO
            # ====================================================

            if self.detener_solicitado:

                self.log("")
                self.log("=" * 60)
                self.log(
                    "[INFO] PROCESO DETENIDO"
                )
                self.log("=" * 60)

                for worker in workers_con_trabajo:

                    self.log(
                        f"[DISPOSITIVO] "
                        f"{worker.device_id}"
                    )

                    self.log(
                        f"  Completados: "
                        f"{worker.cola.cantidad_completados()}"
                    )

                    self.log(
                        f"  Pendientes cancelados: "
                        f"{worker.cola.cantidad_pendientes()}"
                    )

                    self.log(
                        f"  Errores: "
                        f"{worker.cola.cantidad_errores()}"
                    )

                self.log("=" * 60)

                self.actualizar_estado(
                    "Detenido"
                )

            # ====================================================
            # RESULTADO: COMPLETADO / ERROR
            # ====================================================

            else:

                todos_correctos = all(
                    worker.resultado
                    for worker in workers_con_trabajo
                )

                if todos_correctos:

                    self.log("")
                    self.log("=" * 60)
                    self.log(
                        "[OK] TRABAJO COMPLETADO"
                    )
                    self.log("=" * 60)

                    for worker in workers_con_trabajo:

                        self.log(
                            f"[DISPOSITIVO] "
                            f"{worker.device_id}: "
                            f"{worker.cola.cantidad_completados()} "
                            f"chat(s) procesados."
                        )

                    self.log("=" * 60)

                    self.actualizar_estado(
                        "Completado"
                    )

                else:

                    self.log("")
                    self.log("=" * 60)
                    self.log(
                        "[ERROR] TRABAJO TERMINÓ "
                        "CON ERRORES"
                    )
                    self.log("=" * 60)

                    for worker in workers_con_trabajo:

                        self.log(
                            f"[DISPOSITIVO] "
                            f"{worker.device_id}"
                        )

                        self.log(
                            f"  Completados: "
                            f"{worker.cola.cantidad_completados()}"
                        )

                        self.log(
                            f"  Errores: "
                            f"{worker.cola.cantidad_errores()}"
                        )

                    self.log("=" * 60)

                    self.actualizar_estado(
                        "Error"
                    )

        except Exception as e:

            self.log(
                f"[ERROR] Excepción durante "
                f"la ejecución: {e}"
            )

            self.actualizar_estado(
                "Error"
            )

        finally:

            # ====================================================
            # CERRAR WORKERS
            # ====================================================

            for worker in workers:

                try:

                    worker.cerrar(
                        timeout=5
                    )

                    self.log(
                        f"[OK] DeviceSession cerrada: "
                        f"{worker.device_id}"
                    )

                except Exception as e:

                    self.log(
                        f"[AVISO] Error cerrando "
                        f"Worker {worker.device_id}: "
                        f"{e}"
                    )

            # ====================================================
            # CERRAR APPIUM
            # ====================================================

            if appium is not None:

                try:

                    appium.cerrar()

                    self.log(
                        "[OK] Appium cerrado."
                    )

                except Exception as e:

                    self.log(
                        f"[AVISO] Error cerrando "
                        f"Appium: {e}"
                    )

            # ====================================================
            # FINALIZAR REPORTE
            # ====================================================

            if reporte is not None:

                try:

                    reporte.finalizar()

                    self.log(
                        "[OK] Reporte finalizado."
                    )

                except Exception as e:

                    self.log(
                        f"[AVISO] Error finalizando "
                        f"reporte: {e}"
        )

            # ====================================================
            # LIMPIAR REFERENCIAS
            # ====================================================

            self.workers = []
            self.appium = None

            try:

                self.root.after(
                    0,
                    self._finalizar_ejecucion
                )

            except Exception:

                pass

    # ========================================================
    # PREPARAR TRABAJO DE UN WORKER EN HILO
    # ========================================================

    def _preparar_worker(
        self,
        worker,
        destino,
        secuencia,
        resultados
    ):

        try:

            if self.detener_solicitado:

                resultados[
                    worker.device_id
                ] = False

                return

            if destino == SecuenciaUI.OPCION_TODOS:
                worker.configurar_modo_todos(secuencia)
                self.log(
                    f"[OK] {worker.device_id}: "
                    "modo TODOS configurado correctamente."
                )

            else:

                self._procesar_chat_individual(
                    worker,
                    destino,
                    secuencia
                )

            resultados[
                worker.device_id
            ] = True

        except Exception as e:

            resultados[
                worker.device_id
            ] = False

            self.log(
                f"[ERROR] Error preparando "
                f"Worker {worker.device_id}: {e}"
            )

            registrar(
                f"Error preparando Worker {worker.device_id}",
                "error"
            )

            registrar_excepcion(
                f"Excepción durante la preparación "
                f"del dispositivo {worker.device_id}"
            )
    
    # ========================================================
    # CONECTAR UN WORKER EN HILO
    # ========================================================

    def _conectar_worker(
        self,
        worker,
        indice,
        resultados
    ):

        nombre_visual = (
            self.obtener_nombre_visual(
                worker.device_id
            )
        )

        self.log(
            f"[DISPOSITIVO {indice}] "
            f"{nombre_visual}"
        )

        self.log(
            f"[INFO] ID ADB: "
            f"{worker.device_id}"
        )

        self.log(
            f"[INFO] systemPort: "
            f"{worker.system_port}"
        )

        try:

            resultado = worker.conectar()

            resultados[
                worker.device_id
            ] = resultado

            if resultado:

                self.log(
                    f"[OK] DeviceSession conectada: "
                    f"{worker.device_id}"
                )

            else:

                self.log(
                    f"[ERROR] No se pudo conectar "
                    f"el dispositivo "
                    f"{worker.device_id}."
                )

        except Exception as e:

            resultados[
                worker.device_id
            ] = False

            self.log(
                f"[ERROR] Excepción conectando "
                f"{worker.device_id}: {e}"
            )

    # ========================================================
    # TODOS LOS CHATS
    # ========================================================

    def _procesar_todos_los_chats(
        self,
        worker,
        secuencia
    ):

        if self.detener_solicitado:

            return

        self.actualizar_estado(
            f"Obteniendo chats: "
            f"{worker.device_id}"
        )

        self.log("")
        self.log("=" * 60)

        self.log(
            f"DESTINO: TODOS LOS CHATS "
            f"[{worker.device_id}]"
        )

        self.log("=" * 60)

        self.log(
            "[INFO] WhatsApp está conectado."
        )

        # ====================================================
        # INTENTAR CARGAR LISTA GUARDADA
        # ====================================================

        self.log(
            "[INFO] Buscando lista de chats guardada..."
        )

        chats = cargar_grupos_dispositivo(
            worker.device_id
        )

        # ====================================================
        # SI EXISTE LISTA GUARDADA
        # ====================================================

        if chats is not None:

            self.log(
                f"[OK] Se encontró una lista guardada "
                f"para {worker.device_id}."
            )

            self.log(
                f"[OK] Se cargarán "
                f"{len(chats)} chat(s) guardado(s)."
            )

        # ====================================================
        # SI NO EXISTE -> ESCANEAR
        # ====================================================

        else:

            self.log(
                "[INFO] No existe una lista guardada."
            )

            self.log(
                "[INFO] Obteniendo todos los chats..."
            )

            chats = obtener_todos_los_chats(
                worker.sesion,
                device_id=worker.device_id
            )

            if not chats:

                self.log(
                    f"[ERROR] No se encontraron chats "
                    f"en {worker.device_id}."
                )

                return

            self.log(
                f"[OK] Lista de chats obtenida "
                f"mediante escaneo."
            )

        # ====================================================
        # VALIDAR LISTA
        # ====================================================

        if not chats:

            self.log(
                f"[ERROR] La lista de chats de "
                f"{worker.device_id} está vacía."
            )

            return

        self.log("")
        self.log(
            f"[OK] {worker.device_id}: "
            f"se utilizarán "
            f"{len(chats)} chat(s)."
        )

        # ====================================================
        # PREPARAR COLA
        # ====================================================

        trabajos = []

        for chat in chats:

            if self.detener_solicitado:

                break

            trabajos.append({
                "chat": chat,
                "secuencia": list(secuencia)
            })

        worker.cola.pendientes = trabajos
        worker.cola.procesando.clear()
        worker.cola.completados.clear()
        worker.cola.errores.clear()

        self.log(
            f"[OK] {worker.device_id}: "
            f"cola preparada con "
            f"{len(trabajos)} trabajo(s)."
        )

        self.log("=" * 60)

    # ========================================================
    # CHAT INDIVIDUAL
    # ========================================================

    def _procesar_chat_individual(
        self,
        worker,
        destino,
        secuencia
    ):

        if self.detener_solicitado:

            return

        self.log("")
        self.log("=" * 60)

        self.log(
            f"DESTINO: CHAT INDIVIDUAL "
            f"[{worker.device_id}]"
        )

        self.log("=" * 60)

        self.log(
            f"[INFO] Chat solicitado: "
            f"{destino}"
        )

        trabajo = {
            "chat": destino,
            "secuencia": list(secuencia)
        }

        worker.cola.pendientes = [
            trabajo
        ]

        worker.cola.procesando.clear()
        worker.cola.completados.clear()
        worker.cola.errores.clear()

        self.log(
            f"[OK] Trabajo agregado a la cola "
            f"de {worker.device_id}."
        )

        self.log("=" * 60)

    # ========================================================
    # DETENER
    # ========================================================

    def detener(self):

        if not self.ejecutando:

            return

        if self.detener_solicitado:

            return

        self.detener_solicitado = True

        self.log("")
        self.log("=" * 60)
        self.log(
            "[INFO] SOLICITUD DE DETENCIÓN"
        )
        self.log("=" * 60)

        self.estado.set(
            "Deteniendo..."
        )

        workers = list(
            self.workers
        )

        if not workers:

            self.log(
                "[INFO] No existen Workers activos."
            )

            return

        for worker in workers:

            try:

                worker.solicitar_detencion()

            except Exception as e:

                self.log(
                    f"[ERROR] No se pudo solicitar "
                    f"detención de "
                    f"{worker.device_id}: "
                    f"{e}"
                )

        self.log(
            "[INFO] Solicitud enviada a todos "
            "los Workers."
        )

        self.log(
            "[INFO] Los chats que ya estén dentro "
            "de una acción Appium pueden terminar "
            "cuando dicha acción responda."
        )

    # ========================================================
    # FINALIZAR EJECUCIÓN
    # ========================================================

    def _finalizar_ejecucion(self):

        self.ejecutando = False

        self.boton_ejecutar.config(
            state="normal"
        )

        self.boton_detener.config(
            state="disabled"
        )

        self.hilo_ejecucion = None

    # ========================================================
    # CERRAR
    # ========================================================

    def cerrar(self):

        if self.ejecutando:

            respuesta = messagebox.askyesno(
                "Trabajo en ejecución",
                "Hay trabajos ejecutándose.\n\n"
                "Se solicitará la detención de los Workers "
                "y se cerrará la interfaz.\n\n"
                "Si algún dispositivo está bloqueado "
                "dentro de Appium, su hilo no impedirá "
                "el cierre del programa.\n\n"
                "¿Deseas cerrar?",
                parent=self.root
            )

            if not respuesta:

                return

            self.detener()

            try:

                self.root.destroy()

            except Exception:

                pass

            return

        self.root.destroy()

    # ========================================================
    # INICIAR
    # ========================================================

    def iniciar(
        self
    ):

        self.root.mainloop()


# ============================================================
# FUNCIÓN DE INICIO
# ============================================================

def iniciar_interfaz():

    app = DispositivosUI()

    app.iniciar()


# ============================================================
# EJECUCIÓN DIRECTA
# ============================================================

if __name__ == "__main__":

    iniciar_interfaz()