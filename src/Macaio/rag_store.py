"""
Motor de Recuperación Aumentada por Generación (RAG Híbrido) de ATENEA.

Este módulo implementa todo el ciclo de conocimiento local:
1. Ingesta y fragmentación estructural de documentos (.pdf, .md, .txt) por
   encabezados y párrafos completos, preservando encabezados contextuales.
2. Doble indexación sincronizada: índice vectorial en ChromaDB (embeddings vía
   Ollama) e índice léxico en memoria con BM25Okapi tokenizado en español.
3. Recuperación híbrida combinada mediante Reciprocal Rank Fusion (RRF).
4. Reordenamiento de precisión con un modelo Cross-Encoder local y compuerta
   de abstención por umbral de relevancia.
"""

# --- Importaciones de la librería estándar ---
import json                                         # Lee y guarda el manifiesto de fragmentos en formato JSON
import math                                         # Calcula la función exponencial para normalizar puntajes (sigmoide)
import os                                           # Lee parámetros de configuración desde variables de entorno
import re                                           # Detecta encabezados, artículos, párrafos y limpia puntuación
import unicodedata                                  # Elimina tildes y normaliza caracteres Unicode en español
from pathlib import Path                          # Maneja rutas de carpetas y archivos de forma multiplataforma
from typing import Any, Iterable                    # Anotaciones de tipos para mayor claridad y seguridad

# --- Importaciones de terceros ---
import ollama                                       # Cliente local para generar embeddings con nomic-embed-text

from dotenv import load_dotenv
load_dotenv()
# Umbral mínimo de relevancia (0 a 1) tras el reranking; debajo de esto el sistema se abstiene
RAG_THRESHOLD = float(os.getenv("RAG_RERANK_THRESHOLD", "0.35"))
# Modelo Cross-Encoder utilizado para reordenar los candidatos fusionados
RERANK_MODEL = os.getenv("RAG_RERANK_MODEL", "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1")
# Modelo de embeddings local ejecutado dentro de Ollama
EMBEDDING_MODEL = os.getenv("RAG_EMBEDDING_MODEL", "nomic-embed-text")
# Carpeta persistente en disco donde ChromaDB almacena los vectores
CHROMA_PATH = Path(os.getenv("CHROMA_PATH", "./chroma_db")).expanduser().resolve()
# Archivo JSON que actúa como respaldo e inventario de todos los fragmentos indexados
RAG_DATA_PATH = Path(
    os.getenv("RAG_DATA_PATH", "./data/atenea_rag.json")
).expanduser().resolve()
# Carpeta donde el usuario deposita sus documentos personales
DOCUMENT_PATH = Path(
    os.getenv("ATENEA_SAFE_FOLDER", "C:\\Users\\mateo\\OneDrive\\Desktop\\mACAIO\\src\\Macaio\\Documentos_Atenea")
).expanduser().resolve()

# Conjunto de palabras vacías (stopwords) en español que se filtran para mejorar BM25
PALABRAS_VACIAS_ES = {
    "a", "al", "como", "con", "de", "del", "el", "en", "la", "las", "lo",
    "los", "por", "para", "se", "su", "sus", "un", "una", "y", "o",
}


def _normalizar(texto: str) -> str:
    """
    Limpia y estandariza un texto en español para búsqueda léxica.

    Convierte a minúsculas, separa los acentos de las letras (NFKD) para
    eliminarlos y reemplaza cualquier signo de puntuación por espacios.

    Args:
        texto (str): Cadena de texto original.

    Returns:
        str: Texto en minúsculas, sin tildes ni signos de puntuación.
    """
    texto = unicodedata.normalize("NFKC", texto).casefold()   # Normaliza caracteres y pasa a minúsculas
    texto = "".join(                                        # Recorre cada carácter y descarta marcas de tilde
        caracter for caracter in unicodedata.normalize("NFKD", texto)
        if not unicodedata.combining(caracter)
    )
    return re.sub(r"[^\w]+", " ", texto, flags=re.UNICODE).strip()  # Sustituye símbolos por espacios


