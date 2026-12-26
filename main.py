import os
import shutil
from writter.agent import generar_o_corregir_codigo
from judge.agent import evaluar_codigo

def archivar_solucion(lenguaje: str, ruta_destino: str, nombre_archivo: str) -> str:
    """Renombra el archivo aprobado dentro de su carpeta destino con el nombre y extensión correctos."""
    lang = lenguaje.lower().strip()
    mapa_archivos = {
        "cpp": ("solucion.cpp", ".cpp"),
        "c++": ("solucion.cpp", ".cpp"),
        "java": ("Solucion.java", ".java"),
        "rust": ("solucion.rs", ".rs"),
        "rs": ("solucion.rs", ".rs"),
        "sql": ("solucion.sql", ".sql"),
        "sqlite": ("solucion.sql", ".sql"),
        "postgres": ("solucion.sql", ".sql"),
        "postgresql": ("solucion.sql", ".sql"),
        "mysql": ("solucion.sql", ".sql"),
        "html": ("index.html", ".html"),
        "css": ("styles.css", ".css"),
        "js": ("script.js", ".js"),
        "javascript": ("script.js", ".js"),
        "react": ("index.html", ".html"),
        "jsx": ("index.html", ".html"),
        "docker": ("Dockerfile", ""),
        "dockerfile": ("Dockerfile", ""),
    }

    archivo_origen, ext = mapa_archivos.get(lang, ("solucion.py", ".py"))
    origen = os.path.join(ruta_destino, archivo_origen)

    if lang in ["docker", "dockerfile"]:
        nombre_final = "Dockerfile"
    elif lang == "java":
        nombre_final = "Solucion.java"
    else:
        nombre_final = nombre_archivo if (ext and nombre_archivo.endswith(ext)) else f"{nombre_archivo}{ext}"

    os.makedirs(ruta_destino, exist_ok=True)
    destino_final = os.path.join(ruta_destino, nombre_final)

    if os.path.exists(origen) and os.path.abspath(origen) != os.path.abspath(destino_final):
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

        print("✍️  [Writer] Investigando y redactando código...")
        codigo_actual = generar_o_corregir_codigo(
            enunciado=enunciado,
            lenguaje=lenguaje,
            codigo_previo=codigo_actual,
            feedback_juez=feedback_actual
        )

        print("⚖️  [Judge] Compilando, ejecutando y auditando...")
        veredicto = evaluar_codigo(
            enunciado=enunciado,
            lenguaje=lenguaje,
            codigo=codigo_actual,
            ruta_proyecto=ruta_destino
        )

        if "No se encontró" in veredicto.feedback or "ERROR DE SISTEMA" in veredicto.feedback:
            print(f"\n🛑 [DETENIDO POR ENTORNO]: {veredicto.feedback}")
            return codigo_actual

        if veredicto.aprobado:
            print(f"\n✅ [APROBADO en la ronda {intento}]: {veredicto.feedback}")
            ruta_final = archivar_solucion(lenguaje, ruta_destino, nombre_archivo)
            print(f"📁 Archivo guardado y verificado en: '{ruta_final}'\n")
            if ruta_final.endswith(".html"):
                os.startfile(ruta_final)  # Abre la web o app React directo en tu navegador
            return codigo_actual
        else:
            print(f"\n❌ [RECHAZADO por el Juez]:\n{veredicto.feedback}")
            feedback_actual = veredicto.feedback

    print("\n⚠️ Se alcanzó el límite máximo de intentos sin aprobación total.")
    return codigo_actual

if __name__ == "__main__":
    print("🚀 Sistema Multi-Agente Actor-Critic (Writer + Judge)")
    lang = input("1. Lenguaje (python / cpp / java / rust / sql / html / react / docker): ").strip() or "python"
    carpeta = input("2. Carpeta destino (Enter para guardar en 'workspace'): ").strip() or "workspace"
    nombre = input("3. Nombre del archivo (Enter para 'solucion'): ").strip() or "solucion"
    tarea = input("4. Describe el programa o ejercicio que necesitas:\n> ")

    ejecutar_bucle_programacion(
        enunciado=tarea,
        lenguaje=lang,
        ruta_destino=carpeta,
        nombre_archivo=nombre
    )
