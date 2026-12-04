# ============================================================
# INTERFAZ DE LOGS
# ============================================================

import tkinter as tk
from tkinter import ttk
import queue


class LogsUI:

    def __init__(self, parent):

        self.parent = parent

        self.cola = queue.Queue()

        # ----------------------------------------------------
        # CONTENEDOR
        # ----------------------------------------------------

        self.frame = ttk.LabelFrame(
            parent,
            text="LOG"
        )

        self.frame.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=(0, 10)
        )

        # ----------------------------------------------------
        # TEXTBOX
        # ----------------------------------------------------

        self.texto = tk.Text(
            self.frame,
            height=10,
            state="disabled",
            wrap="none"
        )

        self.texto.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(5, 0),
            pady=5
        )

        # ----------------------------------------------------
        # SCROLLBAR VERTICAL
        # ----------------------------------------------------

        scrollbar_vertical = ttk.Scrollbar(
            self.frame,
            orient="vertical",
            command=self.texto.yview
        )

        scrollbar_vertical.pack(
            side="right",
            fill="y",
            pady=5
        )

        self.texto.configure(
            yscrollcommand=scrollbar_vertical.set
        )

        # ----------------------------------------------------
        # SCROLLBAR HORIZONTAL
        # ----------------------------------------------------

        scrollbar_horizontal = ttk.Scrollbar(
            self.frame,
            orient="horizontal",
            command=self.texto.xview
        )

        scrollbar_horizontal.pack(
            side="bottom",
            fill="x",
            padx=5
        )

        self.texto.configure(
            xscrollcommand=scrollbar_horizontal.set
        )

        # ----------------------------------------------------
        # INICIAR PROCESAMIENTO DE LOGS
        # ----------------------------------------------------

        self.parent.after(
            100,
            self._procesar_cola
        )

    # ========================================================
    # AGREGAR LOG
    # ========================================================

    def escribir(self, mensaje):

        self.cola.put(
            str(mensaje)
        )

    # ========================================================
    # PROCESAR COLA
    # ========================================================

    def _procesar_cola(self):

        while True:

            try:

                mensaje = self.cola.get_nowait()

            except queue.Empty:

                break

            self.texto.configure(
                state="normal"
            )

            self.texto.insert(
                "end",
                mensaje + "\n"
            )

            self.texto.see(
                "end"
            )

            self.texto.configure(
                state="disabled"
            )

        self.parent.after(
            100,
            self._procesar_cola
        )

    # ========================================================
    # LIMPIAR
    # ========================================================

    def limpiar(self):

        self.texto.configure(
            state="normal"
        )

        self.texto.delete(
            "1.0",
            "end"
        )

        self.texto.configure(
            state="disabled"
        )