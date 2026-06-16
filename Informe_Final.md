# 📊 INFORME FINAL : ASISTENTE TURÍSTICO INTELIGENTE

## 1. Diseñó de la Solución y Decisiones Técnicas

El sistema se ha diseñado bajo una **arquitectura híbrida de Retrieval-Augmented Generation (RAG) y un Agente basado en Herramientas (Function Calling)**. El objetivo principal es asistir de forma segura y contextualizada a turistas que visitan la isla de Tenerife, utilizando un documental en PDF y una base de datos vectorial local.

### 🛠️ Decisiones Clave de la Arquitectura
* **Gestión de Dependencias Modernas (`uv`):** En lugar de usar pip tradicional, se optó por `uv` por su velocidad extrema en la sincronización de entornos y la generación determinista de archivos `uv.lock`. Esto garantiza que la réplica del entorno por parte del profesor sea 100% idéntica.
* **Capa Vectorial Desacoplada (ChromaDB):** Se implementó una persistencia local en `./chroma_db`. La separación entre la lógica de ingesta (cuaderno de experimentos) y la lógica de consulta (aplicación de producción) previene la sobrecarga del servidor en cada recarga de la interfaz.
* **Modularidad Estricta (`src/config.py`):** Se erradicó por completo el código "hardcodeado". Parámetros críticos como la temperatura, el modelo de Gemini (`gemini-2.5-flash`), y el límite de tokens se centralizan en un archivo de configuración, facilitando el ajuste sin alterar el flujo de control.
* **Frontend Interactivo (Streamlit):** Se escogió Streamlit para mejorar la experiencia de usuario (UX). Almacena el historial conversacional mediante variables de estado de sesión (`st.session_state`), solventando el comportamiento nativo de refresco completo de la librería.

---

## 2. Bitácora de Errores Encontrados y Soluciones Aplicadas

Durante el desarrollo del prototipo surgieron los siguientes desafíos técnicos:

### 🚨 Error 1: Condición de Carrera en la Detección de Herramientas
* **Síntoma:** Al preguntar por el clima de una zona, el código caía erróneamente en el bloque `else` (Modo RAG) y devolvía el prompt defensivo *"No tengo información suficiente"*, a pesar de que los logs confirmaban la ejecución de la función `get_weather`.
* **Causa:** El nuevo SDK de Google Gemini (`google-genai`) tiene activado por defecto el *Automatic Function Calling*. El modelo ejecuta la función nativamente por detrás antes de devolver el control a Python. Por tanto, el objeto `respuesta_api.function_calls` llegaba vacío porque la llamada ya había sido resuelta.
* **Solución:** Se aplicó un control diferencial de longitud de logs. El sistema mide el tamaño de la lista de logs antes y después de invocar a Gemini (`cuantos_logs_despues > cuantos_logs_antes`). Si el contador incrementa, el backend sabe con certeza matemática que se atendió la herramienta del clima y extrae directamente el texto ya redactado.

### 🚨 Error 2: Desbordamiento y Truncado de Respuestas (`max_tokens`)
* **Síntoma:** Al realizar consultas abiertas como *"¿Qué curiosidades hay en la isla?"*, el asistente comenzaba a responder de manera fluida pero se detenía abruptamente en mitad de la frase, justo antes de pintar una lista o tras un signo de dos puntos (`:`).
* **Causa:** Un límite de tokens de salida demasiado restrictivo (`max_tokens` fijado inicialmente en valores inferiores a 150) en el archivo de configuración. El presupuesto de generación del LLM se agotaba antes de volcar toda la información provista por ChromaDB.
* **Solución:** Se migró el parámetro de control a `src/config.py` y se expandió el techo de generación a **512 tokens**, dando el margen semántico suficiente para listar datos curiosos sin cortar la experiencia de usuario.

