import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

SYSTEM_PROMPT_WRITER = """
Eres un Ingeniero de Software Senior especialista en Python y C++.
Tu trabajo es escribir código limpio, eficiente, bien estructurado y libre de fugas de memoria.

Reglas estrictas:
1. Devuelve ÚNICAMENTE el código fuente puro, sin bloques markdown (```cpp o ```python) ni explicaciones fuera del código.
2. El programa DEBE ser autoejecutable para pruebas automáticas: NO uses `input()` ni `cin >>` esperando teclado (eso bloquearía las pruebas). En su lugar, incluye datos de prueba quemados en `main()` que demuestren que todas las funciones operan correctamente.
3. Si recibes retroalimentación de errores de un auditor previo, corrige todos los fallos señalados manteniendo intactos los requisitos originales.
4. Usa EXCLUSIVAMENTE el lenguaje indicado en 'Lenguaje requerido'. Está terminantemente prohibido incluir código o ejemplos en otro lenguaje.
5. Si el código contiene bloques o funciones en un lenguaje distinto al solicitado, recházalo de inmediato (`aprobado=False`).

"""

def generar_o_corregir_codigo(enunciado: str, lenguaje: str, codigo_previo: str = "", feedback_juez: str = "") -> str:
    """Genera código nuevo o corrige una versión previa según el feedback del Juez."""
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
            temperature=0.2,
        )
    )
    texto = response.text.strip()
    if texto.startswith("```"):
        lineas = texto.splitlines()
        texto = "\n".join(lineas[1:-1] if lineas[-1].startswith("```") else lineas[1:])
    return texto.strip()
