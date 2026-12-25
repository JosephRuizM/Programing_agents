import os
import shutil
from writter.agent import generar_o_corregir_codigo
from judge.agent import evaluar_codigo

def archivar_solucion(lenguaje: str, ruta_destino: str, nombre_archivo: str) -> str:
    """Renombra el archivo aprobado dentro de su carpeta destino con el nombre elegido."""
    ext = ".cpp" if lenguaje.lower() in ["cpp", "c++"] else ".py"
    origen = os.path.join(ruta_destino, f"solucion{ext}")

    if not nombre_archivo.endswith(ext):
        nombre_archivo += ext

    os.makedirs(ruta_destino, exist_ok=True)
    destino_final = os.path.join(ruta_destino, nombre_archivo)

    if os.path.abspath(origen) != os.path.abspath(destino_final):
        shutil.move(origen, destino_final)
    return destino_final

def ejecutar_bucle_programacion(
    enunciado: str,
    lenguaje: str,
    ruta_destino: str = "workspace",
    nombre_archivo: str = "solucion",
    max_intentos: int = 5
):
    codigo_actual = ""
    feedback_actual = ""

    for intento in range(1, max_intentos + 1):
        print(f"\n{'='*50}")
        print(f"🔄 RONDA {intento} DE {max_intentos}")
        print(f"{'='*50}")

        # 1. El Writer escribe o corrige el código
        print("✍️  [Writer] Redactando código...")
        codigo_actual = generar_o_corregir_codigo(
            enunciado=enunciado,
            lenguaje=lenguaje,
            codigo_previo=codigo_actual,
            feedback_juez=feedback_actual
        )

        # 2. El Judge compila, ejecuta en el entorno aislado de la carpeta y audita
        print("⚖️  [Judge] Compilando, ejecutando y auditando...")
        veredicto = evaluar_codigo(
            enunciado=enunciado,
            lenguaje=lenguaje,
            codigo=codigo_actual,
            ruta_proyecto=ruta_destino
        )

        # Detiene el bucle de inmediato si falta el compilador en Windows
        if "No se encontró" in veredicto.feedback or "ERROR DE SISTEMA" in veredicto.feedback:
            print(f"\n🛑 [DETENIDO POR ENTORNO]: {veredicto.feedback}")
            return codigo_actual

        if veredicto.aprobado:
            print(f"\n✅ [APROBADO en la ronda {intento}]: {veredicto.feedback}")
            ruta_final = archivar_solucion(lenguaje, ruta_destino, nombre_archivo)
            print(f"📁 Archivo guardado y verificado en: '{ruta_final}'\n")
            return codigo_actual
        else:
            print(f"\n❌ [RECHAZADO por el Juez]:\n{veredicto.feedback}")
            feedback_actual = veredicto.feedback

    print("\n⚠️ Se alcanzó el límite máximo de intentos sin aprobación total.")
    return codigo_actual

if __name__ == "__main__":
    print("🚀 Sistema Multi-Agente Actor-Critic (Writer + Judge)")
    lang = input("1. Lenguaje (python / cpp): ").strip() or "python"
    carpeta = input("2. Carpeta destino (Enter para guardar en 'workspace'): ").strip() or "workspace"
    nombre = input("3. Nombre del archivo (Enter para 'solucion'): ").strip() or "solucion"
    tarea = input("4. Describe el programa o ejercicio que necesitas:\n> ")

    ejecutar_bucle_programacion(
        enunciado=tarea,
        lenguaje=lang,
        ruta_destino=carpeta,
        nombre_archivo=nombre
    )
