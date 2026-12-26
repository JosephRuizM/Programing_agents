import os
import re
import sqlite3
import subprocess
import sys
from writter.agent import ProyectoGenerado
from resilence import llamar_gemini_seguro

MAPA_PAQUETES_PIP = {
    "cv2": "opencv-python",
    "sklearn": "scikit-learn",
    "PIL": "Pillow",
    "yaml": "PyYAML",
    "bs4": "beautifulsoup4",
    "dotenv": "python-dotenv",
    "genai": "google-genai",
    "fastapi": "fastapi",
    "uvicorn": "uvicorn",
    "httpx": "httpx",
    "pytest": "pytest"
}

def _obtener_python_aislado(ruta_proyecto: str) -> str:
    venv_dir = os.path.abspath(os.path.join(ruta_proyecto, ".venv"))
    python_exe = os.path.join(venv_dir, "Scripts", "python.exe") if os.name == "nt" else os.path.join(venv_dir, "bin", "python")
    if not os.path.exists(python_exe):
        print(f" [Entorno] Creando entorno virtual aislado en '{venv_dir}'...")
        subprocess.run([sys.executable, "-m", "venv", venv_dir], check=True)
    return python_exe

def _instalar_paquete(python_exe: str, nombre_modulo: str) -> bool:
    paquete_pip = MAPA_PAQUETES_PIP.get(nombre_modulo, nombre_modulo)
    print(f"️  [Auto-Setup] Librería '{nombre_modulo}' no encontrada. Instalando '{paquete_pip}'...")
    resultado = subprocess.run([python_exe, "-m", "pip", "install", paquete_pip], capture_output=True, text=True, timeout=180)
    return resultado.returncode == 0

