from __future__ import annotations

from collections import deque
from pathlib import Path
import queue
import re
from shutil import copyfileobj
import time
from typing import TYPE_CHECKING
from urllib.error import URLError
from urllib.request import urlopen

import numpy as np
import sounddevice as sd
from kokoro_onnx import Kokoro

if TYPE_CHECKING:
    from faster_whisper import WhisperModel
    from misaki.espeak import EspeakG2P

# Parámetros de captura: audio mono a 16 kHz dividido en bloques de 200 ms.
SAMPLE_RATE = 16000
DURACION_BLOQUE = 0.2
MUESTRAS_POR_BLOQUE = int(SAMPLE_RATE * DURACION_BLOQUE)
UMBRAL_VOZ = 0.015
SILENCIO_FIN = 1.1
MAX_SEGUNDOS = 10.0
SEGUNDOS_PREBUFFER = 0.6
VENTANA_CONVERSACION = 10.0
BLOQUES_PREBUFFER = round(SEGUNDOS_PREBUFFER / DURACION_BLOQUE)
_conversacion_activa_hasta: float = 0.0

# Modelos de reconocimiento y fonemas: se crean bajo demanda en sus getters.
modelo_whisper: WhisperModel | None = None
procesador_fonemas_es: EspeakG2P | None = None

# Kokoro usa estos archivos locales; se descargan la primera vez que se solicita voz.
DIRECTORIO_MODELOS = Path(__file__).resolve().parents[2] / "models"
RUTA_MODELO_TTS = DIRECTORIO_MODELOS / "kokoro-v1.0.onnx"
RUTA_VOCES_TTS = DIRECTORIO_MODELOS / "voices-v1.0.bin"
URL_MODELO_TTS = (
    "https://github.com/thewh1teagle/kokoro-onnx/releases/download/"
    "model-files-v1.1/kokoro-v1.0.onnx"
)
URL_VOCES_TTS = (
    "https://github.com/thewh1teagle/kokoro-onnx/releases/download/"
    "model-files-v1.1/voices-v1.0.bin"
)
VOZ_ESPANOL = "em_alex"

# Las variantes de ambos nombres ayudan a Whisper con acentos y pronunciaciones.
PALABRAS_CLAVE = {
    "atenea",
    "atena",
    "athene",
    "macaio",
    "macayo",
    "makayo",
    "makaio",
}
PATRON_PALABRA_CLAVE = re.compile(
    r"(?<!\w)(?:(?:ey|hey)[\s,;:!?.¿¡-]+)?(?:"
    + "|".join(re.escape(palabra) for palabra in sorted(PALABRAS_CLAVE))
    + r")\b[\s,;:!?.¿¡-]*",
    re.IGNORECASE,
)
PROMPT_INICIAL = (
    "Ey Atenea, Ey Atena, Ey Athene, Ey Macaio, enciende o apaga las luces LED, "
    "rojo, azul, verde, naranja, morado, blanco."
)
modelo_tts: Kokoro | None = None


def _nivel_rms(bloque: np.ndarray) -> float:
    """Calcula el nivel RMS de un bloque mono para distinguir voz y silencio."""
    return float(np.sqrt(np.mean(np.square(bloque))))


def _obtener_whisper() -> WhisperModel:
    """Carga y devuelve una sola instancia de Whisper en CPU cuando se necesita."""
    global modelo_whisper
    if modelo_whisper is None:
        from faster_whisper import WhisperModel

        modelo_whisper = WhisperModel("small", device="cpu", compute_type="int8")
    return modelo_whisper


def _obtener_procesador_fonemas() -> EspeakG2P:
    """Carga y devuelve una sola instancia de eSpeak G2P en español bajo demanda."""
    global procesador_fonemas_es
    if procesador_fonemas_es is None:
        from misaki.espeak import EspeakG2P

        procesador_fonemas_es = EspeakG2P(language="es")
    return procesador_fonemas_es


