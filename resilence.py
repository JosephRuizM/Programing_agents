import time
from google.genai.errors import ServerError, ClientError

def llamar_gemini_seguro(client, contents, config):
    modelos = ["gemini-2.5-flash", "gemini-3.5-flash-lite", "gemini-2.5-pro"]
    for _ in range(3):
        for modelo in modelos:
            try:
                return client.models.generate_content(model=modelo, contents=contents, config=config)
            except (ServerError, ClientError) as e:
                err_str = str(e)
                if any(cod in err_str for cod in ["503", "429", "404"]):
                    print(f" {modelo} no disponible ({err_str[:45]}...), probando respaldo en 3s...")
                    time.sleep(3)
                    continue
                raise e
    raise RuntimeError("Servidores de Gemini temporalmente saturados.")
