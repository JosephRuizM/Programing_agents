import os
from dotenv import load_dotenv
from pydantic import BaseModel
from google import genai
from google.genai import types
from writter.agent import ProyectoGenerado
from judge.tools import escribir_y_probar_proyecto
from resilence import llamar_gemini_seguro

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

class VeredictoJuez(BaseModel):
    aprobado: bool
    feedback: str

SYSTEM_PROMPT_JUDGE = """
Eres un Arquitecto QA Lead sumamente estricto.
Recibirás el requerimiento del usuario, todos los archivos generados del proyecto y el resultado REAL de compilarlos y ejecutar las pruebas.

Tu misión:
1. Verifica que `exito_tecnico` sea True (cero errores de compilación, sintaxis o fallos en las pruebas de integración).
2. Revisa que TODOS los archivos solicitados existan, estén bien conectados entre sí y cumplan con las tecnologías pedidas.
3. Si todo funciona de pies a cabeza, marca `aprobado=True` y resume qué se verificó.
4. Si falta algún archivo, falla una conexión o hay algún error, marca `aprobado=False` y detalla exactamente qué archivo y qué línea corregir.
"""

def evaluar_proyecto(enunciado: str, tecnologias: str, proyecto: ProyectoGenerado, ruta_proyecto: str) -> VeredictoJuez:
    resultado = escribir_y_probar_proyecto(proyecto, ruta_proyecto)
    archivos_resumen = "\n\n".join([f"=== {a.ruta_relativa} ===\n{a.contenido}" for a in proyecto.archivos])

    prompt = (
        f"Requerimiento original:\n{enunciado}\n"
        f"Tecnologías requeridas: {tecnologias}\n\n"
        f"Archivos generados:\n{archivos_resumen}\n\n"
        f"Resultado real de pruebas ({resultado['etapa']}):\n"
        f"- Éxito técnico: {resultado['exito_tecnico']}\n"
        f"- Salida (stdout):\n{resultado['salida']}\n"
        f"- Errores (stderr):\n{resultado['errores']}"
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