def _capturar_voz(timeout_espera: float | None = None) -> np.ndarray | None:
    """Captura una frase; devuelve None si vence el plazo antes de detectar voz."""
    bloques_entrada: queue.Queue[np.ndarray] = queue.Queue()
    bloques_previos: deque[np.ndarray] = deque(maxlen=BLOQUES_PREBUFFER)
    bloques_grabados: list[np.ndarray] = []
    inicio_detectado = False
    silencio_acumulado = 0.0
    duracion_grabada = 0.0
    tiempo_inicio = time.monotonic()

    # El callback solo copia el audio a una cola; el cálculo RMS ocurre fuera del hilo de audio.
    def recibir_audio(indata, frames, tiempo, estado) -> None:
        _ = frames, tiempo
        if estado:
            print(f"Advertencia en la captura de audio: {estado}")
        bloques_entrada.put(indata.copy())

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        blocksize=MUESTRAS_POR_BLOQUE,
        channels=1,
        dtype="float32",
        callback=recibir_audio,
    ):
        while True:
            try:
                bloque = bloques_entrada.get(timeout=1.0)
            except queue.Empty as error:
                raise RuntimeError("No se recibieron bloques desde el micrófono.") from error

            energia = _nivel_rms(bloque)

            if not inicio_detectado:
                bloques_previos.append(bloque)
                if energia >= UMBRAL_VOZ:
                    bloques_grabados.extend(bloques_previos)
                    inicio_detectado = True
                    duracion_grabada = len(bloques_grabados) * DURACION_BLOQUE
                elif (
                    timeout_espera is not None
                    and time.monotonic() - tiempo_inicio >= timeout_espera
                ):
                    return None
                continue

            bloques_grabados.append(bloque)
            duracion_grabada += DURACION_BLOQUE

            if energia < UMBRAL_VOZ:
                silencio_acumulado += DURACION_BLOQUE
            else:
                silencio_acumulado = 0.0

            if silencio_acumulado >= SILENCIO_FIN or duracion_grabada >= MAX_SEGUNDOS:
                break

    # Se juntan los bloques guardados para entregar una señal mono a Whisper.
    return np.concatenate(bloques_grabados, axis=0).flatten()


def _transcribir(audio: np.ndarray) -> str:
    """Transcribe una señal de audio con contexto y parámetros optimizados para español."""
    segmentos, _ = _obtener_whisper().transcribe(
        audio,
        language="es",
        beam_size=5,
        vad_filter=True,
        initial_prompt=PROMPT_INICIAL,
    )
    return " ".join(segmento.text.strip() for segmento in segmentos).strip()


def _extraer_orden(transcripcion: str) -> str | None:
    """Devuelve el texto tras la palabra clave, o None cuando no se detecta."""
    coincidencia = PATRON_PALABRA_CLAVE.search(transcripcion)
    if coincidencia is None:
        return None
    return transcripcion[coincidencia.end():].strip(" \t\r\n,;:!?¡¿.-")


def _reproducir_pitido() -> None:
    """Genera y reproduce un tono de confirmación de 880 Hz durante 0,14 segundos."""
    cantidad_muestras = int(SAMPLE_RATE * 0.14)
    tiempo = np.arange(cantidad_muestras, dtype=np.float32) / SAMPLE_RATE
    pitido = (0.25 * np.sin(2 * np.pi * 880 * tiempo)).astype(np.float32)
    sd.play(pitido, SAMPLE_RATE)
    sd.wait()


def _orden_despues_del_pitido() -> str:
    """Confirma la activación y captura la orden siguiente durante la ventana configurada."""
    _reproducir_pitido()
    print("ATENEA activado. Di tu orden...")
    audio = _capturar_voz(timeout_espera=VENTANA_CONVERSACION)
    if audio is None:
        return ""

    transcripcion = _transcribir(audio)
    orden_con_clave = _extraer_orden(transcripcion)
    return transcripcion if orden_con_clave is None else orden_con_clave


