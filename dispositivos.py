import subprocess
from rutas import ADB_EXE

def listar_dispositivos():
    """
    Obtiene todos los dispositivos Android conectados
    mediante ADB.

    Devuelve:
        list[str]
    """

    try:

        resultado = subprocess.run(
            [ADB_EXE, "devices"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=10
        )

    except FileNotFoundError:

        raise RuntimeError(
            "ADB no está disponible en el PATH."
        )

    except Exception as e:

        raise RuntimeError(
            f"No se pudo ejecutar ADB: {e}"
        )

    if resultado.returncode != 0:

        raise RuntimeError(
            f"ADB devolvió un error:\n"
            f"{resultado.stderr}"
        )

    dispositivos = []

    for linea in resultado.stdout.splitlines():

        linea = linea.strip()

        if not linea:
            continue

        if linea.startswith("List of devices"):
            continue

        partes = linea.split()

        if len(partes) < 2:
            continue

        device_id = partes[0]
        estado = partes[1]

        if estado == "device":

            dispositivos.append(
                device_id
            )

    return dispositivos


def detectar_dispositivo():
    """
    Detecta un dispositivo Android disponible.

    Por ahora trabajamos con un solo dispositivo.

    Devuelve:
        str: ID del dispositivo

    Lanza:
        RuntimeError si no hay dispositivos disponibles.
    """

    dispositivos = listar_dispositivos()

    if not dispositivos:

        raise RuntimeError(
            "No se encontró ningún dispositivo Android "
            "disponible mediante ADB."
        )

    if len(dispositivos) > 1:

        print()
        print("=" * 60)
        print("DISPOSITIVOS ADB DETECTADOS")
        print("=" * 60)

        for indice, dispositivo in enumerate(
            dispositivos,
            1
        ):

            print(
                f"[{indice}] {dispositivo}"
            )

        print("=" * 60)

        # Por ahora utilizamos el primero.
        dispositivo = dispositivos[0]

        print(
            f"[INFO] Se utilizará el primer dispositivo: "
            f"{dispositivo}"
        )

        return dispositivo

    return dispositivos[0]


def dispositivo_conectado(device_id):
    """
    Comprueba si un dispositivo específico continúa
    conectado mediante ADB.

    Devuelve:
        True / False
    """

    dispositivos = listar_dispositivos()

    return device_id in dispositivos