def _tokens(texto: str) -> list[str]:
    """
    Tokeniza un texto en español devolviendo solo palabras con carga semántica.

    Args:
        texto (str): Consulta o contenido de documento.

    Returns:
        list[str]: Lista de palabras normalizadas sin stopwords ni letras sueltas.
    """
    return [
        token for token in _normalizar(texto).split()       # Divide el texto normalizado por espacios
        if len(token) > 1 and token not in PALABRAS_VACIAS_ES  # Descarta palabras de 1 letra y stopwords
    ]


def _palabras(texto: str) -> list[str]:
    """
    Cuenta y extrae las palabras visibles de un texto sin modificar su formato.

    Args:
        texto (str): Fragmento de texto.

    Returns:
        list[str]: Lista de palabras separadas por espacios en blanco.
    """
    return re.findall(r"\S+", texto)                        # Encuentra cada secuencia de caracteres sin espacio


def _parrafos_completos(texto: str) -> list[str]:
    """
    Divide un texto en párrafos completos usando líneas en blanco como separador.

    Args:
        texto (str): Texto de una sección.

    Returns:
        list[str]: Lista de párrafos limpios sin cortar oraciones.
    """
    parrafos = [parte.strip() for parte in re.split(r"\n\s*\n", texto) if parte.strip()]
    if parrafos:                                            # Si encontró saltos de párrafo, los devuelve
        return parrafos
    return [texto.strip()] if texto.strip() else []         # Si es un solo bloque, lo devuelve entero


def _subdividir_por_palabras(
    texto: str,
    limite_palabras: int = 250,
) -> list[str]:
    """
    Subdivide una sección extensa únicamente en fronteras de párrafo completo.

    Evita truncar ventanas de embeddings sin romper jamás una oración a la mitad.

    Args:
        texto (str): Contenido completo de una sección larga.
        limite_palabras (int): Máximo aproximado de palabras por sub-fragmento.

    Returns:
        list[str]: Lista de sub-fragmentos respetando párrafos íntegros.
    """
    parrafos = _parrafos_completos(texto)                   # Obtiene los párrafos completos de la sección
    fragmentos: list[str] = []                              # Acumulador de fragmentos finales
    actual: list[str] = []                                  # Párrafos acumulados en el fragmento en curso
    cantidad = 0                                            # Contador de palabras del fragmento en curso

    for parrafo in parrafos:
        palabras = len(_palabras(parrafo))                  # Cuenta cuántas palabras tiene este párrafo
        if actual and cantidad + palabras > limite_palabras:  # Si sumar este párrafo excede el límite:
            fragmentos.append("\n\n".join(actual))          # Cierra el fragmento actual y lo guarda
            actual = []                                     # Reinicia el acumulador
            cantidad = 0                                    # Reinicia el contador
        actual.append(parrafo)                              # Añade el párrafo al fragmento actual
        cantidad += palabras                                # Suma sus palabras al contador

    if actual:                                              # Guarda el último grupo de párrafos restante
        fragmentos.append("\n\n".join(actual))
    return fragmentos


def _leer_pdf(ruta: Path) -> str:
    """
    Extrae el texto de un archivo PDF conservando marcadores de número de página.

    Args:
        ruta (Path): Ruta al archivo PDF.

    Returns:
        str: Texto extraído con encabezados Markdown '## Página N'.
    """
    try:
        from pypdf import PdfReader                         # Importa pypdf bajo demanda
    except ImportError as error:
        raise RuntimeError("Falta la dependencia pypdf para leer documentos PDF.") from error

    reader = PdfReader(str(ruta))                           # Abre el documento PDF
    paginas = []                                            # Lista para almacenar el texto por página
    for numero, pagina in enumerate(reader.pages, start=1): # Recorre cada página numerándola desde 1
        contenido = pagina.extract_text() or ""             # Extrae el texto de la página (o cadena vacía)
        if contenido.strip():                               # Ignora páginas en blanco o escaneadas sin OCR
            paginas.append(f"## Página {numero}\n\n{contenido.strip()}")
    return "\n\n".join(paginas)                             # Une todas las páginas con doble salto de línea


