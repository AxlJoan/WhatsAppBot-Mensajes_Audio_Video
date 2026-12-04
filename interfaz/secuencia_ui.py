# ============================================================
# INTERFAZ DE SECUENCIAS
# ============================================================

import tkinter as tk
from tkinter import ttk, filedialog, messagebox


class SecuenciaUI:

    OPCION_TODOS = "Todos los chats"

    def __init__(self, parent):

        self.parent = parent
        self.secuencia = []

        self.frame = ttk.LabelFrame(
            parent,
            text="SECUENCIA"
        )

        self.frame.pack(
            fill="both",
            expand=True,
            padx=(0, 10),
            pady=10
        )

        # ====================================================
        # DESTINO
        # ====================================================

        frame_chat = ttk.Frame(self.frame)

        frame_chat.pack(
            fill="x",
            padx=10,
            pady=10
        )

        ttk.Label(
            frame_chat,
            text="Destino"
        ).pack(side="left")

        self.chat = ttk.Combobox(
            frame_chat,
            state="normal"
        )

        self.chat["values"] = [
            self.OPCION_TODOS
        ]

        self.chat.set(
            self.OPCION_TODOS
        )

        self.chat.pack(
            side="left",
            fill="x",
            expand=True,
            padx=(10, 0)
        )

        # ====================================================
        # LISTA DE ACCIONES
        # ====================================================

        frame_lista = ttk.Frame(
            self.frame
        )

        frame_lista.pack(
            fill="both",
            expand=True,
            padx=10
        )

        self.lista = tk.Listbox(
            frame_lista,
            selectmode="single"
        )

        self.lista.pack(
            side="left",
            fill="both",
            expand=True
        )

        scrollbar = ttk.Scrollbar(
            frame_lista,
            orient="vertical",
            command=self.lista.yview
        )

        scrollbar.pack(
            side="right",
            fill="y"
        )

        self.lista.configure(
            yscrollcommand=scrollbar.set
        )

        self.lista.bind(
            "<Double-Button-1>",
            self.editar_seleccion
        )

        # ====================================================
        # BOTONES
        # ====================================================

        frame_botones = ttk.Frame(
            self.frame
        )

        frame_botones.pack(
            fill="x",
            padx=10,
            pady=10
        )

        ttk.Button(
            frame_botones,
            text="+ Texto",
            command=self.agregar_texto
        ).pack(
            side="left",
            padx=(0, 5)
        )

        ttk.Button(
            frame_botones,
            text="+ Imagen",
            command=self.agregar_imagen
        ).pack(
            side="left",
            padx=5
        )

        ttk.Button(
            frame_botones,
            text="+ Video",
            command=self.agregar_video
        ).pack(
            side="left",
            padx=5
        )

        ttk.Button(
            frame_botones,
            text="+ Audio",
            command=self.agregar_audio
        ).pack(
            side="left",
            padx=5
        )

        ttk.Button(
            frame_botones,
            text="Eliminar",
            command=self.eliminar
        ).pack(
            side="right"
        )

    # ========================================================
    # AGREGAR TEXTO
    # ========================================================

    def agregar_texto(self):

        ventana = tk.Toplevel(
            self.parent
        )

        ventana.title(
            "Agregar texto"
        )

        ventana.geometry(
            "500x300"
        )

        ventana.resizable(
            False,
            False
        )

        ventana.transient(
            self.parent
        )

        ventana.grab_set()

        ttk.Label(
            ventana,
            text="Texto del mensaje:"
        ).pack(
            anchor="w",
            padx=15,
            pady=(15, 5)
        )

        texto = tk.Text(
            ventana,
            height=10,
            wrap="word"
        )

        texto.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=5
        )

        texto.focus_set()

        frame_botones = ttk.Frame(
            ventana
        )

        frame_botones.pack(
            fill="x",
            padx=15,
            pady=15
        )

        def aceptar():

            contenido = texto.get(
                "1.0",
                "end-1c"
            ).strip()

            if not contenido:

                messagebox.showwarning(
                    "Texto",
                    "Debes escribir un texto.",
                    parent=ventana
                )

                return

            self.secuencia.append({
                "tipo": "texto",
                "texto": contenido
            })

            self._actualizar_lista()

            ventana.destroy()

        ttk.Button(
            frame_botones,
            text="Cancelar",
            command=ventana.destroy
        ).pack(
            side="right",
            padx=(5, 0)
        )

        ttk.Button(
            frame_botones,
            text="Agregar",
            command=aceptar
        ).pack(
            side="right"
        )

    # ========================================================
    # AGREGAR IMAGEN
    # ========================================================

    def agregar_imagen(self):

        ruta = filedialog.askopenfilename(
            parent=self.parent,
            title="Seleccionar imagen",
            filetypes=[
                (
                    "Imágenes",
                    "*.jpg *.jpeg *.png *.webp *.bmp *.gif"
                ),
                (
                    "Todos los archivos",
                    "*.*"
                )
            ]
        )

        if not ruta:
            return

        self.secuencia.append({
            "tipo": "imagen",
            "archivo": ruta
        })

        self._actualizar_lista()

    # ========================================================
    # AGREGAR VIDEO
    # ========================================================

    def agregar_video(self):

        ruta = filedialog.askopenfilename(
            parent=self.parent,
            title="Seleccionar video",
            filetypes=[
                (
                    "Videos",
                    "*.mp4 *.3gp *.mkv *.avi *.mov *.webm"
                ),
                (
                    "Todos los archivos",
                    "*.*"
                )
            ]
        )

        if not ruta:
            return

        self.secuencia.append({
            "tipo": "video",
            "archivo": ruta
        })

        self._actualizar_lista()

    # ========================================================
    # AGREGAR AUDIO
    # ========================================================

    def agregar_audio(self):

        ruta = filedialog.askopenfilename(
            parent=self.parent,
            title="Seleccionar audio",
            filetypes=[
                (
                    "Audios",
                    "*.mp3 *.m4a *.aac *.wav *.ogg *.opus"
                ),
                (
                    "Todos los archivos",
                    "*.*"
                )
            ]
        )

        if not ruta:
            return

        self.secuencia.append({
            "tipo": "audio",
            "archivo": ruta
        })

        self._actualizar_lista()

    # ========================================================
    # ELIMINAR
    # ========================================================

    def eliminar(self):

        seleccion = self.lista.curselection()

        if not seleccion:
            return

        indice = seleccion[0]

        del self.secuencia[indice]

        self._actualizar_lista()

    # ========================================================
    # EDITAR
    # ========================================================

    def editar_seleccion(self, event=None):

        seleccion = self.lista.curselection()

        if not seleccion:
            return

        indice = seleccion[0]

        accion = self.secuencia[indice]

        tipo = accion.get("tipo")

        if tipo == "texto":

            self.editar_texto(indice)

        elif tipo == "imagen":

            self.editar_archivo(
                indice,
                "imagen"
            )

        elif tipo == "video":

            self.editar_archivo(
                indice,
                "video"
            )

        elif tipo == "audio":

            self.editar_archivo(
                indice,
                "audio"
            )

    # ========================================================
    # EDITAR TEXTO
    # ========================================================

    def editar_texto(self, indice):

        accion = self.secuencia[indice]

        ventana = tk.Toplevel(
            self.parent
        )

        ventana.title(
            "Editar texto"
        )

        ventana.geometry(
            "500x300"
        )

        ventana.resizable(
            False,
            False
        )

        ventana.transient(
            self.parent
        )

        ventana.grab_set()

        ttk.Label(
            ventana,
            text="Texto del mensaje:"
        ).pack(
            anchor="w",
            padx=15,
            pady=(15, 5)
        )

        texto = tk.Text(
            ventana,
            height=10,
            wrap="word"
        )

        texto.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=5
        )

        texto.insert(
            "1.0",
            accion.get("texto", "")
        )

        texto.focus_set()

        frame_botones = ttk.Frame(
            ventana
        )

        frame_botones.pack(
            fill="x",
            padx=15,
            pady=15
        )

        def guardar():

            contenido = texto.get(
                "1.0",
                "end-1c"
            ).strip()

            if not contenido:

                messagebox.showwarning(
                    "Texto",
                    "Debes escribir un texto.",
                    parent=ventana
                )

                return

            accion["texto"] = contenido

            self._actualizar_lista()

            ventana.destroy()

        ttk.Button(
            frame_botones,
            text="Cancelar",
            command=ventana.destroy
        ).pack(
            side="right",
            padx=(5, 0)
        )

        ttk.Button(
            frame_botones,
            text="Guardar",
            command=guardar
        ).pack(
            side="right"
        )

    # ========================================================
    # EDITAR ARCHIVO
    # ========================================================

    def editar_archivo(
        self,
        indice,
        tipo
    ):

        filtros = {

            "imagen": (
                "Seleccionar imagen",
                [
                    (
                        "Imágenes",
                        "*.jpg *.jpeg *.png *.webp *.bmp *.gif"
                    ),
                    (
                        "Todos los archivos",
                        "*.*"
                    )
                ]
            ),

            "video": (
                "Seleccionar video",
                [
                    (
                        "Videos",
                        "*.mp4 *.3gp *.mkv *.avi *.mov *.webm"
                    ),
                    (
                        "Todos los archivos",
                        "*.*"
                    )
                ]
            ),

            "audio": (
                "Seleccionar audio",
                [
                    (
                        "Audios",
                        "*.mp3 *.m4a *.aac *.wav *.ogg *.opus"
                    ),
                    (
                        "Todos los archivos",
                        "*.*"
                    )
                ]
            )
        }

        titulo, tipos_archivo = filtros[tipo]

        ruta = filedialog.askopenfilename(
            parent=self.parent,
            title=titulo,
            filetypes=tipos_archivo
        )

        if not ruta:
            return

        self.secuencia[indice]["archivo"] = ruta

        self._actualizar_lista()

    # ========================================================
    # ACTUALIZAR LISTA
    # ========================================================

    def _actualizar_lista(self):

        self.lista.delete(
            0,
            "end"
        )

        for indice, accion in enumerate(
            self.secuencia,
            1
        ):

            tipo = accion.get(
                "tipo",
                "desconocido"
            )

            if tipo == "texto":

                texto = accion.get(
                    "texto",
                    ""
                )

                texto = texto.replace(
                    "\n",
                    " "
                )

                if len(texto) > 50:

                    texto = (
                        texto[:47]
                        + "..."
                    )

                descripcion = (
                    f'Texto: "{texto}"'
                )

            else:

                archivo = accion.get(
                    "archivo",
                    ""
                )

                if archivo:

                    descripcion = (
                        f"{tipo.capitalize()}: "
                        f"{archivo}"
                    )

                else:

                    descripcion = (
                        f"{tipo.capitalize()}: "
                        "Sin archivo"
                    )

            self.lista.insert(
                "end",
                f"{indice}. {descripcion}"
            )

    # ========================================================
    # OBTENER TRABAJO
    # ========================================================

    def obtener_trabajo(self):

        chat = self.chat.get().strip()

        if not chat:

            chat = self.OPCION_TODOS

        return {
            "chat": chat,
            "secuencia": list(
                self.secuencia
            )
        }

    # ========================================================
    # ESTABLECER CHATS
    # ========================================================

    def establecer_chats(self, chats):

        valores = [
            self.OPCION_TODOS
        ]

        for chat in chats:

            chat = str(chat).strip()

            if not chat:
                continue

            if chat not in valores:

                valores.append(chat)

        self.chat["values"] = valores

        if self.chat.get() not in valores:

            self.chat.set(
                self.OPCION_TODOS
            )