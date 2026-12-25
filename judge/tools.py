import os
import re
import subprocess
import sys

# Diccionario de paquetes cuyo nombre de importación difiere de su nombre en pip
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
    """Crea un entorno virtual .venv en la carpeta destino si no existe y devuelve la ruta a su python.exe."""
    venv_dir = os.path.join(ruta_proyecto, ".venv")
    python_exe = os.path.join(venv_dir, "Scripts", "python.exe") if os.name == "nt" else os.path.join(venv_dir, "bin", "python")

    if not os.path.exists(python_exe):
        print(f"📦 [Entorno] Creando entorno virtual aislado en '{venv_dir}'...")
        subprocess.run([sys.executable, "-m", "venv", venv_dir], check=True)

    return python_exe

def _instalar_paquete(python_exe: str, nombre_modulo: str) -> bool:
    """Instala el paquete faltante usando el pip del entorno virtual aislado."""
    paquete_pip = MAPA_PAQUETES_PIP.get(nombre_modulo, nombre_modulo)
    print(f"⬇️  [Auto-Setup] Librería '{nombre_modulo}' no encontrada. Instalando '{paquete_pip}'...")
    resultado = subprocess.run(
        [python_exe, "-m", "pip", "install", paquete_pip],
        capture_output=True,
        text=True,
        timeout=180
    )
    return resultado.returncode == 0

def guardar_y_ejecutar_codigo(codigo: str, lenguaje: str, ruta_proyecto: str = "workspace") -> dict:
    """
    Guarda el código en la carpeta destino, crea entorno virtual si es Python,
    auto-instala librerías faltantes y compila/ejecuta el programa.
    """
    os.makedirs(ruta_proyecto, exist_ok=True)
    lenguaje = lenguaje.lower().strip()

    if lenguaje in ["cpp", "c++"]:
        archivo_fuente = os.path.join(ruta_proyecto, "solucion.cpp")
        archivo_exe = os.path.join(ruta_proyecto, "solucion.exe")

        with open(archivo_fuente, "w", encoding="utf-8") as f:
            f.write(codigo)

        try:
            compilacion = subprocess.run(
                ["g++", "-Wall", "-Wextra", archivo_fuente, "-o", archivo_exe],
                capture_output=True,
                text=True,
                timeout=10
            )
        except FileNotFoundError:
            return {
                "exito_tecnico": False,
                "etapa": "Compilación (g++)",
                "salida": "",
                "errores": "ERROR DE SISTEMA: No se encontró 'g++' en el PATH de Windows."
            }

        if compilacion.returncode != 0:
            return {
                "exito_tecnico": False,
                "etapa": "Compilación (g++)",
                "salida": "",
                "errores": compilacion.stderr
            }

        try:
            ejecucion = subprocess.run([archivo_exe], capture_output=True, text=True, timeout=10)
            return {
                "exito_tecnico": ejecucion.returncode == 0,
                "etapa": "Ejecución C++",
                "salida": ejecucion.stdout,
                "errores": ejecucion.stderr
            }
        except subprocess.TimeoutExpired:
            return {
                "exito_tecnico": False,
                "etapa": "Ejecución C++",
                "salida": "",
                "errores": "TIMEOUT: El programa tardó más de 10 segundos."
            }

    else:  # Python con auto-instalación de librerías en entorno aislado
        archivo_py = os.path.join(ruta_proyecto, "solucion.py")
        with open(archivo_py, "w", encoding="utf-8") as f:
            f.write(codigo)

        python_aislado = _obtener_python_aislado(ruta_proyecto)

        # Hasta 3 intentos automáticos de instalación si el script importa varias librerías nuevas
        for _ in range(3):
            try:
                ejecucion = subprocess.run(
                    [python_aislado, archivo_py],
                    capture_output=True,
                    text=True,
                    timeout=30  # 30s para dar margen si entrena una red neuronal pequeña
                )
            except subprocess.TimeoutExpired:
                return {
                    "exito_tecnico": False,
                    "etapa": "Ejecución Python",
                    "salida": "",
                    "errores": "TIMEOUT: El script tardó más de 30 segundos."
                }

            # Detectar si falló por falta de alguna librería
            match = re.search(r"No module named '([^']+)'", ejecucion.stderr)
            if ejecucion.returncode != 0 and match:
                modulo_faltante = match.group(1).split(".")[0]
                if _instalar_paquete(python_aislado, modulo_faltante):
                    continue  # Vuelve a ejecutar el script ya con la librería instalada

            return {
                "exito_tecnico": ejecucion.returncode == 0,
                "etapa": "Ejecución Python (Entorno Aislado)",
                "salida": ejecucion.stdout,
                "errores": ejecucion.stderr
            }

        return {
            "exito_tecnico": False,
            "etapa": "Ejecución Python",
            "salida": "",
            "errores": ejecucion.stderr
        }
