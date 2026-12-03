"""Control BLE de la tira LED mediante escrituras GATT.

Las operaciones usan la característica UUID FFF3 y conservan los comandos
binarios del protocolo actual. Cada conexión expira después de cuatro segundos.
"""

import asyncio
import os

from dotenv import load_dotenv

load_dotenv()

from bleak import BleakClient, BleakError
from bleak.exc import BleakDeviceNotFoundError


mac_objetivo = (
    os.getenv("LED_MAC_ADDRESS") or os.getenv("LED_MAC_ADDRES") or ""
).strip().lower()
nombre_objetivo = (os.getenv("BLE_DEVICE_NAME") or "").strip().lower()


CHARACTERISTIC_UUID = "0000fff3-0000-1000-8000-00805f9b34fb"

COMANDO_ENCENDER = bytearray([0x7e, 0x00, 0x04, 0x01, 0x00, 0x00, 0x00, 0x00, 0xef])
COMANDO_APAGAR = bytearray([0x7e, 0x00, 0x04, 0x00, 0x00, 0x00, 0xff, 0x00, 0xef])


def _obtener_mac_objetivo() -> str:
    """Devuelve la MAC BLE normalizada o explica que falta la configuración."""
    if not mac_objetivo:
        raise RuntimeError("LED_MAC_ADDRESS no está configurada en el entorno.")
    return mac_objetivo


async def verificar_led() -> str:
    """Prueba la conexión BLE con la tira LED.

    Abre una conexión temporal al dispositivo configurado para comprobar su
    disponibilidad, sin escribir datos GATT.

    Returns:
        str: Mensaje de éxito o descripción del error de conexión.
    """
    try:
        async with BleakClient(_obtener_mac_objetivo(), timeout=4.0):
            return "Conexión exitosa con la tira de luces LED."
    except Exception as error:
        return f"Error al verificar la conexión: {error}"


# Mantiene compatibilidad con los módulos que usaban el nombre anterior.
vericar_led = verificar_led


async def cambiar_estado_luz(encender: bool) -> str:
    """Enciende o apaga la tira mediante una escritura GATT.

    Args:
        encender: ``True`` escribe el comando de encendido; ``False`` escribe
            el comando de apagado.

    Returns:
        str: Resultado de la escritura o detalle del error BLE.
    """
    try:
        async with BleakClient(_obtener_mac_objetivo(), timeout=4.0) as client:
            if encender:
                await client.write_gatt_char(CHARACTERISTIC_UUID, COMANDO_ENCENDER)
                print("Tira de luces LED encendida correctamente.")
                return "Tira de luces LED encendida correctamente."

            await client.write_gatt_char(CHARACTERISTIC_UUID, COMANDO_APAGAR)
            print("Tira de luces LED apagada correctamente.")
            return "Tira de luces LED apagada correctamente."

    except (BleakDeviceNotFoundError, asyncio.TimeoutError):
        error = (
            "Error: No se pudo conectar a las tiras LED. Pueden estar "
            "desconectadas o vinculadas a otro dispositivo."
        )
        print(error)
        return error
    except BleakError as error:
        mensaje = f"Error de Bluetooth en el PC: {error}"
        print(mensaje)
        return mensaje
    except Exception as error:
        mensaje = f"Error inesperado al controlar las luces: {error}"
        print(mensaje)
        return mensaje


async def cambiar_color_luz(rojo: int, verde: int, azul: int) -> str:
    """Aplica color RGB con el comando GATT existente.

    Cada componente se convierte a entero y se limita al intervalo ``0..255``
    antes de insertarse en el paquete binario.

    Args:
        rojo: Intensidad del canal rojo.
        verde: Intensidad del canal verde.
        azul: Intensidad del canal azul.

    Returns:
        str: Resultado del cambio de color o detalle del error BLE/entrada.
    """
    try:
        rojo = max(0, min(255, int(rojo)))
        verde = max(0, min(255, int(verde)))
        azul = max(0, min(255, int(azul)))

        comando_color = bytearray(
            [0x7e, 0x00, 0x05, 0x03, rojo, verde, azul, 0x00, 0xef]
        )
        async with BleakClient(_obtener_mac_objetivo(), timeout=4.0) as client:
            await client.write_gatt_char(CHARACTERISTIC_UUID, comando_color)
            mensaje = f"Tira de luces LED cambiada a color RGB({rojo}, {verde}, {azul})."
            print(mensaje)
            return mensaje

    except (BleakDeviceNotFoundError, asyncio.TimeoutError):
        error = (
            "Error: No se pudo conectar a las tiras LED. Pueden estar "
            "desconectadas o vinculadas a otro dispositivo."
        )
        print(error)
        return error
    except BleakError as error:
        mensaje = f"Error de Bluetooth en el PC: {error}"
        print(mensaje)
        return mensaje
    except Exception as error:
        mensaje = f"Error inesperado al cambiar el color: {error}"
        print(mensaje)
        return mensaje


if __name__ == "__main__":
    asyncio.run(cambiar_estado_luz(encender=True))
