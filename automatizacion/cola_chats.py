# ============================================================
# COLA DE CHATS
# ============================================================


class ColaChats:

    def __init__(self, chats):

        if chats is None:
            chats = []

        self.pendientes = list(chats)

        self.procesando = []
        self.completados = []
        self.errores = []

    # ========================================================
    # OBTENER SIGUIENTE CHAT
    # ========================================================

    def siguiente(self):

        if not self.pendientes:
            return None

        chat = self.pendientes.pop(0)

        self.procesando.append(chat)

        return chat

    # ========================================================
    # MARCAR COMO COMPLETADO
    # ========================================================

    def marcar_completado(self, chat):

        if chat in self.procesando:
            self.procesando.remove(chat)

        if chat not in self.completados:
            self.completados.append(chat)

    # ========================================================
    # MARCAR COMO ERROR
    # ========================================================

    def marcar_error(self, chat):

        if chat in self.procesando:
            self.procesando.remove(chat)

        if chat not in self.errores:
            self.errores.append(chat)

    # ========================================================
    # REINTENTAR CHAT
    # ========================================================

    def reintentar(self, chat):

        if chat in self.errores:
            self.errores.remove(chat)

        if chat not in self.pendientes:
            self.pendientes.append(chat)

    # ========================================================
    # ¿HAY CHATS PENDIENTES?
    # ========================================================

    def hay_pendientes(self):

        return len(self.pendientes) > 0

    # ========================================================
    # CANTIDADES
    # ========================================================

    def cantidad_pendientes(self):

        return len(self.pendientes)

    def cantidad_procesando(self):

        return len(self.procesando)

    def cantidad_completados(self):

        return len(self.completados)

    def cantidad_errores(self):

        return len(self.errores)

    # ========================================================
    # MOSTRAR ESTADO
    # ========================================================

    def mostrar_estado(self):

        print()
        print("=" * 60)
        print("                  ESTADO DE COLA")
        print("=" * 60)

        print(
            f"Pendientes:  {len(self.pendientes)}"
        )

        print(
            f"Procesando:  {len(self.procesando)}"
        )

        print(
            f"Completados: {len(self.completados)}"
        )

        print(
            f"Errores:     {len(self.errores)}"
        )

        print("=" * 60)