def _leer_documento(ruta: Path) -> str:
    """
    Lee el contenido textual de un archivo según su extensión (.pdf, .md, .txt).

    Args:
        ruta (Path): Ruta del archivo a leer.

    Returns:
        str: Contenido textual completo del documento.
    """
    extension = ruta.suffix.casefold()                      # Obtiene la extensión en minúsculas
    if extension == ".pdf":                                 # Usa el extractor de PDF
        return _leer_pdf(ruta)
    if extension in {".md", ".txt"}:                        # Lee archivos de texto plano o Markdown en UTF-8
        return ruta.read_text(encoding="utf-8")
    raise ValueError(f"Formato no compatible para RAG: {extension}")


def fragmentar_documento(ruta: Path) -> list[dict[str, str]]:
    """
    Divide un documento en fragmentos estructurales con metadatos enriquecidos.

    Detecta títulos Markdown (#, ##, ###) y encabezados formales (ARTÍCULO,
    CAPÍTULO), agrupa cada sección con su subtítulo y antepone el encabezado
    contextual `[Documento - Subtítulo]: ` al inicio de cada fragmento.

    Args:
        ruta (Path): Ruta del archivo a fragmentar.

    Returns:
        list[dict[str, str]]: Lista de diccionarios con texto y metadatos listos
        para indexar en ChromaDB y BM25.
    """
    ruta = ruta.resolve()                                   # Resuelve la ruta absoluta del documento
    if ruta.suffix.casefold() not in {".md", ".txt", ".pdf"}:  # Ignora extensiones no soportadas
        return []

    texto = _leer_documento(ruta)                           # Extrae el texto completo del archivo
    nombre = ruta.name                                      # Nombre completo del archivo (ej. "manual.pdf")
    encabezado_documento = re.sub(r"\.[^.]+$", "", nombre).strip()  # Nombre sin extensión para contexto
    subtitulo = "General"                                   # Subtítulo por defecto antes del primer encabezado
    secciones: list[tuple[str, list[str]]] = []             # Lista de tuplas (subtítulo, lista_de_bloques)

    if ruta.suffix.casefold() == ".pdf":
        encabezado_documento = re.sub(r"\.[^.]+$", "", nombre).strip()

    # Divide el texto justo antes de encabezados Markdown (#) o palabras clave legales (ARTÍCULO/CAPÍTULO)
    bloques = re.split(r"\n(?=#{1,3}\s+.+|(?:ARTÍCULO|Artículo|CAPÍTULO|Capítulo)\s+)", texto)
    contenido_actual: list[str] = []                        # Acumula párrafos de la sección activa

    for bloque in bloques:
        # Verifica si el bloque inicia con encabezado Markdown (#, ## o ###)
        coincidencia = re.match(
            r"^\s*(#{1,3})\s+(.+?)\s*$",
            bloque,
            flags=re.MULTILINE,
        )
        # Verifica si el bloque inicia con ARTÍCULO o CAPÍTULO
        coincide_articulo = re.match(
            r"^\s*((?:ARTÍCULO|Artículo|CAPÍTULO|Capítulo)\s+.+)",
            bloque,
        )
        if coincidencia:                                    # Si encontró un título Markdown:
            if contenido_actual:                            # Guarda la sección anterior si tenía contenido
                secciones.append((subtitulo, contenido_actual))
                contenido_actual = []
            subtitulo = coincidencia.group(2).strip()       # Actualiza el subtítulo activo
            resto = bloque[coincidencia.end():].strip()     # Toma el texto que sigue debajo del título
            if resto:
                contenido_actual.append(resto)
        elif coincide_articulo:                             # Si encontró un Artículo o Capítulo:
            if contenido_actual:                            # Guarda la sección anterior
                secciones.append((subtitulo, contenido_actual))
                contenido_actual = []
            subtitulo = coincide_articulo.group(1).strip()  # Usa el encabezado del artículo como subtítulo
            resto = bloque[coincide_articulo.end():].strip()
            if resto:
                contenido_actual.append(resto)
        else:                                               # Si es texto normal, lo agrega a la sección activa
            if bloque.strip():
                contenido_actual.append(bloque.strip())

    if contenido_actual:                                    # Guarda la última sección acumulada del documento
        secciones.append((subtitulo, contenido_actual))

    fragmentos: list[dict[str, str]] = []                   # Lista final de fragmentos estructurados
    contador = 0                                            # Contador secuencial para generar chunk_id únicos
    for subtitulo_seccion, bloques_seccion in secciones:
        texto_seccion = "\n\n".join(bloques_seccion).strip()
        if not texto_seccion:
            continue
        # Si la sección supera 250 palabras, la subdivide por párrafos completos
        piezas = (
            _subdividir_por_palabras(texto_seccion)
            if len(_palabras(texto_seccion)) > 250
            else [texto_seccion]
        )
        for pieza in piezas:
            contador += 1
            chunk_id = f"{ruta.name}-{contador:04d}"        # Incluye extensión para evitar colisiones entre formatos
            contenido_contextual = (                        # Inyecta documento y sección al inicio del texto
                f"[{encabezado_documento} - {subtitulo_seccion}]: {pieza.strip()}"
            )
            fragmentos.append({
                "nombre_archivo": nombre,
                "subtitulo": subtitulo_seccion,
                "chunk_id": chunk_id,
                "contenido": contenido_contextual,
                "texto_base": pieza.strip(),
                "ubicacion": subtitulo_seccion,
                "categoria": "documento",
            })
    return fragmentos