def escribir_y_probar_proyecto(proyecto: ProyectoGenerado, ruta_proyecto: str) -> dict:
    """Crea todas las carpetas y archivos del proyecto, instala dependencias y ejecuta el comando de prueba."""
    os.makedirs(ruta_proyecto, exist_ok=True)
    ruta_abs = os.path.abspath(ruta_proyecto)

    # 1. Escribir todos los archivos en sus rutas relativas
    rutas_creadas = []
    for archivo in proyecto.archivos:
        ruta_completa = os.path.join(ruta_abs, archivo.ruta_relativa)
        os.makedirs(os.path.dirname(ruta_completa), exist_ok=True)
        with open(ruta_completa, "w", encoding="utf-8") as f:
            f.write(archivo.contenido)
        rutas_creadas.append(archivo.ruta_relativa)

    print(f" [Archivos generados]: {', '.join(rutas_creadas)}")
    cmd = proyecto.comando_prueba.strip()

    # 2. Validación especial para SQL puro
    if cmd == "VALIDAR_SQL":
        archivo_sql = next((a for a in proyecto.archivos if a.ruta_relativa.endswith(".sql")), None)
        if not archivo_sql:
            return {"exito_tecnico": False, "etapa": "SQL", "salida": "", "errores": "No se encontró archivo .sql"}
        try:
            conn = sqlite3.connect(":memory:")
            cursor = conn.cursor()
            sentencias = [s.strip() for s in archivo_sql.contenido.split(";") if s.strip()]
            salida_filas = []
            for stmt in sentencias:
                cursor.execute(stmt)
                if stmt.upper().startswith(("SELECT", "WITH")):
                    filas = cursor.fetchall()
                    cols = [d[0] for d in cursor.description] if cursor.description else []
                    salida_filas.append(f"Columnas: {cols} | Filas ({len(filas)}): {filas[:8]}")
            conn.close()
            return {"exito_tecnico": True, "etapa": "Ejecución SQL", "salida": "\n".join(salida_filas) or "SQL válido.", "errores": ""}
        except Exception as e:
            return {"exito_tecnico": False, "etapa": "Ejecución SQL", "salida": "", "errores": f"Error SQL: {e}"}

    # 3. Validación especial para Web estática pura
    if cmd == "VALIDAR_WEB":
        return {
            "exito_tecnico": True,
            "etapa": "Generación Web",
            "salida": f"Archivos web generados correctamente: {', '.join(rutas_creadas)}",
            "errores": ""
        }

    # 4. Ejecución de comandos reales (Python aislado, C++, Java, Rust, Tests de Integración)
    usa_python = "python" in cmd or "pytest" in cmd
    if usa_python:
        python_aislado = _obtener_python_aislado(ruta_abs)
        req_file = os.path.join(ruta_abs, "requirements.txt")
        if os.path.exists(req_file):
            print(" [Auto-Setup] Instalando dependencias desde requirements.txt...")
            subprocess.run(
                [python_aislado, "-m", "pip", "install", "-r", req_file],
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180
            )
        cmd_ejecutable = re.sub(r'^\s*python\b', lambda _: f'"{python_aislado}"', cmd)
        if cmd_ejecutable.startswith("pytest"):
            cmd_ejecutable = f'"{python_aislado}" -m ' + cmd_ejecutable
    else:
        cmd_ejecutable = cmd

    for _ in range(5):
        try:
            res = subprocess.run(
                cmd_ejecutable,
                shell=True,
                cwd=ruta_abs,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=120
            )
        except subprocess.TimeoutExpired:
            return {"exito_tecnico": False, "etapa": "Ejecución", "salida": "",
                    "errores": "TIMEOUT: La prueba superó los 120 segundos."}

        salida_combinada = (res.stdout or "") + "\n" + (res.stderr or "")
        match = re.search(r"No module named '([^']+)'", salida_combinada)

        if res.returncode != 0 and usa_python and match:
            modulo_faltante = match.group(1).split(".")[0]
            if _instalar_paquete(python_aislado, modulo_faltante):
                continue

        if res.returncode != 0 and (
                "no se reconoce como un comando" in salida_combinada.lower() or "not recognized" in salida_combinada.lower()):
            return {
                "exito_tecnico": False,
                "etapa": "Entorno / Compilador",
                "salida": res.stdout,
                "errores": f"ERROR DE SISTEMA: Falta herramienta/compilador en Windows para ejecutar '{cmd}'. Detalle: {res.stderr}"
            }

        return {
            "exito_tecnico": res.returncode == 0,
            "etapa": f"Ejecución ({cmd})",
            "salida": res.stdout,
            "errores": res.stderr
        }

    return {"exito_tecnico": False, "etapa": "Ejecución", "salida": "", "errores": res.stderr}

    # Hasta 5 ciclos de auto-instalación si un proyecto completo importa varias librerías (ej. fastapi + httpx + sqlalchemy)
    for _ in range(5):
        try:
            res = subprocess.run(
                cmd_ejecutable,
                shell=True,
                cwd=ruta_abs,
                capture_output=True,
                text=True,
                timeout=120
            )
        except subprocess.TimeoutExpired:
            return {"exito_tecnico": False, "etapa": "Ejecución", "salida": "", "errores": "TIMEOUT: La prueba superó los 120 segundos."}

        salida_combinada = (res.stdout or "") + "\n" + (res.stderr or "")
        match = re.search(r"No module named '([^']+)'", salida_combinada)

        if res.returncode != 0 and usa_python and match:
            modulo_faltante = match.group(1).split(".")[0]
            if _instalar_paquete(python_aislado, modulo_faltante):
                continue

        # Detectar si falta un compilador en Windows (g++, javac, rustc)
        if res.returncode != 0 and ("no se reconoce como un comando" in salida_combinada.lower() or "not recognized" in salida_combinada.lower()):
            return {
                "exito_tecnico": False,
                "etapa": "Entorno / Compilador",
                "salida": res.stdout,
                "errores": f"ERROR DE SISTEMA: Falta herramienta/compilador en Windows para ejecutar '{cmd}'. Detalle: {res.stderr}"
            }

        return {
            "exito_tecnico": res.returncode == 0,
            "etapa": f"Ejecución ({cmd})",
            "salida": res.stdout,
            "errores": res.stderr
        }

    return {"exito_tecnico": False, "etapa": "Ejecución", "salida": "", "errores": res.stderr}
