"""Configuración central (settings) leída desde variables de entorno / .env.

Compartida por todos los microservicios. Usa pydantic-settings. Todos los
campos tienen un valor por defecto razonable para que un servicio pueda
arrancar en desarrollo aunque falte parte del .env; en producción (Docker)
las variables llegan por el entorno del contenedor.
"""
from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# shared/db/core/config.py -> parents[3] = raíz del repo (indagata/)
_PROJECT_ROOT = Path(__file__).resolve().parents[3]


class AppSettings(BaseSettings):
    """Configuración de la aplicación. Lee del entorno y de un archivo .env."""

    # ── App ────────────────────────────────────────────────────────────────
    APP_NAME: str = "Indagata"
    APP_ENV: str = "development"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"

    # ── Base de datos PostgreSQL ─────────────────────────────────────────────
    POSTGRES_DB: str = "indagata_db"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432

    # ── Ollama (LLM local) ───────────────────────────────────────────────────
    OLLAMA_HOST: str = "http://localhost:11434"
    # Ventana de contexto de TODOS los servicios que llaman a Ollama (chat, análisis, conocimiento, metadatos): si
    # uno pide otra, Ollama recarga el modelo. 4096 venía del 3B en una GPU de 4 GiB; los presupuestos de texto del
    # chat (catálogos de la interpretación, contexto del juez) crecen en la misma proporción (`escala_contexto`).
    OLLAMA_NUM_CTX: int = 4096
    OLLAMA_MODEL: str = "llama3.2:3b"  # 30 nov: el 3B es el modelo de trabajo (el 8B decidió mejor en la evaluación del 25 nov: 84.2 % vs 78.9 %)

    # ── ChromaDB (vector store) ──────────────────────────────────────────────
    CHROMA_PATH: str = "chromadb/data"
    # Conexión al servidor Chroma (contenedor). En local apunta a localhost; en
    # Docker, docker-compose.yml inyecta CHROMA_HOST=chromadb.
    CHROMA_HOST: str = "localhost"
    CHROMA_PORT: int = 8008
    # Modelo de embeddings multilingüe (sentence-transformers). 768 dimensiones.
    EMBEDDING_MODEL: str = "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"
    # Colecciones de ChromaDB.
    CHROMA_COLLECTION_INSTRUMENTOS: str = "instrumentos"
    CHROMA_COLLECTION_KPIS: str = "kpis"
    # Colección del resumen del instrumento (original + metadatos clave) para la
    # búsqueda semántica de KPIs.
    CHROMA_COLLECTION_SUMMARY: str = "summary_instrument"

    # ── Almacenamiento de archivos ───────────────────────────────────────────
    RAW_PATH: str = "storage/raw"
    JSON_PATH: str = "storage/json"
    SAV_PATH: str = "storage/sav"
    CLEAN_PATH: str = "storage/clean"
    TEMP_PATH: str = "storage/temp"

    # ── Seguridad / JWT ──────────────────────────────────────────────────────
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    # Orígenes que el navegador puede usar para llamar a los servicios (CORS), separados
    # por comas. En el servidor la página y la API comparten dominio (Caddy), así que no
    # hace falta agregarlo; en desarrollo el frontend corre en el 3000 (o el 8080 de Vite).
    CORS_ORIGENES: str = "http://localhost:3000,http://127.0.0.1:3000,http://localhost:8080"

    @property
    def escala_contexto(self) -> float:
        """OLLAMA_NUM_CTX respecto de 4096, la ventana con la que se midieron los presupuestos de texto."""
        return max(1.0, self.OLLAMA_NUM_CTX / 4096)

    @property
    def cors_origenes(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGENES.split(",") if o.strip()]

    # ── URLs de los microservicios ───────────────────────────────────────────
    INSTRUMENT_SERVICE_URL: str = "http://localhost:8001"
    ANALYSIS_SERVICE_URL: str = "http://localhost:8002"
    # Autoridad de archivos y del índice vectorial. En Docker, docker-compose.yml
    # inyecta http://storage-service:8004.
    STORAGE_SERVICE_URL: str = "http://localhost:8004"
    CLEANING_SERVICE_URL: str = "http://localhost:8007"
    KNOWLEDGE_SERVICE_URL: str = "http://localhost:8009"

    # ── metadata-service ─────────────────────────────────────────────────────
    # Si es True, la propuesta de metadatos pide a Ollama los campos que las
    # heurísticas no lograron inferir (con degradación grácil si no responde).
    METADATA_USAR_LLM: bool = True
    METADATA_LLM_TIMEOUT: float = 60.0

    # ── Búsqueda semántica de KPIs ───────────────────────────────────────────
    KPI_SEARCH_TOP_K: int = 5
    KPI_SEARCH_MIN_SCORE: float = 0.30

    # ── Asociación de KPIs por unidades del perfil semántico (analysis-service) ──
    # score = PESO_GENERAL·g + PESO_PREGUNTAS·p + PESO_COBERTURA·c, donde g es la
    # similitud perfil general↔KPI, p la media de las 3 preguntas más parecidas y
    # c = min(1, preguntas con similitud ≥ UMBRAL_EVIDENCIA / 3).
    KPI_PESO_GENERAL: float = 0.45
    KPI_PESO_PREGUNTAS: float = 0.45
    KPI_PESO_COBERTURA: float = 0.10
    KPI_UMBRAL_EVIDENCIA: float = 0.45  # calibrado con instrumentos reales (scripts/comparar_kpis.py)
    KPI_MAX_PROPUESTAS: int = 8
    # Justificación breve por KPI con el LLM (Ollama); si falla, plantilla determinística.
    KPI_JUSTIFICAR_LLM: bool = True
    KPI_LLM_TIMEOUT: float = 30.0

    # ── Chat RAG ─────────────────────────────────────────────────────────────
    # Similitud coseno mínima para que un fragmento entre al contexto del LLM.
    # Si ninguno la alcanza, el chat responde que no tiene información
    # relacionada en lugar de dejar que el modelo improvise. Calibrado con 30
    # instrumentos: preguntas sin relación ≤ 0.30, relacionadas 0.60–0.77. Subido a 0.70 el 10 nov a pedido del
    # equipo: con 0.65 se respondió «¿qué estrategias usan para mejorar su rendimiento?» con un instrumento que no
    # trata de eso. Ningún fragmento por debajo entra a la respuesta (ni de relleno).
    # Bajado a 0.65 el mismo día: 0.70 dejaba fuera preguntas relacionadas (0.60–0.77).
    # 25 nov: 0.55, calibrado con el conjunto de DESARROLLO del banco v1 (tools/rag/evaluacion/resultados/calibracion_*):
    # el mayor número de decisiones correctas sin aceptaciones falsas (25/31 con respuesta aceptadas contra 22/31 con
    # 0.65; 0 de 3 sin respuesta). El caso que motivó 0.70 (la ficha a 0.67) ya lo frena la regla de textos generales.
    RAG_MIN_SCORE: float = 0.55
    # Un «hallazgo» (patrones de todo el instrumento) sobre un TEMA solo se calcula si algún fragmento del alcance pasa
    # este valor; si no, «sin información». Se queda en 0.65, el valor con el que se corrigió la consulta 122 (10 nov:
    # «¿qué estrategias usan para mejorar su rendimiento?», 0.6459, con un instrumento que no trata eso).
    RAG_HALLAZGO_MIN_SCORE: float = 0.65
    # Dominio acotado (visualization-service/services/dominio.py). Zona gris: similitud
    # en [RAG_MIN_SCORE, RAG_ZONA_GRIS_MAX) sin que una regla decida; ahí un clasificador
    # con Ollama (JSON, temperatura 0) decide si la pregunta es del dominio. Medido en la
    # auditoría: «poema sobre motivación» 0.58, «nombre de R0017» 0.48 (los resuelven las
    # reglas), preguntas del acervo 0.60–0.70.
    RAG_ZONA_GRIS_MAX: float = 0.50
    # Sin fragmentos y con similitud máxima (acervo, glosario, ayuda y KPIs) por debajo
    # de esto, la pregunta es ajena al dominio y recibe el mensaje de «fuera» con
    # ejemplos; entre este valor y RAG_MIN_SCORE, el de «sin información». Auditoría:
    # «¿quién ganó el mundial?» 0.25; preguntas sin relación ≤ 0.30.
    RAG_FUERA_MAX: float = 0.30
    # Búsqueda híbrida (visualization-service/services/hibrida.py, 11 nov): a la búsqueda por significado (Chroma) se
    # suma la de palabras (texto completo de Postgres) y se combinan con RRF. Un fragmento también llega a la respuesta
    # si contiene al menos RAG_MIN_COBERTURA de las palabras con contenido de la pregunta (y 2 o más), aunque su
    # similitud no alcance RAG_MIN_SCORE: el embedding ubica mal preguntas casi literales.
    RAG_HIBRIDA: bool = True
    RAG_MIN_COBERTURA: float = 0.75
    RAG_LEXICOS_MAX: int = 40
    # Métricas automáticas por respuesta (visualization-service/services/evaluacion.py):
    # fidelidad, relevancia y precisión del contexto, en segundo plano, con un juez local.
    RAG_METRICAS: bool = True
    # Métricas bajo demanda (28 oct): se calculan solo cuando la persona abre la evaluación de una respuesta. El juez
    # y el redactor no caben juntos en una GPU de 4 GiB; evaluar cada respuesta en segundo plano recargaba el modelo
    # y la pregunta siguiente pasaba de 4–8 s a 31–38 s. False = evaluar todas en segundo plano, como antes.
    RAG_METRICAS_BAJO_DEMANDA: bool = True
    RAG_JUEZ_MODELO: str = ""  # vacío = OLLAMA_MODEL; cámbialo por un juez más grande cuando haya
    # Juez externo Claude Fable 5.2 (visualization-service/services/juez_fable.py, 11 nov): evalúa CADA respuesta en
    # segundo plano con seis métricas tipo RAGAS (precisión y recuerdo del contexto, fidelidad, relevancia,
    # sensibilidad al ruido y corrección factual). Corre en la API de Anthropic, no en la GPU local, así que no frena
    # el chat. Sin ANTHROPIC_API_KEY la evaluación queda «omitida» con el motivo.
    ANTHROPIC_API_KEY: str = ""
    RAG_JUEZ_FABLE: bool = True
    # False (por defecto): cada respuesta queda «pendiente» y el juez solo corre cuando alguien pulsa «Evaluar» en el
    # panel o se llama POST /rag/consultas/{id}/metricas?juez=claude-fable-5-2. True: evalúa cada respuesta sola, lo
    # que cuesta ~0.16 USD por respuesta (pruebas automáticas incluidas) y envía el contexto a la API de Anthropic.
    RAG_JUEZ_FABLE_AUTOMATICO: bool = False
    RAG_JUEZ_FABLE_MODELO: str = "claude-fable-5-2"
    RAG_JUEZ_FABLE_ESFUERZO: str = "low"  # low | medium | high | xhigh | max (referencia y veredictos); 25 nov: high → medium; 30 nov: medium → low (el razonamiento se cobra como salida, ~80 % del costo)
    RAG_JUEZ_FABLE_AMPLIADO: int = 6  # 30 nov: 12 → 6 (menos entrada); fragmentos extra de Chroma (sin umbral) para la respuesta de referencia
    RAG_JUEZ_FABLE_CONCURRENCIA: int = 2  # evaluaciones simultáneas
    RAG_CLASIFICADOR_LLM: bool = True
    RAG_CLASIFICADOR_MODELO: str = ""  # vacío = OLLAMA_MODEL
    # Consultas con filtro («los que sí reprobaron…»): si las reglas no hallan la
    # condición, Ollama la propone y se valida contra el catálogo del documento.
    RAG_FILTRO_LLM: bool = True
    # Etapa de interpretación del chat (visualization-service/services/interpretacion.py): el LLM convierte la
    # pregunta en un plan JSON validado contra el catálogo del instrumento. Vacío = OLLAMA_MODEL.
    RAG_INTERPRETACION_LLM: bool = True
    RAG_INTERPRETACION_MODELO: str = ""
    # Temperatura de la REDACCIÓN del chat (la interpretación, los clasificadores y el juez van en 0). 0.2 desde el
    # inicio; configurable para un experimento aparte (0 / 0.2 / 0.7). No se mueve al comparar modelos.
    RAG_TEMPERATURA_REDACCION: float = 0.2
    # Fragmentos del RAG: tope por instrumento y mínimo de fragmentos por consulta (0 = el que pide la página, 6).
    RAG_FRAGMENTOS_POR_INSTRUMENTO: int = 3
    # Hilo de la conversación: mensajes previos que ve la interpretación (plan) y la redacción (respuesta).
    RAG_HISTORIAL_INTERPRETACION: int = 4
    RAG_HISTORIAL_REDACCION: int = 2
    RAG_TOP_K_MINIMO: int = 0
    # Caché de respuestas: una pregunta idéntica (mismo alcance, versiones vigentes,
    # contexto y modelo) se responde con la guardada sin llamar a Ollama. 0 = sin caché.
    RAG_CACHE_HORAS: float = 24
    # Noticias del panel del chat (visualization-service/services/noticias.py): fuentes
    # RSS de config/noticias.yaml; con NOTICIAS_API_KEY se usa además GNews.
    NOTICIAS_API_KEY: str = ""
    NOTICIAS_CACHE_MIN: int = 60

    model_config = SettingsConfigDict(
        # Ruta absoluta al .env de la raíz del repo, para que se encuentre sin
        # importar desde qué carpeta se arranque el servicio (local o Docker).
        env_file=(str(_PROJECT_ROOT / ".env"), ".env"),
        case_sensitive=True,
        extra="ignore",
    )

    # ── Rutas derivadas (absolutas desde la raíz del repo) ───────────────────
    @property
    def PROJECT_ROOT(self) -> Path:
        return _PROJECT_ROOT

    @property
    def DATABASE_URL(self) -> str:
        return (
            f"postgresql+psycopg://"
            f"{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}"
            f"/{self.POSTGRES_DB}"
        )

    def _abs(self, rel: str) -> Path:
        p = Path(rel)
        return p if p.is_absolute() else _PROJECT_ROOT / rel.lstrip("/\\")

    @property
    def raw_path_abs(self) -> Path:
        return self._abs(self.RAW_PATH)

    @property
    def json_path_abs(self) -> Path:
        return self._abs(self.JSON_PATH)

    @property
    def sav_path_abs(self) -> Path:
        return self._abs(self.SAV_PATH)

    @property
    def clean_path_abs(self) -> Path:
        return self._abs(self.CLEAN_PATH)

    @property
    def temp_path_abs(self) -> Path:
        return self._abs(self.TEMP_PATH)

    @property
    def chroma_path_abs(self) -> Path:
        return self._abs(self.CHROMA_PATH)


settings = AppSettings()
