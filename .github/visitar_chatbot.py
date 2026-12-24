"""
Visita el chatbot con un navegador real para que Streamlit Community Cloud
no lo ponga a dormir. Si lo encuentra dormido, toca el botón para despertarlo.
Lo ejecuta el GitHub Action "Mantener despierto el chatbot".
"""
import os
import re
import sys
import time

from playwright.sync_api import sync_playwright

URL = os.environ.get("URL_APP",
      "https://agente-chatbot-qjattlfemyeie42dc7wkfx.streamlit.app/?origen=robot")
TEXTO_APP = "Mar del Plata Entre Todos"          # aparece cuando el chatbot cargó
BOTON_DESPERTAR = re.compile(r"get this app back up|wake", re.I)


def buscar_en_frames(page, accion):
    for frame in page.frames:
        try:
            resultado = accion(frame)
            if resultado:
                return resultado
        except Exception:
            pass
    return None


def app_cargada(page):
    return buscar_en_frames(page, lambda f: f.get_by_text(TEXTO_APP).count() > 0)


def tocar_despertar(page):
    def accion(f):
        boton = f.get_by_role("button", name=BOTON_DESPERTAR)
        if boton.count() > 0:
            boton.first.click()
            return True
    return buscar_en_frames(page, accion)


with sync_playwright() as p:
    navegador = p.chromium.launch()
    page = navegador.new_page()
    print(f"Visitando {URL}")
    page.goto(URL, wait_until="domcontentloaded", timeout=90_000)

    desperto = False
    limite = time.time() + 240          # hasta 4 minutos para despertar y cargar
    while time.time() < limite:
        if app_cargada(page):
            print("OK: el chatbot está despierto." + (" (se despertó ahora)" if desperto else ""))
            time.sleep(15)              # quedarse un momento para que cuente la visita
            navegador.close()
            sys.exit(0)
        if not desperto and tocar_despertar(page):
            print("El chatbot estaba dormido: se tocó el botón para despertarlo.")
            desperto = True
        time.sleep(5)

    page.screenshot(path="pantalla_error.png", full_page=True)
    navegador.close()
    print("ERROR: el chatbot no cargó en 4 minutos.")
    sys.exit(1)
