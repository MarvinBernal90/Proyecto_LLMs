# 🏝️ Asistente Turístico Inteligente - Guía de Tenerife (RAG + Clima)

¡Bienvenido al repositorio del **Asistente Conversacional para la Guía de Tenerife**! Este proyecto implementa un sistema de **Retrieval-Augmented Generation (RAG)** capaz de responder preguntas sobre una guía turística en formato PDF, mantener el hilo de la conversación con memoria a corto plazo, reescribir consultas ambiguas y consultar el clima actual mediante herramientas externas (*Function Calling*).

Todo el sistema está empaquetado en una interfaz web, visual e interactiva construida con **Streamlit**.

---

## 🚀 Características Principales (Por Fases)

El proyecto se ha desarrollado siguiendo una arquitectura modular dividida en los siguientes hitos:

* **Fase 1 y 2: Ingesta y Procesamiento de Datos:** Segmentación (*chunking*) inteligente del PDF de la guía turística y extracción de metadatos (páginas, fuentes).
* **Fase 3: Almacenamiento Vectorial:** Indexación de los fragmentos en una base de datos local **ChromaDB** utilizando embeddings vectoriales.
* **Fase 4: RAG Defensivo:** Diseño de un prompt con instrucciones del sistema estrictas para evitar alucinaciones, obligando al modelo a citar sus fuentes explícitamente (`📍 Fuentes utilizadas`).
* **Fase 5: Diálogo Multiturno con Ventana Deslizante:** Implementación de memoria conversacional que retiene los últimos $N$ intercambios para optimizar el límite de tokens de la API.
* **Fase 5: Optimización de Consultas (*Query Rewriting*):** Uso intermedio del LLM para reescribir preguntas de seguimiento vagas (ej. *"¿cómo llego ahí?"*) y evitar fallos semánticos en el recuperador.
* **Fase 6: Function Calling y Logs:** Integración de la herramienta simulada `get_weather` para proveer el clima en tiempo real, guardando un registro persistente de auditoría (*logs*).
* **Fase 7: Interfaz Gráfica:** Frontend interactivo estilo ChatGPT desarrollado con Streamlit.

---

## 📁 Estructura del Proyecto

El repositorio sigue una organización limpia y modular, separando la configuración de la interfaz de usuario:

```text
├── chroma_db/               # Base de datos vectorial local (Ignorada en Git)
├── src/
│   ├── __init__.py
│   └── config.py            # Parámetros del modelo (temperatura, max_tokens, etc.)
├── .env                     # Clave privada de la API de Google Gemini (Secreta)
├── .gitignore               # Filtro de archivos basura y binarios para el repositorio
├── app.py                   # Aplicación principal e Interfaz Gráfica (Streamlit)
├── Informe_Final.md         # Informe de evaluación, casos límite y análisis crítico
├── pyproject.toml           # Gestión de dependencias (Generada por uv)
├── uv.lock                  # Bloqueo de versiones exactas de las librerías
└── README.md                # Documentación del proyecto
```

## 🛠️ Instalación y Configuración
Este proyecto utiliza uv, un gestor de paquetes de Python extremadamente rápido.

1. Clonar el repositorio y entrar en la carpeta
```Bash
git clone [https://github.com/MarvinBernal90/Proyecto_LLMs](https://github.com/MarvinBernal90/Proyecto_LLMs)
cd Proyecto_LLMs
```

2. Configurar las variables de entorno
Crea un archivo llamado .env en la raíz del proyecto y añade tu clave de API de Google Gemini:

```Fragmento de código
GEMINI_API_KEY="TU_API_KEY_AQUÍ"
```

3. Instalar las dependencias
Si utilizas uv, las dependencias se sincronizarán automáticamente al arrancar. Si necesitas forzar la instalación del entorno virtual, ejecuta:

```Bash
uv venv
uv sync
```

💡 Nota: Si se prefiere utilizar el instalador tradicional pip, puede exportar o generar un archivo requirements.txt ejecutando uv pip compile pyproject.toml -o requirements.txt e instalar mediante pip install -r requirements.txt.

## 💻 Cómo Ejecutar la Aplicación Web
Para lanzar el servidor local de Streamlit e interactuar con el asistente desde tu navegador web, ejecuta el siguiente comando en la terminal:

```Bash
uv run streamlit run app.py
```

Una vez ejecutado, se abrirá automáticamente una pestaña en tu navegador (normalmente en http://localhost:8501).

## 📊 Detalles Técnicos Importantes
1. Seguridad Anti-Alucinaciones: El sistema antepone las directrices de seguridad del prompt defensivo. Si la información solicitada no existe en los chunks recuperados por ChromaDB, el bot se negará a inventar datos.

2. Enrutamiento Inteligente (Smart Auto-Routing): Al procesar la entrada del usuario, el backend detecta mediante un contador de logs si Gemini ha activado la herramienta del clima de forma nativa. Si no es así, desvía la consulta al flujo de recuperación RAG tradicional.

3. Auditoría Visible: La barra lateral de la aplicación web muestra en tiempo real un historial de logs donde se registra el estado de ejecución y los argumentos capturados por las funciones del sistema.


---