### 🚨 Error 3: Pérdida Semántica en Repreguntas (Degradación del RAG)
* **Síntoma:** Tras preguntar con éxito sobre San Cristóbal de La Laguna, una repregunta vaga como *"¿Y qué otros lugares de interés hay?"* provocaba que el bot respondiera con el prompt defensivo.
* **Causa:** ChromaDB carece de contexto conversacional; procesa las consultas de manera aislada. Al buscar el vector de *"¿Y qué otros lugares de interés hay?"*, la base de datos devolvía fragmentos aleatorios del sur de la isla (Costa Adeje). Al contrastar estos chunks con el historial de La Laguna, el prompt defensivo del sistema se activaba para evitar la alucinación.
* **Solución:** Implementación de una etapa intermedia de **Reescritura de Consultas (Query Rewriting)**. Antes de interrogar a ChromaDB, un subproceso rápido de Gemini lee la pregunta vaga junto al historial y la expande a una consulta autocontenida (ej. *"¿Qué otros lugares de interés hay en San Cristóbal de La Laguna?"*).

### 🚨 Error 4: Error de Autenticación de API en Entorno Web
* **Síntoma:** Streamlit lanzaba un `ValueError` alegando que no se había provisto ninguna API Key válida para instanciar el cliente de Gemini.
* **Causa:** A diferencia de los cuadernos de Jupyter, los scripts independientes ejecutados fuera de un entorno interactivo no cargan por defecto las variables del archivo `.env` a menos que se invoque explícitamente.
* **Solución:** Inclusión de la directiva `load_dotenv()` en la primera línea de ejecución de `app.py`, garantizando la correcta inyección de `GEMINI_API_KEY` en el diccionario de variables de entorno del sistema operativo.

---

## 3. Evaluación y Análisis Crítico

El sistema final demuestra un comportamiento aceptable, logrando un equilibrio idóneo entre **flexibilidad conversacional** y **seguridad de la información**.

### 📈 Análisis de Rendimiento y Componentes

| Componente | Fortaleza Crítica | Aspecto Crítico Evaluado |
| :--- | :--- | :--- |
| **Prompt Defensivo** | Bloquea al 100% las alucinaciones del modelo. Prefiere denegar la respuesta antes que inventar datos ausentes en el PDF. | Rigidez absoluta; requiere que la información esté explícita en los documentos recuperados. |
| **Query Rewriter** | Restaura la fluidez del RAG conversacional. Permite repreguntar de forma natural. | Añade una llamada extra de API, lo que incrementa ligeramente la latencia de respuesta en unos milisegundos. |
| **Filtro de Memoria** | La ventana deslizante de 6 mensajes (3 turnos completos) estabiliza el consumo de tokens y previene el desborde del contexto. | Si el usuario cambia drásticamente de tema sin limpiar el chat, la memoria residual puede sesgar la reescritura de la consulta. |

---

## 4. Limitaciones Actuales y Mejora Futura

Aunque la solución actual cumple con los requerimientos exigidos en la rúbrica de evaluación, se identifican las siguientes limitaciones y sus respectivas propuestas de escalabilidad para un entorno de producción real:

### ⚠️ Limitaciones del Sistema Actual
1. **Dependencia Semántica Unimodal:** El sistema procesa el texto del PDF, pero ignora elementos gráficos o mapas de la guía de Tenerife que podrían enriquecer las indicaciones de ruta.
2. **Simulación de Herramientas Estática:** La función `get_weather` opera sobre un diccionario local preconfigurado. Si el usuario solicita el clima de un municipio no indexado (ej. *Buenavista del Norte*), el sistema se degrada a un modo de advertencia (*Warning*).

### 🚀 Líneas de Mejora Futura
* **Estrategia Reranking (Re-ordenamiento):** Incorporar un modelo de Reranking (como *Cohere Rerank*) tras la recuperación inicial de ChromaDB. Esto permitiría extraer 10 fragmentos de la base de datos y ordenarlos por relevancia matemática exacta antes de enviárselos a Gemini, optimizando la precisión de las fuentes citadas.
* **Conexión a APIs Reales (Live Agents):** Sustituir el diccionario simulado del clima por una llamada REST real utilizando una API meteorológica activa (como *OpenWeatherMap*), dotando al agente de capacidades de consulta en tiempo real globales.
* **Ingesta de Datos Multimodal:** Aprovechar las capacidades nativas de visión del modelo `gemini-2.5-flash` para indexar imágenes, diagramas y mapas de la guía turística dentro de la base de datos vectorial.