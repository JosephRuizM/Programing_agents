import os
from dotenv import load_dotenv
from pydantic import BaseModel
from google import genai
from google.genai import types
from judge.tools import guardar_y_ejecutar_codigo

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

class VeredictoJuez(BaseModel):
    aprobado: bool
    feedback: str

SYSTEM_PROMPT_JUDGE = """
Eres un Auditor de Calidad de Software (QA Lead) sumamente estricto.
Recibirás un requerimiento, el código escrito por un programador y el resultado REAL de compilarlo y ejecutarlo.

Tu misión:
1. Verifica que `exito_tecnico` sea True (cero errores de compilación, warnings graves o excepciones en ejecución).
2. Verifica que la salida impresa en consola demuestre que la lógica cumple con el 100% de lo pedido por el usuario (incluyendo casos borde y liberación de memoria si es C++).
3. Si todo es perfecto, marca `aprobado=True` y felicita brevemente.
4. Si hay cualquier fallo lógico, de compilación o incumplimiento de reglas, marca `aprobado=False` y redacta instrucciones técnicas exactas de qué líneas corregir.
"""

def evaluar_codigo(enunciado: str, lenguaje: str, codigo: str, ruta_proyecto: str = "workspace") -> VeredictoJuez:
    """Compila/ejecuta el código real en su entorno aislado y audita el resultado."""
    resultado_ejecucion = guardar_y_ejecutar_codigo(codigo, lenguaje, ruta_proyecto)

    prompt = (
        f"Requerimiento del usuario:\n{enunciado}\n\n"
        f"Código propuesto ({lenguaje}):\n{codigo}\n\n"
        f"Resultado real del compilador/intérprete:\n"
        f"- Etapa: {resultado_ejecucion['etapa']}\n"
        f"- Éxito técnico: {resultado_ejecucion['exito_tecnico']}\n"
        f"- Salida en consola (stdout):\n{resultado_ejecucion['salida']}\n"
        f"- Errores/Warnings (stderr):\n{resultado_ejecucion['errores']}"
    )

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT_JUDGE,
            response_mime_type="application/json",
            response_schema=VeredictoJuez,
            temperature=0.1,
        )
    )
    return response.parsed
