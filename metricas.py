"""
Registro anónimo de uso del chatbot MDPET.

- Con credenciales de Google configuradas (st.secrets): escribe en una Google Sheet
  con tres pestañas: "visitas", "consultas" y "valoraciones".
- Sin credenciales (por ejemplo al correrlo en la PC): guarda en CSV dentro de la
  carpeta "metricas_local".
- Nunca interrumpe el chatbot: si algo falla, el registro se saltea en silencio.
- La escritura se hace en segundo plano para no demorar las respuestas.
"""
import csv
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import streamlit as st

# Hora argentina (UTC-3, sin horario de verano). No usa zoneinfo porque en
# Windows necesita el paquete extra "tzdata".
TZ = timezone(timedelta(hours=-3))

# Columnas de cada pestaña (el orden es el que aparece en la planilla)
HOJAS = {
    "visitas": ["fecha_hora", "id_sesion", "origen"],
    "consultas": ["fecha_hora", "id_consulta", "id_sesion", "origen", "n_pregunta",
                  "pregunta", "tipo", "encontro_dato", "segundos",
                  "tokens_entrada", "tokens_salida", "respuesta"],
    "valoraciones": ["fecha_hora", "id_consulta", "id_sesion", "valoracion"],
}

MAX_CARACTERES = 1000                     # recorte de textos largos
CARPETA_LOCAL = Path(__file__).parent / "metricas_local"

_lock = threading.Lock()
_hojas_abiertas = {}
_ultimo_error = {"msg": ""}       # para el indicador de estado de la barra lateral


@st.cache_resource(show_spinner=False)
def _libro():
    """Abre la Google Sheet una sola vez. Devuelve None si no hay credenciales."""
    try:
        import gspread
        credenciales = dict(st.secrets["gcp_service_account"])
        cliente = gspread.service_account_from_dict(credenciales)
        return cliente.open_by_key(st.secrets["SHEET_ID"])
    except Exception as e:
        _ultimo_error["msg"] = f"{type(e).__name__}: {e}"[:300]
        return None


def _hoja(libro, nombre):
    """Devuelve la pestaña pedida; si no existe la crea con sus encabezados."""
    with _lock:
        if nombre in _hojas_abiertas:
            return _hojas_abiertas[nombre]
        import gspread
        try:
            ws = libro.worksheet(nombre)
        except gspread.WorksheetNotFound:
            ws = libro.add_worksheet(title=nombre, rows=1000, cols=len(HOJAS[nombre]))
            ws.append_row(HOJAS[nombre], value_input_option="RAW")
        _hojas_abiertas[nombre] = ws
        return ws


def _limpiar(valor):
    if isinstance(valor, bool):
        return "SI" if valor else "NO"
    if isinstance(valor, (int, float)):
        return valor
    texto = str(valor or "").replace("\r", " ").strip()
    if len(texto) > MAX_CARACTERES:
        texto = texto[:MAX_CARACTERES] + " […]"
    # Evita que un texto que empieza con = + - @ se interprete como fórmula
    if texto[:1] in ("=", "+", "-", "@"):
        texto = "'" + texto
    return texto


def _guardar_local(nombre, valores):
    try:
        CARPETA_LOCAL.mkdir(exist_ok=True)
        ruta = CARPETA_LOCAL / f"{nombre}.csv"
        with _lock:
            nuevo = not ruta.exists()
            with open(ruta, "a", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f, delimiter=";")
                if nuevo:
                    w.writerow(HOJAS[nombre])
                w.writerow(valores)
    except Exception:
        pass


def _escribir(libro, nombre, valores):
    if libro is not None:
        try:
            _hoja(libro, nombre).append_row(valores, value_input_option="USER_ENTERED")
            _ultimo_error["msg"] = ""
            return
        except Exception as e:
            _ultimo_error["msg"] = f"{type(e).__name__}: {e}"[:300]
    _guardar_local(nombre, valores)


def _pista(err: str) -> str:
    """Traduce el error técnico a qué hay que revisar."""
    e = err.lower()
    if "gspread" in e and "module" in e:
        return "Falta 'gspread' en requirements.txt (paso 3)."
    if "gcp_service_account" in e or "sheet_id" in e or "no secrets" in e:
        return "Los Secrets de Streamlit no tienen los datos de Google (paso 5)."
    if "has not been used" in e or "disabled" in e:
        return "Falta habilitar la Google Sheets API (paso 4.2)."
    if ("spreadsheetnotfound" in e or "permission" in e or "403" in e
            or "404" in e or "not found" in e):
        return ("La planilla no está compartida como Editor con el correo de la "
                "cuenta de servicio, o el SHEET_ID está mal (pasos 4.1 y 4.4).")
    if "private key" in e or "pem" in e or "invalid_grant" in e or "jwt" in e:
        return "La clave de Google está mal pegada en los Secrets (paso 5)."
    return "Revisar los pasos 4 y 5."


def estado():
    """(icono, texto) para mostrar si las métricas se están guardando bien."""
    libro = _libro()
    err = _ultimo_error["msg"]
    if libro is not None and not err:
        return "✅", "Métricas: conectado a Google Sheets."
    try:
        tiene_google = ("gcp_service_account" in st.secrets) or ("SHEET_ID" in st.secrets)
    except Exception:
        tiene_google = False
    if not tiene_google:
        return "💾", "Métricas: sin Google configurado, se guardan en CSV local (metricas_local)."
    return "⚠️", f"Métricas: NO se guardan en Google. {_pista(err)}\n\nDetalle: {err}"


def id_nuevo() -> str:
    return uuid.uuid4().hex[:12]


def registrar(nombre: str, datos: dict) -> None:
    """Agrega una fila a la pestaña 'nombre'. No bloquea ni lanza errores."""
    try:
        datos = {"fecha_hora": datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S"), **datos}
        valores = [_limpiar(datos.get(col, "")) for col in HOJAS[nombre]]
        libro = _libro()
        threading.Thread(target=_escribir, args=(libro, nombre, valores),
                         daemon=True).start()
    except Exception:
        pass
