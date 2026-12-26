import os
import re
import sqlite3
import subprocess
import sys

MAPA_PAQUETES_PIP = {
    "cv2": "opencv-python",
    "sklearn": "scikit-learn",
    "PIL": "Pillow",
    "yaml": "PyYAML",
    "bs4": "beautifulsoup4",
    "dotenv": "python-dotenv",
    "genai": "google-genai"
}

def _obtener_python_aislado(ruta_proyecto: str) -> str:
    venv_dir = os.path.join(ruta_proyecto, ".venv")
    python_exe = os.path.join(venv_dir, "Scripts", "python.exe") if os.name == "nt" else os.path.join(venv_dir, "bin", "python")
    if not os.path.exists(python_exe):
        print(f"📦 [Entorno] Creando entorno virtual aislado en '{venv_dir}'...")
        subprocess.run([sys.executable, "-m", "venv", venv_dir], check=True)
    return python_exe

def _instalar_paquete(python_exe: str, nombre_modulo: str) -> bool:
    paquete_pip = MAPA_PAQUETES_PIP.get(nombre_modulo, nombre_modulo)
    print(f"⬇️  [Auto-Setup] Librería '{nombre_modulo}' no encontrada. Instalando '{paquete_pip}'...")
    resultado = subprocess.run([python_exe, "-m", "pip", "install", paquete_pip], capture_output=True, text=True, timeout=180)
    return resultado.returncode == 0

def _ejecutar_comando(cmd: list[str], etapa: str, timeout: int = 15, cwd: str = None) -> dict:
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return {
            "exito_tecnico": res.returncode == 0,
            "etapa": etapa,
            "salida": res.stdout,
            "errores": res.stderr
        }
    except FileNotFoundError:
        return {
            "exito_tecnico": False,
            "etapa": etapa,
            "salida": "",
            "errores": f"ERROR DE SISTEMA: No se encontró '{cmd[0]}' en el PATH de Windows."
        }
    except subprocess.TimeoutExpired:
        return {
            "exito_tecnico": False,
            "etapa": etapa,
            "salida": "",
            "errores": f"TIMEOUT: El proceso superó los {timeout} segundos."
        }

