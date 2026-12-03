import os
from dotenv import load_dotenv

load_dotenv()

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL")
OLLAMA_HOST = os.getenv("OLLAMA_HOST")
BLE_DEVICE_NAME = os.getenv("BLE_DEVICE_NAME", "Macaio")
BLE_DEVICE_ADDRESS = os.getenv("BLE_DEVICE_ADDRESS")
LED_MAC_ADDRESS = os.getenv("LED_MAC_ADDRESS")


