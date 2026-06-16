# ======================================================================
# INTERFAZ WEB DEL ASISTENTE DE TENERIFE 
# ======================================================================
import streamlit as st
import os
import chromadb
from dotenv import load_dotenv
from google.genai import Client
from google.genai import types

load_dotenv()

# Importamos tu configuración global (¡Cero valores fijos!)
from src.config import MODEL_CONFIG, GEMINI_MODEL

# Configuración estética de la página web
st.set_page_config(page_title="Guía Interactiva Tenerife", page_icon="🏝️", layout="centered")

# Recuperamos la API Key de forma segura
API_KEY = os.getenv("GEMINI_API_KEY")

# Inicializamos los clientes de Google y ChromaDB
gemini_client = Client(api_key=API_KEY)
chroma_client = chromadb.PersistentClient(path="./chroma_db")
collection = chroma_client.get_collection(name="guia_tenerife_gemini")

if "historial_chat" not in st.session_state:
    st.session_state.historial_chat = []

if "logs_herramientas" not in st.session_state:
    st.session_state.logs_herramientas = []

# ----------------------------------------------------------------------
# FUNCIÓN DE LA HERRAMIENTA CLIMA
# ----------------------------------------------------------------------
def get_weather(location: str) -> str:
    """Función del clima con base de datos local simulada."""
    climas_tenerife = {
        "santa cruz": "24°C, Soleado con una brisa agradable. Ideal para pasear por la Avenida Marítima.",
        "puerto de la cruz": "21°C, Parcialmente nublado. Buen clima para visitar el Loro Parque.",
        "adeje": "27°C, Despejado y caluroso. Perfecto para ir a las playas del Sur.",
        "la laguna": "18°C, Nublado y con algo de llovizna. Se recomienda llevar chaqueta."
    }
    zona = location.lower().strip()
    
    if zona in climas_tenerife:
        resultado = climas_tenerife[zona]
        error_status = "OK"
    else:
        resultado = f"12°C, Clima variable en {location}. No tenemos datos en tiempo real, ¡precaución!"
        error_status = "WARNING_ZONA_NO_ENCONTRADA"
        
    st.session_state.logs_herramientas.append({
        "funcion": "get_weather",
        "argumento_recibido": location,
        "resultado_devuelto": resultado,
        "estado": error_status
    })
    return resultado

# ----------------------------------------------------------------------
# ORQUESTADOR RAG MULTITURNO (CON CONEXIÓN AL CONFIG Y QUERY REWRITING)
# ----------------------------------------------------------------------
def answer_with_rag_multiturn(question: str, k: int = 3):
    texto_historial = ""
    for mensaje in st.session_state.historial_chat:
        texto_historial += f"{mensaje['usuario']}: {mensaje['texto']}\n"
        
    pregunta_para_buscar = question
    
    if len(st.session_state.historial_chat) > 0:
        prompt_limpiador = (
            f"Mira este historial de chat:\n{texto_historial}\n"
            f"El usuario acaba de hacer esta nueva pregunta: '{question}'\n\n"
            f"Si la nueva pregunta es muy corta o ambigua (por ejemplo usa 'ahí', 'ese sitio', 'el primero'), "
            f"reescríbela para que sea una pregunta completa mencionando el lugar o tema exacto "
            f"del que se venía hablando en el historial.\n"
            f"Devuelve ÚNICAMENTE la pregunta mejorada en una sola línea, sin saludos ni explicaciones."
        )
        
        # Llamada rápida a Gemini para limpiar el texto antes de ir a ChromaDB
        respuesta_limpiador = gemini_client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt_limpiador
        )
        pregunta_para_buscar = respuesta_limpiador.text.strip()

    # 2. Buscamos en ChromaDB utilizando la pregunta 
    resultados_chroma = collection.query(query_texts=[pregunta_para_buscar], n_results=k)
    chunks = resultados_chroma.get('documents', [[]])[0]
    metadatos = resultados_chroma.get('metas', resultados_chroma.get('metadatas', [[]]))[0]
    
    contexto_guia = ""
    for i, (text, meta) in enumerate(zip(chunks, metadatos), start=1):
        contexto_guia += f"[CONTEXTO #{i} | Fuente: {meta.get('source_name')} | Ubicación: {meta.get('fuente')}]\n{text}\n\n"

    # Prompt Defensivo Completo
    system_instruction = (
        "Eres un asistente turístico experto y y entusiasta para la isla de Tenerife.\n"
        "Tu misión es ayudar a los viajeros manteniendo una conversación fluida y coherent.\n\n"
        "REGLAS CRÍTICAS DE SEGURIDAD:\n"
        "1. Responde en español usando ÚNICAMENTE el 'Contexto de la Guía' proporcionado abajo.\n"
        "2. Utiliza el 'Historial' para entender a qué se refiere el usuario si hace preguntas de seguimiento.\n"
        "3. Si el contexto no contiene la respuesta, di textualmente: "
        "'No tengo información suficiente en la guía documental para responder a tu pregunta.'\n"
        "4. Está estrictamente prohibido inventar o alucinar datos.\n"
        "5. Al final de tu respuesta, debes incluir una sección llamada '📍 Fuentes utilizadas:' "
        "donde listes qué números de Contexto usaste (ej. Contexto #1: TENERIFE.pdf - Página 1)."
    )

    prompt_final = (
        f"📜 HISTORIAL DEL CHAT:\n{texto_historial}\n=============\n"
        f"📥 CONTEXTO DE LA GUÍA:\n{contexto_guia}\n=============\n"
        f"❓ PREGUNTA ACTUAL: {question}\n\nRespuesta:"
    )

    response = gemini_client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt_final,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction, 
            temperature=MODEL_CONFIG["temperature"],
            max_output_tokens=MODEL_CONFIG["max_tokens"],
            top_p=MODEL_CONFIG["top_p"]
        )
    )
    return response.text