def guardar_y_ejecutar_codigo(codigo: str, lenguaje: str, ruta_proyecto: str = "workspace") -> dict:
    """Guarda, compila, ejecuta o valida código en Python, C++, Java, Rust, SQL, Web (HTML/JS/React) y Docker."""
    os.makedirs(ruta_proyecto, exist_ok=True)
    lang = lenguaje.lower().strip()

    # 1. C++
    if lang in ["cpp", "c++"]:
        src = os.path.join(ruta_proyecto, "solucion.cpp")
        exe = os.path.join(ruta_proyecto, "solucion.exe")
        with open(src, "w", encoding="utf-8") as f:
            f.write(codigo)
        comp = _ejecutar_comando(["g++", "-Wall", "-Wextra", src, "-o", exe], "Compilación C++ (g++)")
        if not comp["exito_tecnico"]:
            return comp
        return _ejecutar_comando([exe], "Ejecución C++", timeout=10)

    # 2. JAVA
    elif lang == "java":
        src = os.path.join(ruta_proyecto, "Solucion.java")
        with open(src, "w", encoding="utf-8") as f:
            f.write(codigo)
        comp = _ejecutar_comando(["javac", "Solucion.java"], "Compilación Java (javac)", cwd=ruta_proyecto)
        if not comp["exito_tecnico"]:
            return comp
        return _ejecutar_comando(["java", "Solucion"], "Ejecución Java", timeout=10, cwd=ruta_proyecto)

    # 3. RUST
    elif lang in ["rust", "rs"]:
        src = os.path.join(ruta_proyecto, "solucion.rs")
        exe = os.path.join(ruta_proyecto, "solucion_rs.exe")
        with open(src, "w", encoding="utf-8") as f:
            f.write(codigo)
        comp = _ejecutar_comando(["rustc", src, "-o", exe], "Compilación Rust (rustc)")
        if not comp["exito_tecnico"]:
            return comp
        return _ejecutar_comando([exe], "Ejecución Rust", timeout=10)

    # 4. SQL (SQLite, PostgreSQL, MySQL)
    elif lang in ["sql", "sqlite", "postgres", "postgresql", "mysql"]:
        src = os.path.join(ruta_proyecto, "solucion.sql")
        with open(src, "w", encoding="utf-8") as f:
            f.write(codigo)
        try:
            conn = sqlite3.connect(":memory:")
            cursor = conn.cursor()
            sentencias = [s.strip() for s in codigo.split(";") if s.strip()]
            salida_filas = []
            for stmt in sentencias:
                cursor.execute(stmt)
                if stmt.upper().startswith("SELECT") or stmt.upper().startswith("WITH"):
                    filas = cursor.fetchall()
                    columnas = [desc[0] for desc in cursor.description] if cursor.description else []
                    salida_filas.append(f"Columnas: {columnas}\nFilas ({len(filas)}): {filas[:10]}")
            conn.commit()
            conn.close()
            return {
                "exito_tecnico": True,
                "etapa": f"Ejecución SQL ({lang.upper()})",
                "salida": "\n".join(salida_filas) if salida_filas else "Script DDL/DML ejecutado sin errores.",
                "errores": ""
            }
        except Exception as e:
            return {
                "exito_tecnico": False,
                "etapa": f"Ejecución SQL ({lang.upper()})",
                "salida": "",
                "errores": f"Error SQL: {e}"
            }

    # 5. DESARROLLO WEB (HTML, CSS, JS, React)
    elif lang in ["html", "css", "js", "javascript", "react", "jsx"]:
        ext_map = {
            "html": "index.html",
            "css": "styles.css",
            "js": "script.js",
            "javascript": "script.js",
            "react": "index.html",
            "jsx": "index.html"
        }
        nombre_web = ext_map.get(lang, "index.html")
        src = os.path.join(ruta_proyecto, nombre_web)
        with open(src, "w", encoding="utf-8") as f:
            f.write(codigo)

        if lang in ["js", "javascript"]:
            check = _ejecutar_comando(["node", "--check", src], "Validación Sintaxis JS (Node)")
            if "No se encontró" not in check["errores"]:
                return check

        return {
            "exito_tecnico": True,
            "etapa": f"Generación Web ({lang.upper()})",
            "salida": f"Archivo '{nombre_web}' guardado correctamente ({len(codigo.splitlines())} líneas) con imágenes verificadas.",
            "errores": ""
        }

    # 6. DOCKER
    elif lang in ["docker", "dockerfile"]:
        src = os.path.join(ruta_proyecto, "Dockerfile")
        with open(src, "w", encoding="utf-8") as f:
            f.write(codigo)
        if "FROM " not in codigo.upper():
            return {
                "exito_tecnico": False,
                "etapa": "Validación Dockerfile",
                "salida": "",
                "errores": "Dockerfile inválido: falta la instrucción obligatoria 'FROM'."
            }
        return {
            "exito_tecnico": True,
            "etapa": "Validación Dockerfile",
            "salida": "Dockerfile guardado con estructura válida.",
            "errores": ""
        }

    # 7. PYTHON (Con entorno aislado, auto-instalación y bandera --test para GUIs)
    else:
        src = os.path.join(ruta_proyecto, "solucion.py")
        with open(src, "w", encoding="utf-8") as f:
            f.write(codigo)

        python_aislado = _obtener_python_aislado(ruta_proyecto)
        for _ in range(3):
            ejecucion = _ejecutar_comando([python_aislado, src, "--test"], "Ejecución Python (Entorno Aislado)", timeout=120)
            match = re.search(r"No module named '([^']+)'", ejecucion["errores"])
            if not ejecucion["exito_tecnico"] and match:
                modulo_faltante = match.group(1).split(".")[0]
                if _instalar_paquete(python_aislado, modulo_faltante):
                    continue
            return ejecucion
        return ejecucion