class RagStore:
    """
    Gestor central del almacén de conocimiento híbrido (ChromaDB + BM25 + Reranker).
    """

    def __init__(self) -> None:
        """Inicializa el manifiesto en disco, la colección Chroma y el índice BM25."""
        self.documentos: list[dict[str, Any]] = []          # Lista en memoria de todos los fragmentos
        self._bm25 = None                                   # Instancia del buscador léxico BM25Okapi
        self._coleccion = None                              # Colección persistente de ChromaDB
        self._reranker = None                               # Modelo Cross-Encoder (cargado bajo demanda)
        self._cargar()                                      # Carga fragmentos previos desde atenea_rag.json
        self._inicializar_chroma()                          # Conecta con la base vectorial local ChromaDB
        self._construir_bm25()                              # Construye el índice léxico BM25 en memoria

    def _cargar(self) -> None:
        """Carga los fragmentos guardados previamente desde el archivo JSON local."""
        if not RAG_DATA_PATH.is_file():                     # Si aún no existe el manifiesto, inicia vacío
            return
        try:
            datos = json.loads(RAG_DATA_PATH.read_text(encoding="utf-8"))
            self.documentos = datos if isinstance(datos, list) else datos.get("documentos", [])
        except (json.JSONDecodeError, OSError):
            self.documentos = []

    def _guardar_manifesto(self) -> None:
        """Guarda de forma atómica el inventario completo de fragmentos en JSON."""
        RAG_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)  # Crea la carpeta ./data si no existe
        temporal = RAG_DATA_PATH.with_suffix(".tmp")        # Escribe primero en archivo temporal
        temporal.write_text(
            json.dumps({"documentos": self.documentos}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temporal.replace(RAG_DATA_PATH)                     # Reemplaza el archivo final sin riesgo de corrupción

    def _inicializar_chroma(self) -> None:
        """Abre o crea la colección vectorial persistente en ChromaDB."""
        try:
            import chromadb                                 # Importa ChromaDB
        except ImportError as error:
            raise RuntimeError(
                "Falta chromadb. Instala las dependencias RAG antes de iniciar Atenea."
            ) from error
        cliente = chromadb.PersistentClient(path=str(CHROMA_PATH))  # Conecta a la carpeta local ./chroma_db
        self._coleccion = cliente.get_or_create_collection(
            name="atenea_conocimiento",
            metadata={"hnsw:space": "cosine"},              # Configura similitud coseno para los vectores
        )

    def _embedding_ollama(self, textos: list[str]) -> list[list[float]]:
        """Calcula vectores numéricos (embeddings) usando Ollama localmente."""
        respuesta = ollama.embed(model=EMBEDDING_MODEL, input=textos)  # Solicita embeddings a Ollama
        embeddings = getattr(respuesta, "embeddings", None)
        if embeddings is None:
            embeddings = respuesta.get("embeddings") if isinstance(respuesta, dict) else None
        if not embeddings:
            raise RuntimeError(
                f"No se pudieron generar embeddings con {EMBEDDING_MODEL}."
            )
        return embeddings

    def _sincronizar_chroma(
        self,
        fragmentos: list[dict[str, Any]] | None = None,
    ) -> None:
        """Inserta o actualiza en ChromaDB solo los fragmentos indicados.

        Si no se indican fragmentos, sincroniza el manifiesto completo. El flujo
        normal de ingesta pasa únicamente los fragmentos nuevos para evitar
        recalcular embeddings que ya se almacenaron.
        """
        fragmentos_a_sincronizar = (
            self.documentos if fragmentos is None else fragmentos
        )
        if not fragmentos_a_sincronizar:
            return
        ids = [documento["chunk_id"] for documento in fragmentos_a_sincronizar]
        contenidos = [
            documento["contenido"] for documento in fragmentos_a_sincronizar
        ]
        metadatos = [
            {
                "nombre_archivo": documento["nombre_archivo"],
                "subtitulo": documento["subtitulo"],
                "chunk_id": documento["chunk_id"],
                "categoria": documento.get("categoria", "general"),
                "ubicacion": documento.get("ubicacion", ""),
            }
            for documento in fragmentos_a_sincronizar
        ]
        embeddings = self._embedding_ollama(contenidos)     # Genera los vectores de cada fragmento
        self._coleccion.upsert(                             # Guarda vectores, textos y metadatos en ChromaDB
            ids=ids,
            embeddings=embeddings,
            documents=contenidos,
            metadatas=metadatos,
        )

    def _construir_bm25(self) -> None:
        """Construye el índice léxico BM25Okapi sobre los fragmentos tokenizados."""
        try:
            from rank_bm25 import BM25Okapi                 # Importa el algoritmo BM25
        except ImportError as error:
            raise RuntimeError(
                "Falta rank_bm25. Instala las dependencias RAG antes de iniciar Atenea."
            ) from error
        if self.documentos:
            corpus = [_tokens(documento["contenido"]) for documento in self.documentos]
            self._bm25 = BM25Okapi(corpus)                  # Indexa las frecuencias de términos del corpus

    def agregar_fragmentos(
        self,
        fragmentos: Iterable[dict[str, str]],
        categoria: str = "general",
    ) -> int:
        """
        Incorpora fragmentos nuevos evitando duplicados y sincroniza ambos índices.

        Args:
            fragmentos (Iterable[dict]): Fragmentos generados por `fragmentar_documento`.
            categoria (str): Etiqueta temática asignada.

        Returns:
            int: Cantidad de fragmentos nuevos agregados.
        """
        fragmentos_nuevos = list(fragmentos)
        ids_existentes = {documento["chunk_id"] for documento in self.documentos}
        fragmentos_agregados: list[dict[str, Any]] = []

        for fragmento in fragmentos_nuevos:
            chunk_id = fragmento["chunk_id"]
            if chunk_id in ids_existentes:                  # Omite fragmentos ya indexados previamente
                continue
            documento = dict(fragmento)
            documento["categoria"] = categoria
            self.documentos.append(documento)
            fragmentos_agregados.append(documento)
            ids_existentes.add(chunk_id)

        if fragmentos_agregados:                            # Solo persiste e indexa si hubo cambios reales
            self._guardar_manifesto()
            self._sincronizar_chroma(fragmentos_agregados)
            self._construir_bm25()
        return len(fragmentos_agregados)

    def agregar_conocimiento(
        self,
        titulo: str,
        contenido: str,
        categoria: str,
    ) -> int:
        """
        Guarda información dictada por el usuario como archivo Markdown y la indexa.

        Args:
            titulo (str): Título del apunte dictado.
            contenido (str): Cuerpo del conocimiento.
            categoria (str): Categoría temática.

        Returns:
            int: Cantidad de fragmentos nuevos indexados.
        """
        nombre_archivo = f"{titulo.strip()}.md"
        texto = f"# {titulo.strip()}\n\n{contenido.strip()}"
        ruta_temporal = DOCUMENT_PATH / nombre_archivo
        ruta_temporal.parent.mkdir(parents=True, exist_ok=True)
        ruta_temporal.write_text(texto, encoding="utf-8")   # Guarda el conocimiento en formato Markdown
        fragmentos = fragmentar_documento(ruta_temporal)    # Fragmenta siguiendo la misma estructura
        for fragmento in fragmentos:
            fragmento["nombre_archivo"] = nombre_archivo
        return self.agregar_fragmentos(fragmentos, categoria)

    def indexar_documentos_en_carpeta(self) -> int:
        """
        Escanea recursivamente `DOCUMENT_PATH` e indexa todos los PDF, MD y TXT.

        Returns:
            int: Total de nuevos fragmentos incorporados.
        """
        if not DOCUMENT_PATH.is_dir():                      # Si la carpeta no existe aún, retorna 0
            return 0
        agregados = 0
        for ruta in sorted(DOCUMENT_PATH.rglob("*")):       # Recorre todos los archivos y subcarpetas
            if ruta.is_file() and ruta.suffix.casefold() in {".md", ".txt", ".pdf"}:
                fragmentos = fragmentar_documento(ruta)
                agregados += self.agregar_fragmentos(fragmentos)
        return agregados

    def _recuperar_bm25(self, pregunta: str, limite: int = 8) -> list[str]:
        """Recupera los `limite` IDs con mayor coincidencia exacta de palabras."""
        if self._bm25 is None or not self.documentos:
            return []
        puntajes = self._bm25.get_scores(_tokens(pregunta)) # Calcula relevancia BM25 frente a cada fragmento
        posiciones = sorted(
            range(len(puntajes)),
            key=lambda indice: puntajes[indice],
            reverse=True,
        )
        return [
            self.documentos[indice]["chunk_id"]
            for indice in posiciones[:limite]
        ]

    def _recuperar_vector(self, pregunta: str, limite: int = 8) -> list[str]:
        """Recupera los `limite` IDs más cercanos semánticamente en ChromaDB."""
        if self._coleccion is None:
            return []
        embedding = self._embedding_ollama([pregunta])[0]   # Vectoriza la pregunta del usuario
        respuesta = self._coleccion.query(                  # Consulta vecinos más cercanos en ChromaDB
            query_embeddings=[embedding],
            n_results=min(limite, max(1, len(self.documentos))),
        )
        return respuesta.get("ids", [[]])[0]

    def _rrf(
        self,
        ids_bm25: list[str],
        ids_vector: list[str],
    ) -> list[dict[str, Any]]:
        """
        Combina los rankings de BM25 y ChromaDB usando Reciprocal Rank Fusion (RRF).

        Fórmula aplicada: `score = 1 / (60 + rango_bm25) + 1 / (60 + rango_vector)`.
        Esto evita mezclar escalas numéricas incompatibles y premia fragmentos
        que aparecen bien posicionados en ambos motores.

        Args:
            ids_bm25 (list[str]): IDs ordenados por BM25.
            ids_vector (list[str]): IDs ordenados por similitud vectorial.

        Returns:
            list[dict[str, Any]]: Los 6 mejores candidatos fusionados.
        """
        puntajes: dict[str, float] = {}
        for posicion, chunk_id in enumerate(ids_bm25, start=1):
            puntajes[chunk_id] = puntajes.get(chunk_id, 0.0) + 1.0 / (60 + posicion)
        for posicion, chunk_id in enumerate(ids_vector, start=1):
            puntajes[chunk_id] = puntajes.get(chunk_id, 0.0) + 1.0 / (60 + posicion)

        por_id = {documento["chunk_id"]: documento for documento in self.documentos}
        candidatos = [
            {
                **por_id[chunk_id],
                "score_rrf": puntaje,
            }
            for chunk_id, puntaje in puntajes.items()
            if chunk_id in por_id
        ]
        candidatos.sort(key=lambda candidato: candidato["score_rrf"], reverse=True)
        return candidatos[:6]                               # Conserva los 6 mejores para el Cross-Encoder

    def _rerank(
        self,
        pregunta: str,
        candidatos: list[dict[str, Any]],
        top_k: int = 3,
    ) -> list[dict[str, Any]]:
        """
        Reordena los 6 candidatos evaluando directamente cada par (pregunta, texto).

        Utiliza un Cross-Encoder local y transforma el puntaje crudo (logit) a
        una probabilidad entre 0 y 1 mediante la función sigmoide.

        Args:
            pregunta (str): Consulta original del usuario.
            candidatos (list[dict]): Candidatos preseleccionados por RRF.
            top_k (int): Número final de fragmentos a devolver.

        Returns:
            list[dict[str, Any]]: Los `top_k` fragmentos ordenados por precisión real.
        """
        if not candidatos:
            return []
        try:
            from sentence_transformers import CrossEncoder    # Importa CrossEncoder bajo demanda
        except ImportError as error:
            raise RuntimeError(
                "Falta sentence-transformers para el reranking Cross-Encoder."
            ) from error

        if self._reranker is None:                          # Carga el modelo en memoria solo la primera vez
            try:
                self._reranker = CrossEncoder(
                    RERANK_MODEL,
                    local_files_only=True,
                )
            except Exception:
                self._reranker = CrossEncoder(RERANK_MODEL)
        pares = [                                           # Arma pares (pregunta, contenido_fragmento)
            (pregunta, candidato["contenido"])
            for candidato in candidatos
        ]
        puntajes = self._reranker.predict(pares)            # Evalúa relevancia conjunta de cada par
        rerankeados = []
        for candidato, puntaje in zip(candidatos, puntajes):
            valor = float(puntaje)
            if -20.0 <= valor <= 20.0:                      # Convierte logit a escala [0, 1] con sigmoide
                valor = 1.0 / (1.0 + math.exp(-valor))
            resultado = dict(candidato)
            resultado["score"] = round(valor, 4)
            rerankeados.append(resultado)
        rerankeados.sort(key=lambda resultado: resultado["score"], reverse=True)
        return rerankeados[:max(1, min(int(top_k), 20))]

    def buscar(self, pregunta: str, top_k: int = 3) -> list[dict[str, Any]]:
        """
        Ejecuta la búsqueda híbrida completa y aplica la compuerta de abstención.

        Args:
            pregunta (str): Consulta en lenguaje natural.
            top_k (int): Cantidad máxima de resultados finales (por defecto 3).

        Returns:
            list[dict[str, Any]]: Fragmentos con texto, fuente, subtítulo y score,
            o lista vacía `[]` si ningún fragmento supera `RAG_THRESHOLD`.
        """
        if not self.documentos:
            return []
        ids_bm25 = self._recuperar_bm25(pregunta, 8)        # Paso 1: Recuperación léxica
        ids_vector = self._recuperar_vector(pregunta, 8)    # Paso 2: Recuperación semántica
        candidatos = self._rrf(ids_bm25, ids_vector)        # Paso 3: Fusión RRF (top 6)
        finales = self._rerank(pregunta, candidatos, top_k=top_k)  # Paso 4: Reranking (top_k)
        # Paso 5: Compuerta de abstención si la confianza máxima es menor al umbral
        if not finales or finales[0]["score"] < RAG_THRESHOLD:
            return []
        return [
            {
                "texto": resultado["contenido"],
                "fuente": resultado["nombre_archivo"],
                "ubicacion": resultado["ubicacion"],
                "subtitulo": resultado["subtitulo"],
                "chunk_id": resultado["chunk_id"],
                "score": resultado["score"],
            }
            for resultado in finales
        ]