# ----------------------------------------------------------------------
# DISEÑO DE LA INTERFAZ GRÁFICA (STREAMLIT WEB)
# ----------------------------------------------------------------------
st.title("🏝️ Asistente Turístico Inteligente")
st.subheader("Guía Experta de Tenerife con IA (RAG + Clima)")
st.write("¡Pregúntame sobre rutas, lugares de interés o el tiempo en la isla!")

# Barra lateral con herramientas
with st.sidebar:
    st.header("⚙️ Panel de Auditoría")
    if st.button("🗑️ Limpiar Historial del Chat"):
        st.session_state.historial_chat = []
        st.rerun()
        
    st.subheader("📋 Logs de Funciones")
    if not st.session_state.logs_herramientas:
        st.write("No hay llamadas registradas.")
    for idx, log in enumerate(st.session_state.logs_herramientas, start=1):
        st.caption(f"**[{idx}] {log['funcion']}**({log['argumento_recibido']}) -> {log['estado']}")

# Dibujar el historial en la web
for msg in st.session_state.historial_chat:
    with st.chat_message("user" if msg["usuario"] == "Turista" else "assistant"):
        st.write(msg["texto"])

# Entrada del chat interactivo
if pregunta_usuario := st.chat_input("¿En qué te puedo ayudar hoy?"):
    
    with st.chat_message("user"):
        st.write(pregunta_usuario)
        
    with st.chat_message("assistant"):
        with st.spinner("Pensando..."):
            
            logs_antes = len(st.session_state.logs_herramientas)
            
            chequeo_api = gemini_client.models.generate_content(
                model=GEMINI_MODEL,
                contents=pregunta_usuario,
                config=types.GenerateContentConfig(
                    tools=[get_weather], 
                    temperature=MODEL_CONFIG["temperature"]
                )
            )
            
            logs_despues = len(st.session_state.logs_herramientas)
            
            if logs_despues > logs_antes:
                respuesta_final = chequeo_api.text
            else:
                respuesta_final = answer_with_rag_multiturn(pregunta_usuario)
            
            st.write(respuesta_final)
            
    # Guardamos el intercambio en la memoria de la web
    st.session_state.historial_chat.append({"usuario": "Turista", "texto": pregunta_usuario})
    st.session_state.historial_chat.append({"usuario": "Asistente", "texto": respuesta_final})
    
    # Sliding Window para no saturar los tokens
    if len(st.session_state.historial_chat) > 6:
        st.session_state.historial_chat.pop(0)
        st.session_state.historial_chat.pop(0)