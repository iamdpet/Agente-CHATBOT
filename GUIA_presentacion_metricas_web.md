# Guía: presentación, diseño, métricas y burbuja en la web (chatbot MDPET)

## Qué cambió

| Archivo | Qué es |
|---|---|
| `chatbot_mdpet.py` | Versión nueva: saludo con alcance, diseño con logo y colores oficiales, registro de métricas y 👍/👎 en cada respuesta |
| `metricas.py` | **Nuevo.** Registra visitas, consultas y valoraciones en Google Sheets (o en CSV si no hay Google configurado) |
| `assets/logo_mdpet.png`, `assets/icono_mdpet.png` | **Nuevos.** Logo del encabezado e ícono del chatbot |
| `.streamlit/config.toml` | **Nuevo.** Colores del tema |
| `.streamlit/secrets_EJEMPLO.toml` | Modelo de los Secrets (clave de Anthropic + Google). **No se sube con datos reales** |
| `convertir_clave_google.py` | Ayuda para pasar la clave de Google al formato de Streamlit |
| `wordpress_burbuja_chatbot.html` | Código de la burbuja flotante para la web |

Los textos de presentación están todos juntos en `chatbot_mdpet.py`, en las variables
`SALUDO`, `MENSAJE_FUERA_ALCANCE` y `AVISO_PIE`. Para cambiar la redacción, se editan ahí.

---

## Paso 1 — Copiar los archivos

Copiar todo a **las dos carpetas** (la local de OneDrive y `C:\GitHub\Agente-CHATBOT\`),
respetando las subcarpetas `assets` y `.streamlit`.

En `C:\GitHub\Agente-CHATBOT\`:

1. Abrir `requirements.txt` y agregar estas dos líneas (si `streamlit` ya figura con
   versión fija, que sea 1.39 o mayor):
   ```
   gspread>=6
   streamlit>=1.39
   ```
2. Abrir (o crear) el archivo `.gitignore` y agregar:
   ```
   .streamlit/secrets.toml
   metricas_local/
   *.json
   ```
   Así la clave de Google nunca se sube por error.

En la PC hay que instalar una sola vez: `pip install gspread`

---

## Paso 2 — Crear la planilla de métricas y la cuenta de Google (una sola vez)

1. **Planilla:** en Google Drive crear una hoja vacía llamada, por ejemplo,
   `Métricas chatbot MDPET`. Copiar su ID: es la parte de la dirección entre `/d/` y `/edit`.
2. **Proyecto de Google Cloud:** entrar a https://console.cloud.google.com con la cuenta
   de Google de MDPET → crear un proyecto nuevo (por ejemplo `chatbot-mdpet`).
3. **Activar la API:** menú *APIs y servicios → Biblioteca* → buscar **Google Sheets API**
   → *Habilitar*.
4. **Cuenta de servicio:** *IAM y administración → Cuentas de servicio → Crear cuenta de
   servicio*. Nombre: `chatbot-metricas`. No hace falta asignarle roles → *Listo*.
5. **Clave:** abrir la cuenta creada → pestaña *Claves → Agregar clave → Crear clave
   nueva → JSON*. Se descarga un archivo `.json`. **Guardarlo fuera de la carpeta de
   GitHub** y no compartirlo.
6. **Compartir la planilla:** en la Google Sheet, *Compartir* → pegar el correo de la
   cuenta de servicio (termina en `iam.gserviceaccount.com`; está dentro del `.json` como
   `client_email`) → permiso **Editor**.

> Si Google no deja crear la clave (aviso de "política de la organización"), crear el
> proyecto con una cuenta de Gmail común en lugar de la de Workspace.

---

## Paso 3 — Cargar los Secrets en Streamlit

1. En la carpeta del chatbot, abrir una terminal y correr:
   ```
   python convertir_clave_google.py  "ruta\al\archivo.json"  ID_DE_LA_PLANILLA
   ```
   Imprime un bloque de texto.
2. En Streamlit: *Manage app → Settings → Secrets*. Debajo de la línea
   `ANTHROPIC_API_KEY = "..."` que ya está, **pegar el bloque completo** → *Save*.
3. *Reboot app* y esperar 2-3 minutos.
4. Abrir el chatbot, hacer una pregunta y revisar la planilla: tienen que aparecer solas
   las pestañas **visitas**, **consultas** y **valoraciones** con sus filas.

**Recomendación:** no configurar Google en la PC. Así las pruebas locales se guardan en
`metricas_local\*.csv` y no se mezclan con el uso real.

---

## Paso 4 — Poner la burbuja en la web (WordPress)

1. En WordPress: *Plugins → Añadir nuevo* → buscar **WPCode** (Insert Headers and
   Footers) → instalar y activar.
2. *Code Snippets → Add Snippet → Add Your Custom Code* → tipo **HTML Snippet**.
3. Pegar **todo** el contenido de `wordpress_burbuja_chatbot.html`.
4. Ubicación (*Insert Method / Location*): **Site Wide Footer**. Activar y guardar.
5. Revisar la web en computadora y en el celular.

Detalles:
- La dirección de la app está en la línea `var URL_APP = "..."` del código. Si algún día
  cambia la URL de Streamlit, se cambia solo ahí.
- La app se carga recién cuando alguien hace clic en la burbuja, así no hace lenta la página.
- En el celular, el chat se abre a pantalla completa.
- Si la burbuja tapa la barra de accesibilidad del sitio, cambiar `right:20px` /
  `bottom:20px` en las primeras líneas del código.
- Si el sitio usa Google Analytics, cada apertura se registra como evento `abrir_chatbot`.
- Si la app de Streamlit estuvo un tiempo sin visitas, "se duerme". La primera persona
  verá un mensaje de carga y, a veces, el botón de Streamlit para despertarla.

---

## Qué mide la planilla

**visitas:** una fila por cada vez que alguien abre el chatbot.
- `origen` = `web` (desde la burbuja), `web_pestana` (desde el botón ⤢) o `directo` (por el link de Streamlit).

**consultas:** una fila por pregunta.
- `tipo`: `directo` / `evolucion` (dato de la base), `sql`, `chroma` (informes PDF),
  `ambos`, `sin_datos`, `fuera_alcance`, `error`.
- `encontro_dato`: SI/NO. Las preguntas con NO muestran qué falta o qué hay que mejorar.
- `segundos`: tiempo de respuesta.
- `tokens_entrada` / `tokens_salida`: consumo de Claude. Para el costo en dólares, se
  multiplica por el precio por millón de tokens del modelo que figura en `config_chatbot.json`.
  Si los dos son 0, la respuesta no usó IA.
- `n_pregunta`: número de pregunta dentro de la misma visita.

**valoraciones:** 👍 (`util`) o 👎 (`no_util`). Se cruza con `consultas` por `id_consulta`.

Ideas de indicadores con una tabla dinámica: visitas por semana, preguntas por visita,
% de consultas con dato encontrado, temas más consultados, % de 👍 y costo mensual.

**Privacidad:** no se guarda nombre, IP ni ningún dato personal; solo un código al azar
por visita. El chat le avisa al usuario que las consultas se registran de forma anónima.