def escuchar() -> str:
    """Escucha una respuesta en ventana activa o espera la palabra clave en reposo."""
    global _conversacion_activa_hasta

    # Tras hablar, Macaio acepta una respuesta directa sin exigir de nuevo la palabra clave.
    if time.monotonic() < _conversacion_activa_hasta:
        print("Escuchando respuesta...")
        audio = _capturar_voz(timeout_espera=VENTANA_CONVERSACION)
        if audio is not None:
            transcripcion = _transcribir(audio)
            coincidencia = PATRON_PALABRA_CLAVE.search(transcripcion)
            if coincidencia is None:
                texto = transcripcion
            else:
                texto = PATRON_PALABRA_CLAVE.sub("", transcripcion).strip(
                    " \t\r\n,;:!?¡¿.-"
                )

            # Si solo se repitió la palabra clave, ofrece el pitido y espera la orden.
            if coincidencia is not None and not texto:
                texto = _orden_despues_del_pitido()

            if texto:
                _conversacion_activa_hasta = time.monotonic() + VENTANA_CONVERSACION
                print(f"Transcripción: {texto}")
                return texto

        _conversacion_activa_hasta = 0.0

    # En reposo, el asistente permanece atento y solo responde a la palabra clave.
    print("\nEscuchando ('Di Ey ATENEA' para activar)...")
    while True:
        audio = _capturar_voz(timeout_espera=None)
        if audio is None:
            continue

        transcripcion = _transcribir(audio)
        orden = _extraer_orden(transcripcion)

        if orden is None:
            continue

        # Si solo se dijo la palabra clave, solicita la orden siguiente con un pitido.
        if not orden:
            orden = _orden_despues_del_pitido()
        if orden:
            _conversacion_activa_hasta = time.monotonic() + VENTANA_CONVERSACION
            print(f"Transcripción: {orden}")
            return orden

        _conversacion_activa_hasta = 0.0


def _descargar_si_falta(ruta: Path, url: str) -> None:
    """Descarga un recurso del modelo en forma temporal y lo guarda al terminar."""
    if ruta.is_file() and ruta.stat().st_size > 0:
        return

    DIRECTORIO_MODELOS.mkdir(parents=True, exist_ok=True)
    ruta_temporal = ruta.with_name(f"{ruta.name}.part")

    try:
        print(f"Descargando el recurso local {ruta.name}...")
        with urlopen(url, timeout=60) as respuesta:
            with ruta_temporal.open("wb") as archivo:
                copyfileobj(respuesta, archivo)
        if ruta_temporal.stat().st_size == 0:
            raise OSError(f"La descarga de {ruta.name} está vacía.")
        ruta_temporal.replace(ruta)
    except (OSError, URLError) as error:
        if ruta_temporal.exists():
            ruta_temporal.unlink()
        raise RuntimeError(f"No se pudo descargar {ruta.name} desde {url}.") from error


def _obtener_modelo_tts() -> Kokoro:
    """Descarga los archivos faltantes y mantiene una sola instancia de Kokoro."""
    global modelo_tts

    if modelo_tts is None:
        _descargar_si_falta(RUTA_MODELO_TTS, URL_MODELO_TTS)
        _descargar_si_falta(RUTA_VOCES_TTS, URL_VOCES_TTS)
        modelo_tts = Kokoro(str(RUTA_MODELO_TTS), str(RUTA_VOCES_TTS))

    return modelo_tts


def hablar(texto: str) -> None:
    """Limpia texto Markdown, genera voz española local y la reproduce."""
    global _conversacion_activa_hasta

    # Se quitan marcadores Markdown antes de convertir el texto a voz.
    texto_limpio = texto.replace("*", "").replace("#", "").strip()
    if not texto_limpio:
        return

    # Se sintetiza cada oración por separado para mantener cada secuencia fonética acotada.
    sintetizador = _obtener_modelo_tts()
    oraciones = [
        oracion.strip()
        for oracion in re.split(r"(?<=[.!?])\s+", texto_limpio)
        if oracion.strip()
    ]
    segmentos_muestras = []
    frecuencia_muestreo = SAMPLE_RATE
    procesador_fonemas = _obtener_procesador_fonemas()
    for oracion in oraciones:
        fonemas, _ = procesador_fonemas(oracion)
        muestras_oracion, frecuencia_muestreo = sintetizador.create(
            fonemas,
            VOZ_ESPANOL,
            is_phonemes=True,
        )
        segmentos_muestras.append(muestras_oracion)

    muestras = np.concatenate(segmentos_muestras, axis=0)

    # La espera bloquea hasta acabar la reproducción, antes de reabrir el micrófono.
    sd.play(muestras, frecuencia_muestreo)
    sd.wait()
    _conversacion_activa_hasta = time.monotonic() + VENTANA_CONVERSACION


if __name__ == "__main__":
    # Prueba aislada del ciclo de activación por voz.
    texto_reconocido = escuchar()
    if texto_reconocido:
        hablar(texto_reconocido)
