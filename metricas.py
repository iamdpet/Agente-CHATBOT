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


@st.cache_resource(show_spinner=False)
def _libro():
    """Abre la Google Sheet una sola vez. Devuelve None si no hay credenciales."""
    try:
        import gspread
        credenciales = dict(st.secrets["gcp_service_account"])
        cliente = gspread.service_account_from_dict(credenciales)
        return cliente.open_by_key(st.secrets["SHEET_ID"])
    except Exception:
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
            return
        except Exception:
            pass
    _guardar_local(nombre, valores)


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
