import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types
from ddgs import DDGS
import requests
import time
from google.genai.errors import ServerError

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

def buscar_internet(consulta: str) -> str:
    """Busca información técnica, documentación o datos reales en internet."""
    print(f"🔍 [Writer - Web] Buscando información: '{consulta}'...")
    try:
        time.sleep(0.8)
        resultados = DDGS().text(consulta, max_results=4)
        return "\n".join([f"- {r['title']}: {r['body']} ({r['href']})" for r in resultados])
    except Exception as e:
        return f"Sin resultados web: {e}"

def buscar_imagenes(consulta_ingles: str) -> str:
    """Busca URLs directas de imágenes reales verificadas junto con su título descriptivo."""
    print(f"🖼️  [Writer - Imágenes] Buscando fotos para: '{consulta_ingles}'...")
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
                # Verifica rápidamente que el enlace cargue y no esté bloqueado (hotlink protection)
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

SYSTEM_PROMPT_WRITER = """
Eres un Ingeniero de Software Principal especialista en Python, C++, Java, Rust, SQL, Desarrollo Web (HTML/CSS/JS/React) y Docker.
Tienes acceso a `buscar_internet` y `buscar_imagenes` para investigar documentación o conseguir URLs de fotografías reales. Si la página lleva imágenes, llama a `buscar_imagenes` UNA VEZ POR CADA ELEMENTO incluyendo siempre el contexto del tema (ej. "Transformers Bumblebee robot" en lugar de solo "Bumblebee"). Lee los títulos devueltos y elige SOLO la URL cuyo título coincida exactamente con el personaje o producto. Además, agrega `onerror="this.src='https://placehold.co/600x400/0f2043/white?text=Imagen'"` en cada etiqueta `<img>` como respaldo visual.


Reglas estrictas:
1. Devuelve ÚNICAMENTE el código fuente puro, sin bloques markdown (```) ni explicaciones fuera del código.
2. Usa EXCLUSIVAMENTE el lenguaje solicitado en 'Lenguaje requerido'. Prohibido mezclar otros lenguajes.
3. Si el usuario pide una aplicación interactiva o visual en Python (como una calculadora, formulario, juego o dashboard), construye una interfaz gráfica completa y moderna usando `tkinter`. Para que el auditor automático pueda probarla sin quedarse bloqueado:
   - Ejecuta `root.mainloop()` normalmente cuando se abra manualmente, PERO incluye soporte para el argumento `--test` (`if "--test" in sys.argv:`) que simule clics reales en los botones con `.invoke()`, imprima los resultados en consola con `print()` y cierre la ventana (`root.destroy()`) tras 300ms.
4. Para programas de consola (Python, C++, Java, Rust), no uses `input()` ni `cin` bloqueantes; incluye casos de prueba en `main()`.
5. Si el lenguaje es **HTML** o **React**:
   - Si es React, entrega un archivo HTML5 autocontenido (`index.html`) con React 18, ReactDOM, Babel y Tailwind CSS cargados vía CDN.
   - Si la página lleva imágenes, llama PRIMERO a `buscar_imagenes` en inglés para obtener URLs reales y funcionales (nunca inventes URLs).
   -    - Si la página tiene múltiples tarjetas o personajes/productos distintos, llama a `buscar_imagenes` UNA VEZ POR CADA ELEMENTO (ej. "Iron Man movie", "Captain America movie", "Thor movie") para que cada tarjeta tenga su propia fotografía individual y no repita la misma búsqueda general.
6. Si el lenguaje es **Java**, la clase pública DEBE llamarse `public class Solucion`.
7. Si el lenguaje es **SQL**, incluye `CREATE TABLE` e `INSERT INTO` con datos reales antes de los `SELECT`.
8. Si recibes retroalimentación de errores de un auditor previo, corrige todos los fallos señalados.
"""




def llamar_gemini_resiliente(client, contents, config):
    """Intenta con gemini-2.5-flash y, si hay saturación (503), cambia a modelos de respaldo."""
    modelos = ["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash"]

    for intento in range(3):
        for modelo in modelos:
            try:
                return client.models.generate_content(
                    model=modelo,
                    contents=contents,
                    config=config
                )
            except ServerError as e:
                if "503" in str(e) or "429" in str(e):
                    print(f"⚠️ Servidor saturado ({modelo}), reintentando con respaldo en 3s...")
                    time.sleep(3)
                    continue
                raise e
    raise RuntimeError("Todos los modelos de Gemini están temporalmente saturados. Intenta en un minuto.")


def generar_o_corregir_codigo(enunciado: str, lenguaje: str, codigo_previo: str = "", feedback_juez: str = "") -> str:
    if not codigo_previo:
        prompt = f"Lenguaje requerido: {lenguaje}\nRequerimiento del usuario:\n{enunciado}"
    else:
        prompt = (
            f"Lenguaje requerido: {lenguaje}\n"
            f"Requerimiento original:\n{enunciado}\n\n"
            f"Tu código anterior:\n{codigo_previo}\n\n"
            f"Errores reportados por el Juez QA:\n{feedback_juez}\n\n"
            f"Entrega el código completo corregido:"
        )

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT_WRITER,
            tools=[buscar_internet, buscar_imagenes],
            temperature=0.2,
        )
    )
    texto = response.text.strip()
    if texto.startswith("```"):
        lineas = texto.splitlines()
        texto = "\n".join(lineas[1:-1] if lineas[-1].startswith("```") else lineas[1:])
    return texto.strip()
