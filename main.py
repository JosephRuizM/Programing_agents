import os
from writter.agent import generar_o_corregir_proyecto
from judge.agent import evaluar_proyecto

def ejecutar_bucle_proyecto(enunciado: str, tecnologias: str, ruta_destino: str = "workspace", max_intentos: int = 5):
    proyecto_actual = None
    feedback_actual = ""

    for intento in range(1, max_intentos + 1):
        print(f"\n{'='*55}")
        print(f" RONDA {intento} DE {max_intentos}")
        print(f"{'='*55}")

        print("✍  [Writer] Diseñando y escribiendo archivos del proyecto...")
        proyecto_actual = generar_o_corregir_proyecto(
            enunciado=enunciado,
            tecnologias=tecnologias,
            proyecto_previo=proyecto_actual,
            feedback_juez=feedback_actual
        )

        print("⚖️  [Judge] Construyendo carpetas, ejecutando pruebas y auditando...")
        veredicto = evaluar_proyecto(
            enunciado=enunciado,
            tecnologias=tecnologias,
            proyecto=proyecto_actual,
            ruta_proyecto=ruta_destino
        )

        if "ERROR DE SISTEMA" in veredicto.feedback:
            print(f"\n [DETENIDO POR ENTORNO]: {veredicto.feedback}")
            return proyecto_actual

        if veredicto.aprobado:
            print(f"\n [PROYECTO APROBADO en la ronda {intento}]:\n{veredicto.feedback}")
            print(f"📁 Proyecto completo guardado y verificado en: '{os.path.abspath(ruta_destino)}'\n")

            # Si el proyecto incluye un index.html (en raíz o en frontend/), lo abre en el navegador
            for a in proyecto_actual.archivos:
                if a.ruta_relativa.endswith("index.html"):
                    os.startfile(os.path.join(os.path.abspath(ruta_destino), a.ruta_relativa))
                    break
            return proyecto_actual
        else:
            print(f"\n [RECHAZADO por el Juez]:\n{veredicto.feedback}")
            feedback_actual = veredicto.feedback

    print("\n⚠️ Se alcanzó el límite máximo de intentos sin aprobación total.")
    return proyecto_actual

if __name__ == "__main__":
    print(" Generador Multi-Agente de Código y Sistemas Completos (Writer + Judge)")
    tech = input("1. Lenguajes / Stack (ej. python, cpp, o 'FastAPI + SQLite + HTML/JS'): ").strip() or "python"
    ruta_base = input("2. Ruta base donde guardar (Enter para 'workspace'): ").strip() or "workspace"
    nombre_carpeta = input("3. Nombre de la carpeta del proyecto (Enter para 'proyecto_generado'): ").strip() or "proyecto_generado"
    tarea = input("4. Describe el script o sistema completo con sus conexiones:\n> ")

    ruta_completa = os.path.join(ruta_base, nombre_carpeta)
    ejecutar_bucle_proyecto(enunciado=tarea, tecnologias=tech, ruta_destino=ruta_completa)
