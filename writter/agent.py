import os
import time
import requests
from dotenv import load_dotenv
from pydantic import BaseModel
from google import genai
from google.genai import types
from ddgs import DDGS
from resilence import llamar_gemini_seguro

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

class ArchivoCodigo(BaseModel):
    ruta_relativa: str  # Ej: "solucion.py", "backend/main.py", "frontend/index.html", "test_sistema.py"
    contenido: str

class ProyectoGenerado(BaseModel):
    archivos: list[ArchivoCodigo]
    comando_prueba: str  # Ej: "python solucion.py --test", "python test_sistema.py", "g++ -Wall solucion.cpp -o app.exe && app.exe"

def buscar_internet(consulta: str) -> str:
    """Busca documentación técnica, APIs o datos reales en internet."""
    print(f"🔍 [Writer - Web] Investigando: '{consulta}'...")
    try:
        time.sleep(0.8)
        resultados = DDGS().text(consulta, max_results=4)
        return "\n".join([f"- {r['title']}: {r['body']} ({r['href']})" for r in resultados])
    except Exception as e:
        return f"Sin resultados web: {e}"

def buscar_imagenes(consulta_ingles: str) -> str:
    """Busca URLs directas de imágenes reales verificadas junto con su título."""
    print(f"  [Writer - Imágenes] Buscando fotos para: '{consulta_ingles}'...")
    try:
        time.sleep(1.0)
        resultados = DDGS().images(consulta_ingles, max_results=6)
        opciones_validas = []
        headers = {"User-Agent": "Mozilla/5.0"}

        for r in resultados:
            url = r.get("image")
            titulo = r.get("title", "Sin título")
            if not url:
                continue
            try:
                resp = requests.head(url, headers=headers, timeout=3, allow_redirects=True)
                if resp.status_code == 200:
                    opciones_validas.append(f"- Título: '{titulo}' -> URL: {url}")
            except Exception:
                continue
            if len(opciones_validas) >= 3:
                break

        return "\n".join(opciones_validas) if opciones_validas else "No se encontraron imágenes accesibles."
    except Exception as e:
        return f"Error buscando imágenes: {e}"

SYSTEM_PROMPT_INVESTIGADOR = """
Eres un Arquitecto de Software preparando el contexto técnico antes de programar.
Si el requerimiento necesita datos actuales, documentación de librerías o URLs de fotografías reales (por ejemplo para páginas HTML/React), usa `buscar_internet` o `buscar_imagenes` (una búsqueda por cada elemento visual con contexto claro).
Si el requerimiento es puramente algorítmico o estándar y no requiere internet, responde simplemente: "No requiere investigación externa".
"""

SYSTEM_PROMPT_WRITER = """
Eres un Ingeniero de Software Principal capaz de construir tanto scripts individuales como sistemas completos de múltiples archivos y capas conectadas.

Reglas estrictas de arquitectura:
1. Escala según el pedido:
   - Si piden un ejercicio o script sencillo, entrega 1 archivo (ej. `solucion.py`, `solucion.cpp`, `Solucion.java`, `solucion.rs`, `solucion.sql` o `index.html`).
   - Si piden un SISTEMA COMPLETO con múltiples componentes o tecnologías conectadas (ej. Backend API + Base de Datos + Frontend + Docker), organiza el proyecto en carpetas profesionales (`backend/`, `frontend/`, `db/`, `Dockerfile`, etc.) con todas sus conexiones reales funcionales.
   -   - Si incluyes `requirements.txt`, escribe SOLO los nombres de los paquetes SIN fijar versiones antiguas (ej. escribe `fastapi`, `uvicorn`, `httpx`, `pydantic`, nunca `pydantic==1.10` ni `httpx<0.26`).

2. Pruebas automáticas (`comando_prueba`):
   - El `comando_prueba` se ejecutará en Windows dentro de la carpeta raíz del proyecto.
   - NUNCA uses `input()`, `cin` o `Scanner` bloqueantes.
   - Si es un sistema multi-archivo (ej. FastAPI/Flask + SQLite + Frontend), incluye SIEMPRE un archivo `test_integracion.py` que pruebe de pies a cabeza las conexiones (usando `TestClient` o levantando el servidor en un hilo para probar endpoints CRUD, base de datos y carga del frontend) y define `comando_prueba="python test_integracion.py"`.
   - Si es una app visual en Python (`tkinter`), soporta `--test` con `.invoke()` y `root.destroy()`, y define `comando_prueba="python solucion.py --test"`.
   - Si es C++: `comando_prueba="g++ -Wall solucion.cpp -o solucion.exe && solucion.exe"`.
   - Si es Java: clase pública `Solucion` y `comando_prueba="javac Solucion.java && java Solucion"`.
   - Si es SQL: incluye `CREATE TABLE`, `INSERT` y `SELECT`, y define `comando_prueba="VALIDAR_SQL"`.
   - Si es solo HTML/React estático: define `comando_prueba="VALIDAR_WEB"`.
3. Si recibes errores de una auditoría previa, corrige todos los archivos afectados y devuelve el proyecto completo actualizado.
"""

def generar_o_corregir_proyecto(
    enunciado: str,
    tecnologias: str,
    proyecto_previo: ProyectoGenerado = None,
    feedback_juez: str = ""
) -> ProyectoGenerado:
    """Investiga si es necesario y genera/corrige el proyecto completo en formato estructurado."""
    contexto_investigacion = ""

    # Paso 1: Investigación web/imágenes (solo en la primera ronda)
    if not proyecto_previo:
        resp_inv = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=f"Tecnologías: {tecnologias}\nRequerimiento: {enunciado}",
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT_INVESTIGADOR,
                tools=[buscar_internet, buscar_imagenes],
                temperature=0.2,
            )
        )
        contexto_investigacion = resp_inv.text or ""

    # Paso 2: Construcción o corrección del árbol de archivos
    if not proyecto_previo:
        prompt = (
            f"Tecnologías / Lenguajes solicitados: {tecnologias}\n"
            f"Requerimiento del usuario:\n{enunciado}\n\n"
            f"Información e imágenes recopiladas:\n{contexto_investigacion}"
        )
    else:
        archivos_texto = "\n\n".join([f"--- {a.ruta_relativa} ---\n{a.contenido}" for a in proyecto_previo.archivos])
        prompt = (
            f"Tecnologías / Lenguajes solicitados: {tecnologias}\n"
            f"Requerimiento original:\n{enunciado}\n\n"
            f"Archivos del proyecto anterior:\n{archivos_texto}\n\n"
            f"Errores reportados por el Juez QA:\n{feedback_juez}\n\n"
            f"Devuelve el proyecto completo con los archivos corregidos:"
        )
    response = llamar_gemini_seguro(
        client=client,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT_WRITER,
            response_mime_type="application/json",
            response_schema=ProyectoGenerado,
            temperature=0.2,
        )
    )

    return response.parsed
