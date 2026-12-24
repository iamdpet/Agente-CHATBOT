"""
Convierte el archivo .json de la cuenta de servicio de Google al formato de los
"Secrets" de Streamlit. Uso (en la carpeta del chatbot):

    python convertir_clave_google.py  archivo-descargado.json  ID_DE_LA_PLANILLA

Imprime el bloque para pegar en Streamlit (Manage app -> Settings -> Secrets),
debajo de la línea ANTHROPIC_API_KEY.
"""
import json
import sys

if len(sys.argv) != 3:
    sys.exit("Uso: python convertir_clave_google.py clave.json ID_DE_LA_PLANILLA")

datos = json.load(open(sys.argv[1], encoding="utf-8"))
print(f'SHEET_ID = "{sys.argv[2]}"\n')
print("[gcp_service_account]")
for k, v in datos.items():
    print(f"{k} = {json.dumps(v)}")
