"""Puente sobre el río María Aguilar: lo que muestran las fotos.

App en tres pestañas:

  La historia            para la ciudadanía, sin tecnicismos. Lo esencial arriba (nombre de la
                         obra como título, subtítulo con el periodo observado, tres líneas de
                         color y la fuente), un recorrido en tres partes (cómo estaba la obra
                         al inicio, qué cambió: un paso por hito, con foto fija que cambia al
                         desplazarse; y cómo está hoy: time-lapse) y un cierre de dos frases.
  Explorar y verificar   para comprobar lo que muestra la historia: detalle de cualquier día y
                         comparador libre de dos fechas.
  Ficha técnica          para verificar: cobertura por mes, fotos por mes (un punto por foto),
                         motivos de exclusión, índice de cambio visual, método y descargas.

Solo lee archivos de app/ (generados por src/06_fotos_app.py y src/07_indice_cambio.py), así
que funciona desplegada sin las fotos originales. Las fotos de app/static/ se sirven por URL
(server.enableStaticServing en .streamlit/config.toml). Nada depende de un número fijo de
hitos: todo se calcula de app/datos.

Uso local:
  streamlit run app/streamlit_app.py
"""

from __future__ import annotations

import html
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

APP = Path(__file__).resolve().parent
DATOS = APP / "datos"
REPO_URL = "https://github.com/samuel-salazarC/proyecto-integrador-III"
NOTA_URL = f"{REPO_URL}/blob/main/docs/nota_metodologica.md"
FUENTE = "Contraloría General de la República (CGR), cámara del proyecto dIAra"
NOMBRE_OBRA = "Puente sobre el río María Aguilar"

# Estado de cada día (dias.csv)
UTIL = "hay foto útil"
NO_SE_VE = "hay foto pero no se ve la obra"
SIN_FOTO = "no hay foto"
ESTADOS = [UTIL, NO_SE_VE, SIN_FOTO]
CLAVE_ESTADO = {UTIL: "util", NO_SE_VE: "nose", SIN_FOTO: "sin"}
LEYENDA = {UTIL: "Con foto útil", NO_SE_VE: "Con fotos, sin vista de la obra", SIN_FOTO: "Sin foto"}

# Estado de cada foto (fotos.csv), en el orden en que se dibujan
ESTADOS_FOTO = ["útil", "excluida por calidad", "de noche", "sin vista de la obra"]
CLAVE_FOTO = {"útil": "util", "excluida por calidad": "calidad", "de noche": "noche", "sin vista de la obra": "sinvista"}

# Motivos de exclusión (columnas de dias.csv) con el criterio de 01 y 04
MOTIVOS = [
    ("excluidas_nocturna", "Nocturna", "Tomada fuera del horario de 06:00 a 17:59."),
    ("excluidas_luz_insuficiente", "Luz insuficiente",
     "Brillo medio menor a 30 (de 255) o más del 80 % de la imagen subexpuesta."),
    ("excluidas_dia_sin_vista", "Día sin vista de la obra", "La cámara no apuntaba a la obra ese día."),
    ("excluidas_calidad", "Calidad", "Dañada, sobreexpuesta, empañada o iluminada solo por focos al atardecer."),
    ("excluidas_orientacion_dudosa", "Orientación dudosa",
     "No fue posible determinar con confianza la orientación de la imagen."),
    ("excluidas_ilegible", "Ilegible", "El archivo no pudo abrirse."),
]

# Colores. Azul = hay evidencia de la obra; bermellón = no la hay (Okabe-Ito, aptos para
# daltonismo). Para el estado de cada foto se suman ocre (excluida por calidad) y violeta (de
# noche); la paleta de cuatro se validó con el validador de la skill de visualización en claro
# y oscuro (separación para daltonismo y contraste ≥ 3:1). Nunca se usa solo el color: hay
# forma, posición o etiqueta.
COLORES = {
    "light": {"si": "#0072B2", "si_texto": "#FFFFFF", "no": "#D55E00", "no_suave": "#F0B48C", "tinta": "#1A1A19",
              "tenue": "#66635C", "fondo": "#FBFAF7", "fondo2": "#F1EFE9", "borde": "#DEDBD3",
              "hueco": "rgba(213,94,0,0.10)", "banda": "rgba(0,114,178,0.10)",
              "util": "#0072B2", "calidad": "#B07D00", "noche": "#7650B8", "sinvista": "#D55E00"},
    "dark": {"si": "#3D9BE0", "si_texto": "#10100F", "no": "#E8743B", "no_suave": "#7E3A16", "tinta": "#EDEBE6",
             "tenue": "#A8A59D", "fondo": "#141413", "fondo2": "#1F1F1D", "borde": "#3A3936",
             "hueco": "rgba(232,116,59,0.16)", "banda": "rgba(61,155,224,0.16)",
             "util": "#3D9BE0", "calidad": "#C8921A", "noche": "#9C78E0", "sinvista": "#E8743B"},
}
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
MESES_LARGO = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
               "septiembre", "octubre", "noviembre", "diciembre"]
DIAS = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]
DIAS_LARGO = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
NUMEROS = ["cero", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve", "diez",
           "once", "doce", "trece", "catorce", "quince", "dieciséis", "diecisiete", "dieciocho",
           "diecinueve", "veinte"]
# Hito que marca el puente en uso (frase de estado y cifras): se busca esta palabra en el
# título. Si ningún hito la tiene, se usa el último cambio visible.
PALABRA_PUENTE_EN_USO = "vehículos"
FOTO_RADIO = "10px"
FOTO_PROPORCION = "5 / 4"
FOTO_ANCHO, FOTO_ALTO = 960, 768  # tamaño de las fotos de app/static/fotos
ANCHO_CONTENIDO = 1320  # px de contenido en pantallas de computadora (contenedor de 1400 con márgenes)
MINUTOS_LEJOS_MEDIODIA = 30  # en el time-lapse se señala la hora si la foto se aleja más de esto de las 12:00
TOTAL_PARTES = 3
# Qué muestra cada vista de la cámara (vistas.csv); una vista sin descripción se nombra solo por su número.
DESCRIPCION_VISTA = {1: "el puente de frente", 2: "casi solo tráfico"}

st.set_page_config(page_title="Puente sobre el río María Aguilar: lo que muestran las fotos", page_icon="🌉",
                   layout="wide")


# ============================================================================
# Datos
# ============================================================================

@st.cache_data
def cargar() -> dict[str, pd.DataFrame]:
    dias = pd.read_csv(DATOS / "dias.csv", parse_dates=["fecha", "fecha_hora_foto"])
    fotos = pd.read_csv(DATOS / "fotos.csv", parse_dates=["fecha"])
    hitos = pd.read_csv(DATOS / "hitos.csv", parse_dates=["fecha_inicio", "fecha_fin", "fecha_hora_antes", "fecha_hora_despues"])
    vistas = pd.read_csv(DATOS / "vistas.csv", parse_dates=["fecha_inicio", "fecha_fin"])
    alineacion = pd.read_csv(DATOS / "alineacion_dia.csv", parse_dates=["fecha"])
    indice = pd.read_csv(DATOS / "indice_cambio.csv", parse_dates=["fecha", "fecha_anterior"])
    for tabla in (dias, hitos, vistas, alineacion, indice):
        tabla["vista"] = tabla["vista"].astype("Int64")
    # Solo los hitos marcados para «La historia» (columna en_historia de hitos.csv); se numeran
    # 1..N por fecha y ese número es el mismo en todo el sitio. hitos.csv completo sigue en Descargas.
    if "en_historia" in hitos:
        hitos = hitos[hitos["en_historia"].astype(str).str.strip().str.lower().isin(["sí", "si"])]
    hitos = hitos.sort_values(["fecha_inicio", "fecha_fin"]).reset_index(drop=True)
    hitos["numero"] = range(1, len(hitos) + 1)
    fotos["mes"] = fotos["fecha"].dt.to_period("M")
    fotos["hora_h"] = fotos["hora"].str[:2].astype(int)
    return {"dias": dias, "fotos": fotos, "hitos": hitos, "vistas": vistas, "alineacion": alineacion,
            "indice": indice}


def url_foto(ruta: str) -> str:
    """static/fotos/x.jpg (relativa a app/) -> URL que sirve Streamlit."""
    return f"app/{ruta}"


def tramos_sin_evidencia(dias: pd.DataFrame) -> pd.DataFrame:
    """Rachas de días consecutivos sin foto útil (inicio, fin, días), de la más larga a la más corta."""
    sin = dias["estado"].ne(UTIL)
    grupo = (sin != sin.shift()).cumsum()
    rachas = dias[sin].groupby(grupo[sin])["fecha"].agg(["min", "max", "size"])
    return rachas.rename(columns={"min": "inicio", "max": "fin", "size": "dias"}).sort_values("dias", ascending=False)


def cambios_de_vista(vistas: pd.DataFrame) -> pd.Series:
    return vistas.sort_values("fecha_inicio")["fecha_inicio"].iloc[1:]


def hito_en_uso(hitos: pd.DataFrame) -> pd.Series | None:
    en_uso = hitos[hitos["titulo"].str.contains(PALABRA_PUENTE_EN_USO, case=False, na=False)]
    return None if en_uso.empty else en_uso.iloc[0]


def utiles(dias: pd.DataFrame) -> pd.DataFrame:
    return dias[dias["estado"].eq(UTIL)].set_index("fecha", drop=False)


# ============================================================================
# Formato
# ============================================================================

def fecha(f: pd.Timestamp, dia_semana: bool = False, anio: bool = True) -> str:
    """Fecha corta: '19 nov 2025' (con dia_semana: 'mié 19 nov 2025')."""
    texto = f"{f.day} {MESES[f.month - 1]}" + (f" {f.year}" if anio else "")
    return f"{DIAS[f.weekday()]} {texto}" if dia_semana else texto


def fecha_larga(f: pd.Timestamp, dia_semana: bool = False) -> str:
    """Fecha para leer en una frase: '19 de noviembre de 2025'."""
    texto = f"{f.day} de {MESES_LARGO[f.month - 1]} de {f.year}"
    return f"{DIAS_LARGO[f.weekday()]} {texto}" if dia_semana else texto


def rango(a: pd.Timestamp, b: pd.Timestamp) -> str:
    if a == b:
        return fecha(a)
    if a.year == b.year and a.month == b.month:
        return f"{a.day}–{b.day} {MESES[a.month - 1]} {a.year}"
    if a.year == b.year:
        return f"{fecha(a, anio=False)} – {fecha(b)}"
    return f"{fecha(a)} – {fecha(b)}"


def rango_largo(a: pd.Timestamp, b: pd.Timestamp) -> str:
    """'del 6 de febrero al 3 de marzo de 2026' (el año se repite solo si cambia)."""
    inicio = f"{a.day} de {MESES_LARGO[a.month - 1]}" + ("" if a.year == b.year else f" de {a.year}")
    return f"del {inicio} al {fecha_larga(b)}"


def mes_largo(periodo: pd.Period) -> str:
    return f"{mayuscula(MESES_LARGO[periodo.month - 1])} de {periodo.year}"


def hora(f: pd.Timestamp) -> str:
    return f"{f.hour}:{f.minute:02d}"


def miles(n: float) -> str:
    """21644 -> '21 644' (espacio fino como separador de miles)."""
    return f"{int(n):,}".replace(",", " ")


def decimal(x: float, d: int = 1) -> str:
    """1.5 -> '1,5' (coma decimal)."""
    return f"{x:.{d}f}".replace(".", ",")


def plural(n: int, singular: str, plural_: str | None = None) -> str:
    return f"{miles(n)} {singular if n == 1 else (plural_ or singular + 's')}"


def palabra(n: int, mayus: bool = False) -> str:
    texto = NUMEROS[n] if 0 <= n < len(NUMEROS) else str(n)
    return mayuscula(texto) if mayus else texto


def cambios_principales(n: int) -> str:
    """'un cambio principal', 'cinco cambios principales' (los hitos de «La historia»)."""
    return "un cambio principal" if n == 1 else f"{palabra(n)} cambios principales"


def de_los_cambios(n: int) -> str:
    """'el cambio' o 'cada uno de los cinco cambios' (bandas del índice)."""
    return "el cambio" if n == 1 else f"cada uno de los {palabra(n)} cambios"


def mayuscula(texto: str) -> str:
    return texto[:1].upper() + texto[1:]


def minuscula(texto: str) -> str:
    return texto[:1].lower() + texto[1:]


def alt_foto(f: pd.Timestamp, extra: str = "") -> str:
    return (f"Foto de la cámara tomada el {fecha_larga(f, dia_semana=True)} a las {hora(f)}: "
            f"vista del puente sobre el río María Aguilar y la vía a su alrededor.{(' ' + extra) if extra else ''}")


def tema() -> str:
    try:
        return "dark" if st.context.theme.type == "dark" else "light"
    except Exception:
        return "light"


# ============================================================================
# Alineación (alineacion_dia.csv, de 07): cada día al marco del primer día de su vista
# ============================================================================

def matriz_dia(alineacion: pd.DataFrame, f: pd.Timestamp) -> np.ndarray | None:
    fila = alineacion[alineacion["fecha"].eq(f)]
    if fila.empty:
        return None
    m = fila.iloc[0]
    return np.array([[m.m00, m.m01, m.m02], [m.m10, m.m11, m.m12], [0, 0, 1]], dtype=float)


def matriz_entre(alineacion: pd.DataFrame, a: pd.Timestamp, b: pd.Timestamp) -> np.ndarray | None:
    """Puntos de la foto del día a -> foto del día b (misma vista)."""
    ta, tb = matriz_dia(alineacion, a), matriz_dia(alineacion, b)
    return None if ta is None or tb is None else tb @ np.linalg.inv(ta)


def transformacion_css(inversa: np.ndarray) -> dict:
    """Traslación, giro y escala CSS (origen al centro) que llevan una foto a otro marco.
    `inversa` lleva puntos de esa foto al marco de destino."""
    centro = np.array([FOTO_ANCHO / 2, FOTO_ALTO / 2, 1.0])
    desplazamiento = (inversa @ centro)[:2] - centro[:2]
    return {"tx": round(desplazamiento[0] / FOTO_ANCHO * 100, 4), "ty": round(desplazamiento[1] / FOTO_ALTO * 100, 4),
            "rot": round(float(np.degrees(np.arctan2(inversa[1, 0], inversa[0, 0]))), 4),
            "escala": round(float(np.hypot(inversa[0, 0], inversa[1, 0])), 5)}


def ventana_comun(inversas: list[np.ndarray]) -> dict:
    """Recorte (zoom y esquina, en % del marco) que oculta los bordes sin imagen de todas las fotos."""
    izq, arr, der, aba = 0.0, 0.0, float(FOTO_ANCHO), float(FOTO_ALTO)
    esquinas = np.array([[0, FOTO_ANCHO, 0, FOTO_ANCHO], [0, 0, FOTO_ALTO, FOTO_ALTO], [1, 1, 1, 1]])
    for inv in inversas:
        e = inv @ esquinas
        izq, der = max(izq, e[0, 0], e[0, 2]), min(der, e[0, 1], e[0, 3])
        arr, aba = max(arr, e[1, 0], e[1, 1]), min(aba, e[1, 2], e[1, 3])
    zoom = max(FOTO_ANCHO / (der - izq), FOTO_ALTO / (aba - arr)) * 1.005
    vx = min(max((izq + der) / 2 - FOTO_ANCHO / zoom / 2, izq), der - FOTO_ANCHO / zoom)
    vy = min(max((arr + aba) / 2 - FOTO_ALTO / zoom / 2, arr), aba - FOTO_ALTO / zoom)
    return {"zoom": round(zoom, 5), "vx": round(vx / FOTO_ANCHO * 100, 4), "vy": round(vy / FOTO_ALTO * 100, 4)}


def ajuste_par(alineacion: pd.DataFrame, a: pd.Timestamp, b: pd.Timestamp) -> dict | None:
    """Ajuste CSS que lleva la foto de b al marco de la de a, con el recorte común."""
    total = matriz_entre(alineacion, a, b)
    if total is None:
        return None
    inversa = np.linalg.inv(total)
    return {**transformacion_css(inversa), **ventana_comun([np.eye(3), inversa])}


# ============================================================================
# Estilo
# ============================================================================

def estilos(c: dict) -> None:
    st.html(f"""<style>
/* La barra superior de Streamlit (menú; en Community Cloud también Fork y GitHub) es fija, opaca y
   mide 3.75rem (sizes.headerHeight de Streamlit; 64 px medidos tanto en local como en Cloud). El
   contenido empieza debajo de ella, con un respiro, para que las pestañas se vean completas. */
[data-testid="stMainBlockContainer"] {{ max-width: 1400px;
    padding: calc(3.75rem + 0.75rem) clamp(1rem, 4vw, 4rem) 5rem; }}
/* Computadora y proyector: letra base más grande (el celular queda en 17 px, theme.baseFontSize).
   Todo lo que se mide en rem crece con ella. */
@media (min-width: 1200px) {{ html {{ font-size: 18px; }} }}
@media (min-width: 1600px) {{ html {{ font-size: 19px; }} }}
h1, h2, h3 {{ font-family: "Source Serif 4", Georgia, serif !important; }}
[data-testid="stHeadingWithActionElements"] h2, [data-testid="stHeadingWithActionElements"] h3 {{ padding-top: 0.2rem !important; }}
h1 {{ font-size: clamp(2rem, 1.3rem + 3.2vw, 3.8rem) !important; line-height: 1.05 !important;
      letter-spacing: -0.02em; padding-bottom: 0.3rem !important; }}
h2 {{ font-size: clamp(1.5rem, 1.15rem + 1.8vw, 2.6rem) !important; line-height: 1.12 !important; letter-spacing: -0.01em; }}
h3 {{ font-size: clamp(1.2rem, 1.05rem + 0.8vw, 1.6rem) !important; line-height: 1.2 !important; }}
[data-testid="stMarkdownContainer"] p, [data-testid="stCaptionContainer"] p {{ max-width: 68ch; }}

/* Pestañas como en la v1: sin fondo ni bordes de botón, texto en negrita y zona táctil de 44 px.
   La activa lleva una línea inferior gruesa en azul «si»; las demás, texto suave que se oscurece
   al pasar el mouse. Una línea fina bajo toda la fila las agrupa. En pantallas angostas pasan a
   una segunda fila en vez de cortar los nombres. */
[role="tablist"]:has(> [data-testid="stTab"]) {{ display: flex; gap: 1.6rem; overflow-x: auto; scrollbar-width: none;
    padding: 4px 4px 0; border: 0; box-shadow: inset 0 -1px 0 {c['borde']}; }}
[role="tablist"] > [data-testid="stTab"] {{ display: flex; align-items: center; flex-shrink: 0; min-height: 44px;
    padding: 0.35rem 0.15rem; margin: 0; border: 0; border-bottom: 4px solid transparent; border-radius: 0;
    background: transparent; cursor: pointer; transition: color 0.15s ease, border-color 0.15s ease; }}
[role="tablist"] > [data-testid="stTab"] p {{ margin: 0; font-size: 1.12rem; font-weight: 700; line-height: 1.2;
    white-space: nowrap; color: {c['tenue']}; transition: color 0.15s ease; }}
[role="tablist"] > [data-testid="stTab"]:hover {{ background: transparent; }}
[role="tablist"] > [data-testid="stTab"]:hover p {{ color: {c['tinta']}; }}
[role="tablist"] > [data-testid="stTab"][aria-selected="true"] {{ border-bottom-color: {c['si']}; }}
[role="tablist"] > [data-testid="stTab"][aria-selected="true"] p {{ color: {c['tinta']}; }}
[role="tablist"] > [data-testid="stTab"]:focus-visible {{ outline: 3px solid {c['tinta']}; outline-offset: -1px;
    border-radius: 0.3rem 0.3rem 0 0; }}
[role="tablist"] > [data-testid="stTab"] .react-aria-SelectionIndicator {{ display: none; }}
@media (prefers-reduced-motion: reduce) {{
  [role="tablist"] > [data-testid="stTab"], [role="tablist"] > [data-testid="stTab"] p {{ transition: none; }}
}}
@media (max-width: 640px) {{
  [role="tablist"]:has(> [data-testid="stTab"]) {{ flex-wrap: wrap; overflow-x: visible; column-gap: 1.1rem; }}
}}
@media (max-width: 420px) {{
  [role="tablist"]:has(> [data-testid="stTab"]) {{ column-gap: 0.65rem; padding: 4px 0 0; }}
  [role="tablist"] > [data-testid="stTab"] {{ padding: 0.35rem 0; }}
  [role="tablist"] > [data-testid="stTab"] p {{ font-size: 0.92rem; }}
}}
/* Cambio de pestaña. Streamlit vacía el panel anterior antes de recibir el nuevo: el alto mínimo
   evita que la página se encoja y el navegador mueva el scroll (las pestañas no saltan), y el
   fundido tapa la carga del contenido a trozos. Se dispara al pasar el panel de oculto a visible. */
[data-testid="stTabPanel"] {{ min-height: 100dvh; animation: panel-aparece 250ms ease-out both; }}
@keyframes panel-aparece {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
@media (prefers-reduced-motion: reduce) {{ [data-testid="stTabPanel"] {{ animation: none; }} }}
/* Componente invisible de las pestañas: foco con flechas y desplazamiento al cambiar (no ocupa espacio) */
.st-key-foco_pestanas {{ display: none; }}
/* Destinos de los saltos: quedan bajo la barra superior de Streamlit */
.ancla {{ scroll-margin-top: 4.5rem; outline: none; }}
/* Aviso solo en celular (Ficha técnica) */
.solo-celular {{ display: none; }}
/* Índice de cambio: en celular el gráfico conserva un ancho legible y se desplaza en horizontal */
@media (max-width: 640px) {{
  .solo-celular {{ display: block; margin: 0.2rem 0 0.4rem; font-size: 0.85rem; color: {c['tenue']}; }}
  .st-key-indice {{ overflow-x: auto; }}
  .st-key-indice > div {{ min-width: 720px; }}
}}

/* Textos */
.kicker {{ text-transform: uppercase; letter-spacing: 0.09em; font-size: 0.78rem; font-weight: 700;
           color: {c['tenue']}; margin: 0; }}
.bajada {{ font-size: clamp(1.05rem, 1rem + 0.35vw, 1.25rem); line-height: 1.45; color: {c['tenue']};
           max-width: 60ch; margin: 0; }}
.subtitulo {{ margin: 0 0 1.4rem; font-family: "Source Serif 4", Georgia, serif; font-weight: 600;
              font-size: clamp(1.1rem, 1.03rem + 0.4vw, 1.3rem); line-height: 1.3; color: {c['tenue']}; max-width: 52ch; }}
.fuente {{ margin: 1.25rem 0 0; font-size: 0.85rem; line-height: 1.4; color: {c['tenue']}; max-width: 68ch; }}
.lineas {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1.5rem; margin: 0.25rem 0 0; }}
.lineas span {{ height: 3px; background: {c['borde']}; }}
.lineas .si {{ background: {c['si']}; }} .lineas .tenue {{ background: {c['tenue']}; }} .lineas .no {{ background: {c['no']}; }}
@media (max-width: 640px) {{ .lineas {{ gap: 0.6rem; }} }}
.seccion {{ margin: 3rem 0 0.75rem; border-top: 1px solid {c['borde']}; }}
.partes {{ display: flex; gap: 4px; margin: 0 0 0.4rem; }}
.partes span {{ width: 1.6rem; height: 4px; border-radius: 2px; background: {c['borde']}; }}
.partes span.hecha {{ background: {c['tinta']}; }}

/* Cifras */
.cifras {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.75rem 1.5rem; margin: 0.25rem 0 0; }}
.cifra {{ border-top: 3px solid {c['borde']}; padding-top: 0.6rem; }}
.cifra.si {{ border-top-color: {c['si']}; }} .cifra.no {{ border-top-color: {c['no']}; }}
.cifra .num {{ display: block; font-family: "Source Serif 4", serif; font-weight: 700; line-height: 1;
              font-size: clamp(1.8rem, 1.4rem + 1.6vw, 2.6rem); color: {c['tinta']}; font-variant-numeric: tabular-nums; }}
.cifra .num small {{ font-size: 0.5em; font-weight: 600; margin-left: 0.2em; }}
.cifra .txt {{ display: block; margin-top: 0.35rem; font-size: 0.93rem; line-height: 1.35; color: {c['tenue']}; }}
.cifras.cuatro {{ grid-template-columns: repeat(4, minmax(0, 1fr)); }}
.cifras.tres {{ grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.75rem; }}
@media (max-width: 640px) {{
  .cifras {{ grid-template-columns: 1fr; gap: 0.9rem; }}
  .cifras.cuatro {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
  .cifras.tres {{ grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.6rem; }}
}}

/* Tablas para verificar */
.tabla {{ width: 100%; border-collapse: collapse; font-size: 0.92rem; line-height: 1.4; font-variant-numeric: tabular-nums; }}
.tabla caption {{ text-align: left; font-weight: 700; padding: 0 0 0.4rem; }}
.tabla th, .tabla td {{ text-align: left; vertical-align: top; padding: 0.45rem 0.6rem 0.45rem 0; border-top: 1px solid {c['borde']}; }}
.tabla th {{ font-size: 0.8rem; color: {c['tenue']}; font-weight: 600; }}
.tabla td.n, .tabla th.n {{ text-align: right; white-space: nowrap; }}
.tabla .tenue {{ color: {c['tenue']}; }}
.envoltura {{ overflow-x: auto; }}
.leyenda {{ display: flex; flex-wrap: wrap; gap: 0.4rem 1.2rem; font-size: 0.9rem; color: {c['tenue']}; margin: 0.25rem 0; }}
.leyenda span::before {{ content: ""; display: inline-block; width: 0.85em; height: 0.85em; margin-right: 0.4em;
                        vertical-align: -0.05em; border-radius: 2px; background: var(--c); }}
.entrada {{ margin: 0.2rem 0 0.5rem; font-family: "Source Serif 4", Georgia, serif; font-weight: 600;
            font-size: clamp(1.05rem, 1rem + 0.3vw, 1.2rem); line-height: 1.35; color: {c['tinta']}; max-width: 52ch; }}
.cierre {{ margin: 0 0 1rem; font-size: clamp(1.05rem, 1rem + 0.3vw, 1.2rem); line-height: 1.5; color: {c['tinta']}; max-width: 62ch; }}
.alcance {{ margin: 0; font-size: 0.95rem; color: {c['tinta']}; max-width: 68ch; }}

/* Fotos: un solo marco (misma proporción, esquinas y borde), sin ampliar más allá de su tamaño */
[data-testid="stImage"] img {{ aspect-ratio: {FOTO_PROPORCION}; object-fit: cover; border-radius: {FOTO_RADIO};
                               border: 1px solid {c['borde']}; box-sizing: border-box; max-width: {ANCHO_CONTENIDO}px; }}
[data-testid="stImage"] [data-testid="stImageCaption"], [data-testid="stImage"] + div p {{ font-size: 0.88rem; }}
.stButton button, .stDownloadButton button {{ min-height: 44px; padding: 0.4rem 1rem; }}
</style>""")


def seccion(kicker: str, titular: str, frase: str | None = None, parte: int | None = None,
            id_: str | None = None) -> None:
    """Encabezado de sección: rótulo, titular con la conclusión y como máximo una frase. Con
    `parte`, una barra de avance indica en qué parte de la historia va el lector."""
    barra = ""
    if parte:
        barra = ('<div class="partes" aria-hidden="true">'
                 + "".join(f'<span class="{"hecha" if k <= parte else ""}"></span>' for k in range(1, TOTAL_PARTES + 1))
                 + "</div>")
    marca = f'<div id="{id_}" tabindex="-1" class="ancla"></div>' if id_ else ""
    st.html(f'<div class="seccion" aria-hidden="true"></div>{marca}{barra}<p class="kicker">{html.escape(kicker)}</p>')
    st.header(titular, anchor=False)
    if frase:
        st.html(f'<p class="bajada">{html.escape(frase)}</p>')


def descripcion(texto: str, titulo: str = "Descripción del gráfico") -> None:
    with st.expander(titulo):
        st.markdown(texto)


# ============================================================================
# Visor a pantalla completa (compartido por los componentes con fotos)
# ============================================================================

# Tocar o hacer clic en una foto (o en su botón «Ampliar») la abre en un <dialog> modal a
# pantalla completa: botones para acercar y alejar (también + y −, 0 vuelve al tamaño
# inicial, doble clic alterna 1× y 2×), flechas para pasar entre las fotos del conjunto
# (antes y después) y «Cerrar». Escape cierra (comportamiento nativo del <dialog>) y el foco
# vuelve al elemento que lo abrió. Con zoom, la foto se recorre desplazándose.
VISOR_CSS = """
dialog.visor { padding: 0; border: 0; margin: 0; width: 100vw; height: 100dvh; max-width: 100vw; max-height: 100dvh;
  background: #0c0c0b; color: #fff; font-family: var(--st-font, sans-serif); }
dialog.visor::backdrop { background: rgba(0, 0, 0, 0.85); }
.visor .barra { position: absolute; top: 0; left: 0; right: 0; display: flex; align-items: center; gap: 0.4rem; padding: 0.5rem;
  background: rgba(0, 0, 0, 0.7); z-index: 2; font: 600 0.95rem/1.25 var(--st-font, sans-serif); }
.visor .barra .tit { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.visor button { min-width: 44px; min-height: 44px; border-radius: 0.5rem; border: 1px solid rgba(255, 255, 255, 0.5);
  background: transparent; color: #fff; font: 700 1.05rem/1 var(--st-font, sans-serif); cursor: pointer; padding: 0 0.7rem; }
.visor button:focus-visible { outline: 3px solid #fff; outline-offset: 2px; }
.visor .zona { position: absolute; top: 60px; left: 0; right: 0; bottom: 0; overflow: auto; display: flex; }
.visor .zona img { display: block; margin: auto; flex-shrink: 0; max-width: none; user-select: none; }
button.ampliar { position: absolute; right: 8px; bottom: 8px; z-index: 4; min-width: 44px; min-height: 44px; padding: 0 0.7rem;
  border-radius: 0.5rem; border: 0; background: rgba(20, 20, 19, 0.82); color: #fff; cursor: pointer;
  font: 600 0.9rem/1 var(--st-font, sans-serif); }
button.ampliar:hover { background: rgba(20, 20, 19, 0.95); }
button.ampliar:focus-visible { outline: 3px solid #fff; outline-offset: 2px; box-shadow: 0 0 0 5px rgba(20, 20, 19, 0.9); }
"""

VISOR_JS = """
function abrirVisor(raiz, fotos, inicial) {
  const origen = raiz.getRootNode().activeElement;
  const d = document.createElement('dialog');
  d.className = 'visor';
  d.setAttribute('aria-label', 'Foto ampliada');
  const varias = fotos.length > 1;
  d.innerHTML = '<div class="barra"><span class="tit" aria-live="polite"></span>' +
    (varias ? '<button type="button" data-a="ant" aria-label="Foto anterior">&#8249;</button>' +
              '<button type="button" data-a="sig" aria-label="Foto siguiente">&#8250;</button>' : '') +
    '<button type="button" data-a="menos" aria-label="Alejar">&#8722;</button>' +
    '<button type="button" data-a="mas" aria-label="Acercar">+</button>' +
    '<button type="button" data-a="cerrar" aria-label="Cerrar la foto ampliada (Escape)">&#10005; Cerrar</button></div>' +
    '<div class="zona"><img alt=""></div>';
  raiz.appendChild(d);
  const img = d.querySelector('img'), zona = d.querySelector('.zona'), tit = d.querySelector('.tit');
  let i = inicial || 0, zoom = 1;
  function ajustar() {
    const r = (img.naturalWidth / img.naturalHeight) || 1.25;
    const base = Math.min(zona.clientWidth, zona.clientHeight * r);
    img.style.width = Math.round(base * zoom) + 'px';
    zona.scrollLeft = (zona.scrollWidth - zona.clientWidth) / 2;
    zona.scrollTop = (zona.scrollHeight - zona.clientHeight) / 2;
  }
  function mostrar() {
    const f = fotos[i];
    if (img.getAttribute('src') !== f.u) { img.onload = ajustar; img.src = f.u; }
    img.alt = f.alt || '';
    tit.textContent = f.t + (varias ? ' (' + (i + 1) + ' de ' + fotos.length + ')' : '') + (zoom > 1 ? ' · ' + zoom + '×' : '');
    ajustar();
  }
  const acercar = (z) => { zoom = Math.min(4, Math.max(1, z)); mostrar(); };
  const pasar = (k) => { i = (i + k + fotos.length) % fotos.length; mostrar(); };
  d.addEventListener('click', (e) => {
    if (e.target === d) { d.close(); return; }
    const a = e.target.closest('[data-a]');
    if (!a) return;
    ({ cerrar: () => d.close(), mas: () => acercar(zoom + 1), menos: () => acercar(zoom - 1),
       ant: () => pasar(-1), sig: () => pasar(1) })[a.dataset.a]();
  });
  img.addEventListener('dblclick', () => acercar(zoom > 1 ? 1 : 2));
  d.addEventListener('keydown', (e) => {
    if (e.key === '+' || e.key === '=') acercar(zoom + 1);
    else if (e.key === '-') acercar(zoom - 1);
    else if (e.key === '0') acercar(1);
    else if (varias && e.key === 'ArrowRight' && zoom === 1) pasar(1);
    else if (varias && e.key === 'ArrowLeft' && zoom === 1) pasar(-1);
    else return;
    e.preventDefault();
  });
  window.addEventListener('resize', ajustar);
  d.addEventListener('close', () => {
    window.removeEventListener('resize', ajustar);
    d.remove();
    if (origen && origen.focus) origen.focus({ preventScroll: true });
  });
  d.showModal();
  d.querySelector('[data-a="cerrar"]').focus();
  mostrar();
}
"""


def componente(nombre: str, css: str, js: str):
    """Componente propio con el visor a pantalla completa disponible (abrirVisor)."""
    return st.components.v2.component(nombre, css=css + VISOR_CSS, js=VISOR_JS + js)


# ============================================================================
# Foto suelta ampliable (detalle del día)
# ============================================================================

FOTO_CSS = """
.foto { font-family: var(--st-font, sans-serif); color: var(--st-text-color); }
.foto .marco { position: relative; aspect-ratio: 5 / 4; overflow: hidden; border-radius: 10px; border: 1px solid var(--borde);
  box-sizing: border-box; cursor: zoom-in; }
.foto .marco img { width: 100%; height: 100%; object-fit: cover; display: block; }
.foto p { font-size: 0.88rem; opacity: 0.8; margin: 0.35rem 0 0; }
/* Computadora: alto limitado para que la fecha, la foto y su pie quepan debajo de la barra fija (64 px). */
@media (min-width: 1024px) { .foto { width: min(100%, calc(max(260px, 100dvh - 64px - 9rem) * 1.25)); } }
"""

FOTO_JS = """
export default function (component) {
  const { data, parentElement } = component;
  parentElement.querySelectorAll('.foto').forEach((e) => e.remove());
  const raiz = document.createElement('div');
  raiz.className = 'foto';
  raiz.style.setProperty('--borde', data.borde);
  parentElement.appendChild(raiz);
  raiz.innerHTML = '<div class="marco"><img src="' + data.u + '" alt="' + data.alt + '">' +
    '<button type="button" class="ampliar" aria-label="Ampliar la foto a pantalla completa">&#10530; Ampliar</button></div>' +
    (data.pie ? '<p>' + data.pie + '</p>' : '');
  const abrir = () => abrirVisor(raiz, [{ u: data.u, alt: data.alt, t: data.t }], 0);
  raiz.querySelector('.marco img').addEventListener('click', abrir);
  raiz.querySelector('.ampliar').addEventListener('click', abrir);
  return () => raiz.remove();
}
"""

foto_componente = componente("foto_ampliable", FOTO_CSS, FOTO_JS)


def mostrar_foto(ruta: str, momento: pd.Timestamp, pie: str, c: dict, key: str) -> None:
    foto_componente(data={"u": url_foto(ruta), "alt": html.escape(alt_foto(momento)), "pie": html.escape(pie),
                          "t": f"{fecha(momento, dia_semana=True)}, {hora(momento)}", "borde": c["borde"]}, key=key)


# ============================================================================
# Comparador (Explorar y verificar): barra, lado a lado y parpadeo
# ============================================================================

# Tres modos sobre las mismas dos fotos, con la de después alineada a la de antes cuando son
# de la misma vista (alineacion_dia.csv) y las dos recortadas a la zona común:
#   barra      la de antes se recorta hasta la posición de una barra (<input type="range">,
#              mouse, dedo o flechas del teclado).
#   lado       las dos fotos una junto a la otra (una sobre otra en pantallas angostas).
#   parpadeo   alterna las dos fotos cada 0,8 s en el mismo lugar; botón para pausar. Con
#              «reducir movimiento» empieza en pausa.
# «Mostrar dónde cambió» (solo si las fechas son días con evidencia consecutivos de la misma
# vista) superpone el mapa de cambio de 07 en magenta. El modo elegido se recuerda.
COMPARADOR_CSS = """
.cmp { font-family: var(--st-font, sans-serif); color: var(--st-text-color); }
.cmp .ctl { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem 1rem; margin: 0 0 0.6rem; }
.cmp .modos { display: flex; flex-wrap: wrap; gap: 0.35rem; }
.cmp button.m, .cmp .pausa { min-height: 44px; padding: 0 0.85rem; border-radius: 0.6rem; border: 1px solid var(--borde);
  background: transparent; color: inherit; font: 600 0.92rem/1 var(--st-font, sans-serif); cursor: pointer; }
.cmp button.m[aria-pressed="true"] { border-color: var(--st-text-color); box-shadow: inset 0 0 0 1px var(--st-text-color); }
.cmp button:focus-visible, .cmp input:focus-visible + .foco { outline: 3px solid var(--st-text-color); outline-offset: 2px; }
.cmp .chk { display: inline-flex; align-items: center; gap: 0.45rem; min-height: 44px; font-size: 0.95rem; cursor: pointer; }
.cmp .chk input { width: 20px; height: 20px; accent-color: var(--mapa); }
.cmp .chk input:focus-visible { outline: 3px solid var(--st-text-color); outline-offset: 2px; }
.cmp .marco { position: relative; aspect-ratio: 5 / 4; overflow: hidden; border-radius: 10px; border: 1px solid var(--borde);
  box-sizing: border-box; line-height: 0; user-select: none; touch-action: pan-y; background: var(--fondo2); }
.cmp .lienzo { position: absolute; inset: 0; transform-origin: 0 0; }
.cmp .lienzo img { width: 100%; height: auto; display: block; transform-origin: 50% 50%; }
.cmp .lienzo .encima { position: absolute; inset: 0; }
.cmp .lienzo .mapa { position: absolute; left: 0; top: 0; width: 100%; height: auto; pointer-events: none; }
.cmp .rotulo { position: absolute; top: 10px; z-index: 3; padding: 5px 9px; border-radius: 4px; background: rgba(20, 20, 19, 0.82);
  color: #fff; font: 600 13px/1.2 var(--st-font, sans-serif); pointer-events: none; }
.cmp .izq { left: 10px; } .cmp .der { right: 10px; }
.cmp .linea { position: absolute; top: 0; bottom: 0; left: 50%; width: 3px; margin-left: -1.5px; background: #fff; z-index: 2;
  box-shadow: 0 0 4px rgba(0, 0, 0, 0.6); pointer-events: none; }
.cmp .asa { position: absolute; top: 50%; left: 50%; width: 44px; height: 44px; margin: -22px 0 0 -22px; border-radius: 50%; z-index: 2;
  background: #fff; box-shadow: 0 1px 8px rgba(0, 0, 0, 0.55); pointer-events: none; display: flex; align-items: center;
  justify-content: center; font: 700 18px/1 system-ui, sans-serif; color: #1a1a19; }
.cmp input[type=range] { position: absolute; inset: 0; width: 100%; height: 100%; margin: 0; opacity: 0; cursor: ew-resize; z-index: 3; }
.cmp .marco:has(input[type=range]:focus-visible) { outline: 3px solid var(--st-text-color); outline-offset: 2px; }
.cmp .doble { display: grid; grid-template-columns: 1fr 1fr; gap: 0.6rem; }
.cmp .doble .marco { cursor: zoom-in; }
.cmp .solo .marco { cursor: zoom-in; }
.cmp .nota { font-size: 0.88rem; opacity: 0.8; margin: 0.4rem 0 0; line-height: 1.4; }
.cmp .nota i { display: inline-block; width: 0.8em; height: 0.8em; background: var(--mapa); border-radius: 2px; vertical-align: -0.05em; }
.cmp .fechas { margin-left: auto; display: inline-flex; flex-wrap: wrap; align-items: center; gap: 0 0.5rem;
  font-size: 0.95rem; font-variant-numeric: tabular-nums; }
.cmp .fechas b { font-weight: 700; }
.cmp .cambiar { min-height: 44px; padding: 0 0.25rem; border: 0; background: none; color: inherit; cursor: pointer;
  font: 600 0.95rem/1 var(--st-font, sans-serif); text-decoration: underline; text-underline-offset: 3px; }
@media (max-width: 560px) { .cmp .doble { grid-template-columns: 1fr; } }
@media (max-width: 640px) { .cmp .fechas { margin-left: 0; } }
/* Computadora: foto(s) con el alto limitado para que los controles, las fechas, las fotos y la nota
   quepan debajo de la barra fija de Streamlit (64 px); en barra y parpadeo, la foto centrada. */
@media (min-width: 1024px) {
  .cmp { --alto: max(260px, 100dvh - 64px - 9rem); }
  .cmp .una .marco, .cmp .solo .marco { width: min(100%, calc(var(--alto) * 1.25)); margin: 0 auto; }
  .cmp .doble { max-width: calc(var(--alto) * 2.5 + 0.6rem); margin: 0 auto; }
}
"""

COMPARADOR_JS = """
const memoriaCmp = new Map();

export default function (component) {
  const { data, parentElement } = component;
  parentElement.querySelectorAll('.cmp').forEach((e) => e.remove());
  const m = memoriaCmp.get(data.id) || { modo: 'barra', mapa: false };
  memoriaCmp.set(data.id, m);
  if (!data.mapa) m.mapa = false;
  const raiz = document.createElement('div');
  raiz.className = 'cmp';
  Object.entries(data.colores).forEach(([k, v]) => raiz.style.setProperty('--' + k, v));
  parentElement.appendChild(raiz);
  const A = data.a, B = data.b;
  const quieto = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const MODOS = [['barra', 'Barra deslizante'], ['lado', 'Lado a lado'], ['parpadeo', 'Parpadeo']];
  let temporizador = null, pausado = quieto, verB = false;
  const fotos = [{ u: A.u, alt: A.alt, t: A.t }, { u: B.u, alt: B.alt, t: B.t }];
  const tf = (t) => t ? 'translate(' + t.tx + '%,' + t.ty + '%) rotate(' + t.rot + 'deg) scale(' + t.escala + ')' : 'none';
  const ven = data.ventana ? 'scale(' + data.ventana.zoom + ') translate(' + (-data.ventana.vx) + '%,' + (-data.ventana.vy) + '%)' : 'none';
  const mapa = () => m.mapa && data.mapa ? '<img class="mapa" alt="" src="' + data.mapa.u + '" style="transform-origin:50% 50%;transform:' + tf(data.mapa.aj) + '">' : '';
  const img = (f, aj, clase) => '<img class="' + (clase || '') + '" src="' + f.u + '" alt="' + f.alt + '" style="transform:' + tf(aj) + '">';
  const ampliar = (k) => '<button type="button" class="ampliar" data-ampliar="' + k + '" aria-label="Ampliar las fotos a pantalla completa">&#10530; Ampliar</button>';

  function escena() {
    if (m.modo === 'barra') {
      return '<div class="una"><div class="marco"><div class="lienzo" style="transform:' + ven + '">' + img(B, data.aj) +
        '<div class="encima antes">' + img(A, null) + '</div>' + mapa() + '</div>' +
        '<div class="linea"></div><div class="asa" aria-hidden="true">&#8596;</div>' +
        '<span class="rotulo izq" aria-hidden="true">' + A.t + '</span><span class="rotulo der" aria-hidden="true">' + B.t + '</span>' +
        '<input type="range" min="0" max="100" step="1" value="' + (m.barra || 50) + '" aria-label="Barra de comparación: a la izquierda ' +
        A.t + ', a la derecha ' + B.t + '">' + ampliar(0) + '</div></div>';
    }
    if (m.modo === 'lado') {
      return '<div class="doble">' +
        '<div class="marco" data-foto="0"><div class="lienzo" style="transform:' + ven + '">' + img(A, null) + '</div>' +
        '<span class="rotulo izq" aria-hidden="true">' + A.t + '</span>' + ampliar(0) + '</div>' +
        '<div class="marco" data-foto="1"><div class="lienzo" style="transform:' + ven + '">' + img(B, data.aj) + mapa() + '</div>' +
        '<span class="rotulo izq" aria-hidden="true">' + B.t + '</span>' + ampliar(1) + '</div></div>';
    }
    return '<div class="solo"><div class="marco" data-foto="parpadeo"><div class="lienzo" style="transform:' + ven + '">' + img(A, null) +
      '<div class="encima despues">' + img(B, data.aj) + '</div>' + mapa() + '</div>' +
      '<span class="rotulo izq" aria-hidden="true"></span>' + ampliar('parpadeo') + '</div></div>';
  }

  function dibujar(enfocar) {
    clearInterval(temporizador);
    let h = '<div class="ctl"><div class="modos" role="group" aria-label="Modo de comparación">' +
      MODOS.map(([k, t]) => '<button type="button" class="m" data-m="' + k + '" aria-pressed="' + (m.modo === k) + '">' + t + '</button>').join('') +
      '</div>' + (m.modo === 'parpadeo' ? '<button type="button" class="pausa"></button>' : '') +
      (data.mapa ? '<label class="chk"><input type="checkbox"' + (m.mapa ? ' checked' : '') + '> Mostrar dónde cambió</label>' : '') +
      (data.cambiar ? '<span class="fechas"><span><b>' + A.t + '</b> → <b>' + B.t + '</b></span><span aria-hidden="true">·</span>' +
        '<button type="button" class="cambiar">Cambiar las fechas ↓</button></span>' : '') +
      '</div>' + escena();
    if (data.mapa && m.mapa) h += '<p class="nota"><i></i> Zonas donde el índice de cambio visual detectó un cambio entre estas dos fechas (' +
      data.mapa.indice + ' de la zona analizada). Las zonas que cambian casi siempre (vegetación, nubes) no se analizan.</p>';
    else if (data.nota) h += '<p class="nota">' + data.nota + '</p>';
    raiz.innerHTML = h;
    raiz.querySelectorAll('button.m').forEach((b) => b.addEventListener('click', () => { m.modo = b.dataset.m; dibujar('[data-m="' + m.modo + '"]'); }));
    const chk = raiz.querySelector('.chk input');
    if (chk) chk.addEventListener('change', () => { m.mapa = chk.checked; dibujar('.chk input'); });
    const cambiar = raiz.querySelector('.cambiar');
    if (cambiar) cambiar.addEventListener('click', () => {
      const el = document.getElementById(data.cambiar);
      if (el) { el.scrollIntoView({ block: 'start', behavior: quieto ? 'auto' : 'smooth' }); el.focus({ preventScroll: true }); }
    });
    raiz.querySelectorAll('[data-ampliar]').forEach((b) => b.addEventListener('click', (e) => {
      e.stopPropagation();
      const k = b.dataset.ampliar;
      abrirVisor(raiz, fotos, k === 'parpadeo' ? (verB ? 1 : 0) : Number(k));
    }));
    raiz.querySelectorAll('[data-foto]').forEach((el) => el.addEventListener('click', () => {
      const k = el.dataset.foto;
      abrirVisor(raiz, fotos, k === 'parpadeo' ? (verB ? 1 : 0) : Number(k));
    }));
    if (m.modo === 'barra') {
      const r = raiz.querySelector('input[type=range]'), z = data.ventana ? data.ventana.zoom : 1, vx = data.ventana ? data.ventana.vx : 0;
      const mover = () => {
        const v = Number(r.value), x = vx + v / z;
        m.barra = v;
        raiz.querySelector('.antes').style.clipPath = 'inset(0 ' + (100 - x) + '% 0 0)';
        raiz.querySelector('.linea').style.left = v + '%';
        raiz.querySelector('.asa').style.left = v + '%';
        r.setAttribute('aria-valuetext', v + ' por ciento de la foto de la izquierda visible');
      };
      r.addEventListener('input', mover); mover();
    }
    if (m.modo === 'parpadeo') {
      const capa = raiz.querySelector('.despues'), rot = raiz.querySelector('.solo .rotulo'), boton = raiz.querySelector('.pausa');
      const poner = () => { capa.style.opacity = verB ? 1 : 0; rot.textContent = (verB ? 'Después · ' : 'Antes · ') + (verB ? B.t : A.t); };
      const botones = () => { boton.textContent = pausado ? '▶ Reanudar' : '❚❚ Pausar';
        boton.setAttribute('aria-label', pausado ? 'Reanudar el parpadeo' : 'Pausar el parpadeo'); };
      const correr = () => { clearInterval(temporizador); if (!pausado) temporizador = setInterval(() => { verB = !verB; poner(); }, 800); };
      boton.addEventListener('click', () => { pausado = !pausado; botones(); correr(); });
      poner(); botones(); correr();
    }
    if (enfocar) { const el = raiz.querySelector(enfocar); if (el) el.focus({ preventScroll: true }); }
  }
  dibujar();
  return () => { clearInterval(temporizador); raiz.remove(); };
}
"""

comparador_componente = componente("comparador", COMPARADOR_CSS, COMPARADOR_JS)


def mapa_de_cambio(d: dict, a: pd.Series, b: pd.Series) -> dict | None:
    """Mapa de 07 para el par (a, b) si b se comparó con a en el índice (días con evidencia
    consecutivos de la misma vista), con la transformación que lo lleva al marco de la foto de a."""
    fila = d["indice"][d["indice"]["fecha"].eq(b["fecha"]) & d["indice"]["fecha_anterior"].eq(a["fecha"])]
    ruta = APP / "static" / "cambio" / f"{b['fecha']:%Y-%m-%d}.png"
    t_a = matriz_dia(d["alineacion"], a["fecha"])
    if fila.empty or pd.isna(fila.iloc[0]["indice"]) or not ruta.exists() or t_a is None:
        return None
    # El mapa está en el marco del primer día de la vista; T_a lleva ese marco al de la foto de a
    return {"u": url_foto(f"static/cambio/{ruta.name}"), "aj": transformacion_css(t_a),
            "indice": f"{decimal(fila.iloc[0]['indice'])} %"}


def mostrar_comparacion(d: dict, c: dict, a: pd.Series, b: pd.Series, texto_a: str | None = None,
                        texto_b: str | None = None, key: str = "comparador", cambiar: str | None = None) -> None:
    """Comparador en tres modos si las dos fechas son de la misma vista (alineadas); si no, las
    dos fotos lado a lado con aviso."""
    texto_a, texto_b = texto_a or fecha(a["fecha"]), texto_b or fecha(b["fecha"])
    misma = a["vista"] == b["vista"]
    if not misma:
        st.warning("La cámara apuntaba a otro lugar en una de estas fechas (otra vista): las fotos no se pueden "
                   "superponer y solo se muestran lado a lado.", icon="⚠️")
    ajuste = ajuste_par(d["alineacion"], a["fecha"], b["fecha"]) if misma else None
    mapa = mapa_de_cambio(d, a, b) if misma else None
    datos = {
        "id": key,
        "a": {"u": url_foto(a["foto"]), "alt": html.escape(alt_foto(a["fecha_hora_foto"], "Foto de antes.")), "t": texto_a},
        "b": {"u": url_foto(b["foto"]), "alt": html.escape(alt_foto(b["fecha_hora_foto"], "Foto de después.")), "t": texto_b},
        "aj": {k: ajuste[k] for k in ("tx", "ty", "rot", "escala")} if ajuste else None,
        "ventana": {k: ajuste[k] for k in ("zoom", "vx", "vy")} if ajuste else None,
        "mapa": mapa,
        "nota": None if mapa or not misma else "«Mostrar dónde cambió» está disponible solo para dos días con evidencia "
                                               "consecutivos de la misma vista.",
        "colores": {"borde": c["borde"], "fondo2": c["fondo2"], "mapa": "#E6007E"},
        "cambiar": cambiar,  # id del ancla del calendario: muestra las fechas y «Cambiar las fechas ↓»
    }
    comparador_componente(data=datos, key=key)


# ============================================================================
# Navegación: del dato a la evidencia
# ============================================================================

# «Ver en detalle» (picos del índice) deja elegidos el día y, si
# corresponde, el par de fechas en «Explorar y verificar», cambia a esa pestaña (las pestañas
# guardan su estado: st.tabs con key y on_change) y desplaza la página hasta la sección. Como
# la pestaña es un widget, no se puede cambiar después de dibujarla: se guarda en
# «ir_pestana» y se aplica al comienzo de la siguiente ejecución, antes de st.tabs.
PESTANAS = ["La historia", "Explorar y verificar", "Ficha técnica"]
EXPLORAR = PESTANAS[1]


def ir_a_detalle(dia: str, par: tuple[str, str] | None = None, motivo: str = "") -> None:
    ss = st.session_state
    ss.dia_explora = dia
    if par:
        ss.fechas_explora = tuple(sorted(par))
    destino = "comparar" if par else "detalle-dia"
    ss.ir_pestana = EXPLORAR
    ss.desplazar = {"id": destino, "n": ss.get("desplazar_n", 0) + 1}
    ss.desplazar_n = ss.desplazar["n"]
    ss.aviso_detalle = {"id": destino, "texto": motivo}


def aviso_de_detalle(destino: str) -> None:
    aviso = st.session_state.get("aviso_detalle")
    if aviso and aviso["id"] == destino:
        st.success(aviso["texto"], icon="✅")
        del st.session_state["aviso_detalle"]


DESPLAZAR_JS = """
export default function (component) {
  const { data } = component;
  let intentos = 0;
  const ir = () => {
    const el = document.getElementById(data.id);
    if (!el) { if (intentos++ < 20) setTimeout(ir, 150); return; }
    el.scrollIntoView({ block: 'start' });
    el.focus({ preventScroll: true });
  };
  setTimeout(ir, 250);
}
"""

desplazar_componente = st.components.v2.component("desplazar", js=DESPLAZAR_JS)


# ============================================================================
# La historia: lo esencial
# ============================================================================

def titular_portada(dias: pd.DataFrame) -> str:
    """'De octubre de 2025 a abril de 2026, vistos por una cámara': meses de la primera y la
    última foto (el año de la primera solo si cambia)."""
    con_foto = dias.loc[dias["fotos"].gt(0), "fecha"]
    a, b = con_foto.min(), con_foto.max()
    if (a.year, a.month) == (b.year, b.month):
        return f"{mes_largo(a.to_period('M'))}, vistos por una cámara"
    inicio = MESES_LARGO[a.month - 1] + ("" if a.year == b.year else f" de {a.year}")
    return f"De {inicio} a {MESES_LARGO[b.month - 1]} de {b.year}, vistos por una cámara"


def frase_estado(hitos: pd.DataFrame) -> str | None:
    uso = hito_en_uso(hitos)
    if uso is not None:
        return f"En las fotos circulan vehículos sobre el puente desde el {fecha_larga(uso['fecha_fin'])}."
    if len(hitos):
        ultimo = hitos.sort_values("fecha_fin").iloc[-1]
        return f"Último cambio visible en las fotos: {minuscula(ultimo['titulo'])}, el {fecha_larga(ultimo['fecha_fin'])}."
    return None


# Tres líneas decorativas bajo el subtítulo con los colores del sitio: «si», «tenue» y «no».
LINEAS_PORTADA = ["si", "tenue", "no"]


def html_lineas_portada() -> str:
    return ('<div class="lineas" aria-hidden="true">'
            + "".join(f'<span class="{k}"></span>' for k in LINEAS_PORTADA) + "</div>")


def html_cifras(cifras: list[tuple[str, str, str, str]], clase: str = "") -> str:
    items = "".join(
        f'<div class="cifra {k}" role="listitem"><span class="num">{html.escape(num)}<small>{html.escape(unidad)}</small>'
        f'</span><span class="txt">{html.escape(texto)}</span></div>' for k, num, unidad, texto in cifras)
    return f'<div class="cifras {clase}" role="list">{items}</div>'


def lo_esencial(d: dict) -> None:
    st.title(f"Construcción del {minuscula(NOMBRE_OBRA)}", anchor=False)
    st.html(f'<p class="subtitulo">{html.escape(titular_portada(d["dias"]))}</p>')
    st.html(html_lineas_portada())
    st.html(f'<p class="fuente">Fuente: {html.escape(FUENTE)}</p>')


# ============================================================================
# Partes 1 y 2: recorrido con foto fija (componente propio)
# ============================================================================

# Scrollytelling: la foto queda fija (position: sticky) y las tarjetas avanzan al desplazarse;
# con cada desplazamiento se calcula qué tarjeta pasó la línea de lectura y la foto cambia a la
# de esa tarjeta. Un paso por hito: la tarjeta describe el cambio y la foto empieza en
# «después» (alineada a la de antes); el botón «Ver antes / Ver después» alterna las dos en el
# mismo lugar. La cabecera fija lleva el botón «Saltar el recorrido», que lleva a la Parte 3, y
# una línea de tiempo: una marca por hito en su fecha real y, encima, un botón numerado de
# 44 px por hito que salta a ese cambio. Como varios hitos caen a pocos días, los botones se
# separan lo mínimo para no taparse y una guía los une a su marca; si no caben, la línea de
# tiempo se desplaza en horizontal. En pantallas anchas el texto va a la izquierda y la foto a
# la derecha; en angostas la foto arriba y el texto pasa por debajo. Teclado: cada tarjeta es
# enfocable (Tab) y al enfocarla se desplaza a la altura de lectura.
HISTORIA_CSS = """
.histw { font-family: var(--st-font, sans-serif); color: var(--st-text-color); }
.hist { position: relative; font-family: var(--st-font, sans-serif); color: var(--st-text-color);
  --top: 3.6rem; display: grid; grid-template-columns: minmax(0, 1fr); }
.hist button { font-family: var(--st-font, sans-serif); color: inherit; cursor: pointer; }
.hist .graf { position: sticky; top: var(--top); z-index: 2; background: var(--st-background-color);
  padding: 0.35rem 0 0.6rem; align-self: start; }
.hist .cab { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; min-height: 44px; }
.hist .parte { font-size: 0.8rem; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; opacity: 0.75; margin: 0; }
.hist .acciones { display: flex; gap: 0.5rem; margin-left: auto; }
.hist .alternar, .hist .saltar { min-height: 44px; padding: 0 0.9rem; border-radius: 0.6rem; border: 1px solid var(--borde);
  background: transparent; font: 600 0.9rem/1 var(--st-font, sans-serif); white-space: nowrap; }
.hist .alternar:hover, .hist .saltar:hover { border-color: var(--st-text-color); }
.hist .alternar:focus-visible, .hist .saltar:focus-visible { outline: 3px solid var(--st-text-color); outline-offset: 2px; }
.hist .alternar[hidden] { display: none; }
/* Línea de tiempo: botones (arriba), guías, línea con una marca por hito y meses (abajo). El
   relleno deja ver el contorno de foco aunque la fila se desplace en horizontal. */
.hist .ejew { overflow-x: auto; overflow-y: hidden; margin: 0.15rem 0 0.35rem; scrollbar-width: thin; }
.hist .eje { position: relative; height: 84px; min-width: 100%; }
.hist .eje .linea { position: absolute; left: 0; right: 0; top: 62px; height: 2px; background: var(--borde); }
.hist .eje .marca { position: absolute; top: 58px; width: 2px; height: 10px; margin-left: -1px; background: var(--st-text-color); opacity: 0.7; }
.hist .eje .mes { position: absolute; top: 69px; transform: translateX(-50%); font-size: 0.68rem; opacity: 0.7; white-space: nowrap; }
.hist .eje .guias { position: absolute; left: 0; top: 50px; height: 8px; overflow: visible; }
.hist .eje .guias line { stroke: var(--st-text-color); stroke-opacity: 0.45; stroke-width: 1.2; }
.hist .eje .num { position: absolute; top: 6px; width: 44px; height: 44px; margin-left: -22px; padding: 0; border-radius: 50%;
  border: 1.5px solid var(--borde); background: var(--st-background-color);
  font: 600 0.95rem/1 var(--st-font, sans-serif); font-variant-numeric: tabular-nums; }
.hist .eje .num.hecho { border-color: var(--st-text-color); }
.hist .eje .num[aria-current] { background: var(--si); border-color: var(--si); color: var(--si_texto); }
.hist .eje .num:hover { border-color: var(--st-text-color); }
.hist .eje .num:focus-visible { outline: 3px solid var(--st-text-color); outline-offset: 2px; }
.hist .marco { position: relative; aspect-ratio: 5 / 4; overflow: hidden; border-radius: 10px; border: 1px solid var(--borde);
  box-sizing: border-box; width: min(100%, calc((100vh - var(--top) - 11.75rem) * 1.25)); margin: 0 auto; background: var(--fondo2);
  cursor: zoom-in; }
.hist .cuadro { position: absolute; inset: 0; opacity: 0; transition: opacity 0.45s ease; }
.hist .cuadro.visible { opacity: 1; }
.hist .cuadro .lienzo { position: absolute; inset: 0; transform-origin: 0 0; }
.hist .cuadro img { width: 100%; height: auto; display: block; transform-origin: 50% 50%; }
.hist .rotulo { position: absolute; left: 10px; top: 10px; z-index: 3; padding: 5px 9px; border-radius: 4px;
  background: rgba(20, 20, 19, 0.82); color: #fff; font: 600 13px/1.25 var(--st-font, sans-serif); }
.hist .pasos { position: relative; z-index: 1; padding: 0 0 30vh; }
.hist .paso { min-height: 52vh; display: flex; align-items: center; }
.hist .paso:first-child { min-height: 45vh; }
.hist .tarjeta { background: var(--fondo2); border: 1px solid var(--borde); border-radius: 10px; padding: 0.9rem 1rem;
  max-width: 32rem; box-sizing: border-box; width: 100%; line-height: 1.45; font-size: 1rem; opacity: 0.55;
  transition: opacity 0.3s ease; }
.hist .paso.activo .tarjeta { opacity: 1; }
.hist .tarjeta:focus-visible { outline: 3px solid var(--st-text-color); outline-offset: 3px; }
.hist .tarjeta h3 { font-family: "Source Serif 4", Georgia, serif; font-weight: 700; font-size: 1.35rem; line-height: 1.18;
  letter-spacing: -0.005em; margin: 0.3rem 0 0.45rem; text-wrap: pretty; }
.hist .tarjeta p { margin: 0.3rem 0 0; }
.hist .tarjeta .meta { font-size: 0.76rem; font-weight: 600; letter-spacing: 0.05em; text-transform: uppercase; opacity: 0.7; margin: 0; }
@media (max-width: 520px) {
  .hist .parte { display: none; }
}
@media (min-width: 820px) {
  .hist { grid-template-columns: minmax(0, 0.7fr) minmax(0, 1.6fr); column-gap: 2rem; }
  .hist .graf { grid-column: 2; grid-row: 1; }
  .hist .pasos { grid-column: 1; grid-row: 1; padding-bottom: 25vh; }
  .hist .paso { min-height: 55vh; }
  .hist .paso:first-child { min-height: 50vh; }
  .hist .tarjeta h3 { font-size: 1.6rem; }
}
@media (prefers-reduced-motion: reduce) {
  .hist .cuadro, .hist .tarjeta { transition: none; }
}
"""

HISTORIA_JS = """
export default function (component) {
  const { data, parentElement } = component;
  parentElement.querySelectorAll('.histw').forEach((e) => e.remove());
  const raiz = document.createElement('div');
  raiz.className = 'histw';
  Object.entries(data.colores).forEach(([k, v]) => raiz.style.setProperty('--' + k, v));
  parentElement.appendChild(raiz);
  const pasos = data.pasos, hitos = data.eje.hitos;
  const quieto = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const SEPARACION = 46, BORDE = 28;  // entre centros de botones (44 px + aire) y del centro al borde de la línea

  const transform = (t) => t ? 'translate(' + t.tx + '%,' + t.ty + '%) rotate(' + t.rot + 'deg) scale(' + t.escala + ')' : 'none';
  const ventana = (v) => v ? 'scale(' + v.zoom + ') translate(' + (-v.vx) + '%,' + (-v.vy) + '%)' : 'none';

  // Cuadros: todas las fotos en orden; cada paso guarda los índices de las suyas (antes y después, o una sola)
  const fotos = [];
  pasos.forEach((p) => { p.cuadros = p.fotos.map((f) => fotos.push({ ...f, ventana: p.ventana }) - 1); });

  let h = '<div class="hist"><div class="graf"><div class="cab"><p class="parte" aria-hidden="true"></p><div class="acciones">' +
    '<button type="button" class="alternar" hidden></button>' +
    '<button type="button" class="saltar" aria-label="' + data.saltar.aria + '">Saltar el recorrido <span aria-hidden="true">↓</span></button>' +
    '</div></div><div class="ejew"><div class="eje"><div class="linea" aria-hidden="true"></div>' +
    data.eje.meses.map((m) => '<span class="mes" aria-hidden="true" style="left:' + m.x + '%">' + m.texto + '</span>').join('') +
    hitos.map((p) => '<span class="marca" aria-hidden="true" style="left:' + p.x + '%"></span>').join('') +
    '<svg class="guias" aria-hidden="true" focusable="false"></svg><nav aria-label="Ir a un cambio">' +
    hitos.map((p) => '<button type="button" class="num" data-paso="' + p.paso + '" aria-label="' + p.aria + '" title="' + p.aria + '">' +
      p.n + '</button>').join('') + '</nav></div></div><div class="marco">' +
    fotos.map((f, i) => '<div class="cuadro" data-i="' + i + '"><div class="lienzo" style="transform:' + ventana(f.ventana) +
      '"><img alt="' + f.alt + '" data-src="' + f.foto + '" style="transform:' + transform(f.ajuste) + '"></div></div>').join('') +
    '<span class="rotulo" aria-hidden="true"></span>' +
    '<button type="button" class="ampliar" aria-label="Ampliar la foto a pantalla completa">&#10530; Ampliar</button></div></div>';
  h += '<div class="pasos">' + pasos.map((p, i) => '<section class="paso" data-i="' + i + '"><div class="tarjeta" tabindex="0">' +
    p.html + '</div></section>').join('') + '</div></div>';
  raiz.innerHTML = h;

  const graf = raiz.querySelector('.graf');
  const cuadros = [...raiz.querySelectorAll('.cuadro')];
  const secciones = [...raiz.querySelectorAll('.paso')];
  const tarjetas = secciones.map((s) => s.querySelector('.tarjeta'));
  const rotulo = raiz.querySelector('.rotulo');
  const parte = raiz.querySelector('.parte');
  const alternar = raiz.querySelector('.alternar');
  const ejew = raiz.querySelector('.ejew'), eje = raiz.querySelector('.eje'), guias = raiz.querySelector('.guias');
  const nums = [...raiz.querySelectorAll('.num')];
  let actual = -1, mostrado = -1, centros = [];

  function cargar(k) {
    const img = cuadros[k] && cuadros[k].querySelector('img');
    if (img && !img.getAttribute('src')) img.setAttribute('src', img.dataset.src);
  }
  function mostrar(k) {  // foto k en el marco fijo (una de las del paso actual)
    mostrado = k;
    for (let j = k - 2; j <= k + 3; j++) cargar(j);
    cuadros.forEach((c, j) => { c.classList.toggle('visible', j === k); c.setAttribute('aria-hidden', j === k ? 'false' : 'true'); });
    rotulo.textContent = fotos[k].rotulo;
    const p = pasos[actual];
    if (p && p.cuadros.length > 1) {
      const enAntes = k === p.cuadros[0];
      alternar.hidden = false;
      alternar.textContent = enAntes ? 'Ver después' : 'Ver antes';
      alternar.setAttribute('aria-label', 'Ver la foto de ' + (enAntes ? 'después' : 'antes') + ' del cambio ' + p.hito);
    } else alternar.hidden = true;
  }
  function centrarNumero(n) {  // si la línea de tiempo se desplaza en horizontal, deja a la vista el botón actual
    if (ejew.scrollWidth <= ejew.clientWidth || centros[n] === undefined) return;
    ejew.scrollLeft = centros[n] - ejew.clientWidth / 2;
  }
  function activar(i) {
    if (i === actual) return;
    actual = i;
    const p = pasos[i];
    secciones.forEach((s, k) => s.classList.toggle('activo', k === i));
    parte.textContent = p.parte;
    nums.forEach((b, k) => {
      const n = hitos[k].n;
      if (p.hito === n) b.setAttribute('aria-current', 'step'); else b.removeAttribute('aria-current');
      b.classList.toggle('hecho', p.hito !== null && n < p.hito);
    });
    mostrar(p.cuadros[p.cuadros.length - 1]);
    if (p.hito !== null) centrarNumero(hitos.findIndex((x) => x.n === p.hito));
  }

  // Reparte los botones: cada uno lo más cerca posible de su fecha, sin taparse. Los que chocan
  // forman un bloque con separación fija, centrado en el promedio de sus fechas.
  function repartir(quiere, lo, hi) {
    const bloques = [];
    const inicio = (b) => Math.min(Math.max(b.suma / b.n, lo), hi - (b.n - 1) * SEPARACION);
    quiere.forEach((x) => {
      bloques.push({ n: 1, suma: x });
      while (bloques.length > 1) {
        const b = bloques[bloques.length - 1], a = bloques[bloques.length - 2];
        if (inicio(a) + a.n * SEPARACION <= inicio(b)) break;
        a.suma += b.suma - b.n * a.n * SEPARACION;
        a.n += b.n;
        bloques.pop();
      }
    });
    const pos = [];
    bloques.forEach((b) => { const s = inicio(b); for (let j = 0; j < b.n; j++) pos.push(s + j * SEPARACION); });
    return pos;
  }
  function colocar() {
    const disponible = ejew.clientWidth;
    if (!disponible) return;
    eje.style.width = Math.max(disponible, (hitos.length - 1) * SEPARACION + 2 * BORDE) + 'px';
    const ancho = eje.clientWidth;
    const marcas = hitos.map((p) => p.x / 100 * ancho);
    centros = repartir(marcas, BORDE, ancho - BORDE);
    nums.forEach((b, k) => { b.style.left = centros[k] + 'px'; });
    guias.setAttribute('width', ancho);
    guias.setAttribute('height', 8);
    guias.innerHTML = centros.map((x, k) => '<line x1="' + x + '" y1="0" x2="' + marcas[k] + '" y2="8"></line>').join('');
    const p = pasos[actual];
    if (p && p.hito !== null) centrarNumero(hitos.findIndex((x) => x.n === p.hito));
  }
  const observador = new ResizeObserver(colocar);
  observador.observe(ejew);

  // Foto a pantalla completa: las del paso actual (antes y después, o la sola), empezando por la que se ve
  function ampliar() {
    const ids = pasos[actual].cuadros;
    abrirVisor(raiz, ids.map((k) => ({ u: fotos[k].foto, alt: fotos[k].alt, t: fotos[k].rotulo })), Math.max(0, ids.indexOf(mostrado)));
  }
  raiz.querySelector('.marco').addEventListener('click', (e) => { if (!e.target.closest('.ampliar')) ampliar(); });
  raiz.querySelector('.graf .ampliar').addEventListener('click', ampliar);
  alternar.addEventListener('click', () => {
    const c = pasos[actual].cuadros;
    if (c.length > 1) mostrar(mostrado === c[0] ? c[1] : c[0]);
  });
  nums.forEach((b) => b.addEventListener('click', () => tarjetas[Number(b.dataset.paso)].focus()));
  raiz.querySelector('.saltar').addEventListener('click', () => {
    const el = document.getElementById(data.saltar.ancla);
    if (el) { el.scrollIntoView({ block: 'start', behavior: quieto ? 'auto' : 'smooth' }); el.focus({ preventScroll: true }); }
  });

  // Paso activo: el último cuya tarjeta ya pasó la línea de lectura. Se calcula con la posición y no con IntersectionObserver para que un salto
  // rápido (rueda, teclado, barra de desplazamiento) no deje la foto desfasada.
  let pendiente = false;
  function revisar() {
    pendiente = false;
    if (!raiz.isConnected) return;
    // Línea de lectura: con la foto al lado del texto, al 60 % de la ventana; con la foto
    // arriba (pantallas angostas), al 40 % del espacio que queda bajo la foto.
    const alto = window.innerHeight, g = graf.getBoundingClientRect();
    const alLado = g.left >= tarjetas[0].getBoundingClientRect().right;
    const linea = alLado ? alto * 0.6 : g.bottom + (alto - g.bottom) * 0.4;
    let i = 0;
    tarjetas.forEach((t, k) => { if (t.getBoundingClientRect().top <= linea) i = k; });
    activar(i);
  }
  const alDesplazar = () => { if (!pendiente) { pendiente = true; requestAnimationFrame(revisar); } };
  document.addEventListener('scroll', alDesplazar, { capture: true, passive: true });
  window.addEventListener('resize', alDesplazar);
  // Al enfocar una tarjeta (Tab o botones numerados) se lleva a la altura de lectura: al centro
  // con la foto al lado; justo debajo de la foto fija en pantallas angostas.
  tarjetas.forEach((t, i) => t.addEventListener('focus', () => {
    activar(i);
    const g = graf.getBoundingClientRect();
    const alLado = g.left >= t.getBoundingClientRect().right;
    t.style.scrollMarginTop = alLado ? '' : Math.round(g.height + parseFloat(getComputedStyle(graf).top) + 12) + 'px';
    t.scrollIntoView({ block: alLado ? 'center' : 'start', behavior: quieto ? 'auto' : 'smooth' });
  }));
  activar(0);
  colocar();
  revisar();
  return () => {
    document.removeEventListener('scroll', alDesplazar, { capture: true });
    window.removeEventListener('resize', alDesplazar);
    observador.disconnect();
    raiz.remove();
  };
}
"""

historia_componente = componente("historia_recorrido", HISTORIA_CSS, HISTORIA_JS)


def x_en_periodo(dias: pd.DataFrame, f: pd.Timestamp, margen: float = 2.0) -> float:
    inicio, fin = dias["fecha"].min(), dias["fecha"].max()
    return round(margen + (f - inicio) / (fin - inicio) * (100 - 2 * margen), 3)


def tarjeta(meta: str, titulo: str | None, parrafos: list[str]) -> str:
    """Tarjeta del recorrido: línea de fechas, título y texto."""
    partes = [f'<p class="meta">{html.escape(meta)}</p>']
    if titulo:
        partes.append(f"<h3>{html.escape(titulo)}</h3>")
    partes += [f"<p>{html.escape(t)}</p>" for t in parrafos]
    return "".join(partes)


def frase_hito(h) -> str:
    """Frase corta de la tarjeta (columna «frase» de hitos.csv); si falta, la descripción completa."""
    frase = getattr(h, "frase", None)
    return frase if isinstance(frase, str) and frase.strip() else h.descripcion


def datos_recorrido(d: dict, c: dict) -> dict:
    dias, hitos, alineacion = d["dias"], d["hitos"], d["alineacion"]
    util = utiles(dias)
    primera = util.iloc[0]
    sin_ajuste = {"tx": 0, "ty": 0, "rot": 0, "escala": 1}
    pasos = [{
        "hito": None, "parte": f"Parte 1 de {TOTAL_PARTES} · Al inicio", "ventana": None,
        "fotos": [{"foto": url_foto(primera["foto"]), "alt": html.escape(alt_foto(primera["fecha_hora_foto"])),
                   "rotulo": f"{fecha(primera['fecha'], dia_semana=True)}, {hora(primera['fecha_hora_foto'])}",
                   "ajuste": sin_ajuste}],
        "html": tarjeta(f"Parte 1 · {fecha(primera['fecha'])}", "Así se veía la obra al inicio",
                        ["Primera foto útil de la cámara. Siga bajando para ver qué cambió."])}]
    total = len(hitos)
    eje_hitos = []
    for h in hitos.itertuples():
        a_fecha, b_fecha = h.fecha_hora_antes.normalize(), h.fecha_hora_despues.normalize()
        ajuste = ajuste_par(alineacion, a_fecha, b_fecha) if pd.notna(h.vista) else None
        ventana = {k: ajuste[k] for k in ("zoom", "vx", "vy")} if ajuste else None
        aj_despues = {k: ajuste[k] for k in ("tx", "ty", "rot", "escala")} if ajuste else sin_ajuste
        eje_hitos.append({"n": int(h.numero), "x": x_en_periodo(dias, h.fecha_fin), "paso": len(pasos),
                          "aria": html.escape(f"Ir al cambio {h.numero}: {h.titulo}")})
        pasos.append({
            "hito": int(h.numero), "parte": f"Parte 2 de {TOTAL_PARTES} · Cambio {h.numero} de {total}", "ventana": ventana,
            "fotos": [
                {"foto": url_foto(h.foto_antes), "alt": html.escape(alt_foto(h.fecha_hora_antes, f"Antes del cambio: {h.titulo}.")),
                 "rotulo": f"Antes · {fecha(h.fecha_hora_antes, dia_semana=True)}, {hora(h.fecha_hora_antes)}",
                 "ajuste": sin_ajuste},
                {"foto": url_foto(h.foto_despues),
                 "alt": html.escape(alt_foto(h.fecha_hora_despues, f"Después del cambio: {h.titulo}.")),
                 "rotulo": f"{fecha(h.fecha_hora_despues, dia_semana=True)}, {hora(h.fecha_hora_despues)}",
                 "ajuste": aj_despues}],
            "html": tarjeta(f"Cambio {h.numero} de {total} · {rango(h.fecha_inicio, h.fecha_fin)}", h.titulo,
                            [frase_hito(h)])})
    inicio, fin = dias["fecha"].min(), dias["fecha"].max()
    meses_eje = pd.date_range(inicio.to_period("M").to_timestamp(), fin, freq="MS")
    return {
        "pasos": pasos,
        "saltar": {"ancla": "parte-hoy", "aria": "Saltar el recorrido e ir a la parte 3: cómo está hoy"},
        "eje": {"meses": [{"x": x_en_periodo(dias, max(m + pd.Timedelta(days=14), inicio)), "texto": MESES[m.month - 1]}
                          for m in meses_eje],
                "hitos": eje_hitos},
        "colores": {"si": c["si"], "si_texto": c["si_texto"], "borde": c["borde"], "fondo2": c["fondo2"]},
    }


def recorrido(d: dict, c: dict) -> None:
    hitos = d["hitos"]
    n = len(hitos)
    seccion("Partes 1 y 2 · Al inicio y qué cambió",
            f"{mayuscula(cambios_principales(n))} en el puente"
            if n else "Cómo estaba la obra al inicio", parte=2 if n else 1)
    st.html('<p class="entrada">¿Qué se puede comprobar de esta obra con las fotos de una cámara?</p>')
    if n:
        st.html('<p class="bajada">Baje para avanzar o elija un número en la línea de tiempo; la foto se queda fija y '
                'cambia con el texto.</p>')
    historia_componente(data=datos_recorrido(d, c), key="recorrido")


# ============================================================================
# Parte 3: time-lapse (componente propio)
# ============================================================================

# Un cuadro por día del periodo: la foto del día (la útil más cercana a las 12:00) o, si no
# hay evidencia, un cuadro «sin foto» del mismo largo, para que la falta se vea como una pausa.
# Las fotos de una vista se estabilizan con alineacion_dia.csv (la cámara se desplaza unos
# píxeles casi a diario) y se recortan a la zona común. Reproducir/pausar, tres velocidades,
# barra para ir a cualquier día (flechas del teclado) y una tira con la evidencia de cada día
# debajo. Las fotos se cargan por adelantado de a pocas; si la siguiente no llegó, se espera.
# «Ampliar» pone todo el bloque en pantalla completa sin detener la reproducción (si el
# navegador no lo admite, abre el visor de fotos con la foto del día).
TIMELAPSE_CSS = """
.tl { font-family: var(--st-font, sans-serif); color: var(--st-text-color); }
.tl .marco { position: relative; aspect-ratio: 5 / 4; overflow: hidden; border-radius: 10px; border: 1px solid var(--borde);
  box-sizing: border-box; background: var(--fondo2); width: min(100%, calc((100vh - 17rem) * 1.25)); margin: 0 auto; }
.tl .lienzo { position: absolute; inset: 0; transform-origin: 0 0; }
.tl .lienzo img { width: 100%; height: auto; display: block; transform-origin: 50% 50%; cursor: zoom-in; }
.tl .ampliar[hidden] { display: none; }
.tl .vacio { position: absolute; inset: 0; display: none; flex-direction: column; align-items: center; justify-content: center;
  gap: 0.4rem; text-align: center; padding: 1rem; background: var(--hueco); border: 2px dashed var(--no); border-radius: 10px;
  box-sizing: border-box; }
.tl .vacio b { font-size: clamp(1.1rem, 1rem + 1vw, 1.6rem); }
.tl .vacio span { font-size: 0.95rem; opacity: 0.85; }
.tl.sin-foto .vacio { display: flex; }
.tl.sin-foto .lienzo { visibility: hidden; }
.tl .fecha { position: absolute; left: 10px; top: 10px; padding: 6px 10px; border-radius: 5px; background: rgba(20, 20, 19, 0.82);
  color: #fff; font: 700 clamp(14px, 12px + 0.8vw, 19px)/1.2 var(--st-font, sans-serif); font-variant-numeric: tabular-nums; }
.tl .fecha small { font-weight: 600; opacity: 0.85; margin-left: 0.35em; }
.tl .fecha small.lejos { color: #FFD08A; }
.tl .aviso { position: absolute; left: 10px; bottom: 10px; right: 10px; padding: 6px 10px; border-radius: 5px;
  background: rgba(20, 20, 19, 0.82); color: #fff; font: 600 14px/1.3 var(--st-font, sans-serif); display: none; }
.tl .aviso.visible { display: block; }
.tl .controles { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem 0.75rem; margin: 0.7rem 0 0.4rem; }
.tl button { min-height: 44px; min-width: 44px; padding: 0 0.9rem; border-radius: 0.6rem; border: 1px solid var(--borde);
  background: transparent; color: inherit; font: 600 0.95rem/1 var(--st-font, sans-serif); cursor: pointer; }
.tl button:hover { border-color: var(--st-text-color); }
.tl button:focus-visible, .tl input:focus-visible { outline: 3px solid var(--st-text-color); outline-offset: 2px; }
.tl .play { background: var(--st-text-color); color: var(--st-background-color); border-color: var(--st-text-color); min-width: 8.5rem; }
.tl .vel { display: flex; gap: 0.35rem; align-items: center; }
.tl .vel .rot { font-size: 0.85rem; opacity: 0.75; margin-right: 0.15rem; }
.tl .vel button[aria-pressed="true"] { border-color: var(--st-text-color); box-shadow: inset 0 0 0 1px var(--st-text-color); }
.tl .pos { font-size: 0.88rem; opacity: 0.8; font-variant-numeric: tabular-nums; margin-left: auto; }
.tl .barra { position: relative; }
.tl input[type=range] { width: 100%; margin: 0; height: 44px; accent-color: var(--st-text-color); cursor: pointer; }
.tl .tira { display: flex; height: 10px; gap: 0; margin-top: -8px; border-radius: 2px; overflow: hidden; }
.tl .tira span { flex: 1 1 0; }
.tl .tira .util, .tl .ley .util { background: var(--si); }
.tl .tira .nose, .tl .ley .nose { background: repeating-linear-gradient(135deg, var(--no) 0 1.5px, transparent 1.5px 3.5px); }
.tl .tira .sin, .tl .ley .sin { background: var(--hueco); box-shadow: inset 0 -2px 0 var(--no); }
/* Leyenda de la tira: muestras del mismo alto y con los mismos colores y patrones */
.tl .ley { list-style: none; display: flex; flex-wrap: wrap; gap: 0.2rem 1.1rem; margin: -0.6rem 0 0; padding: 0;
  font-size: 0.8rem; opacity: 0.85; }
.tl .ley li { display: flex; align-items: center; gap: 0.4rem; }
.tl .ley span { display: inline-block; width: 1.6rem; height: 10px; border-radius: 2px; }
.tl .marcas { position: relative; height: 2.4rem; font-size: 0.72rem; }
.tl .marcas span { position: absolute; top: 3px; transform: translateX(-50%); white-space: nowrap; opacity: 0.75; }
.tl .marcas .vista { top: 0; height: 2.3rem; transform: none; border-left: 1.5px dotted var(--st-text-color); padding: 1.05rem 0 0 4px;
  box-sizing: border-box; opacity: 1; }
.tl .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
.tl .texto { margin: 0.2rem 0 0.9rem; font-size: 1rem; line-height: 1.5; max-width: 62ch; }
.tl .texto:empty { display: none; }
@media (max-width: 640px) { .tl .pos { margin-left: 0; width: 100%; } }
/* Computadora: la foto a la izquierda, con el alto limitado para que todo el bloque (encabezado de la
   sección, foto, barra, tira y leyenda) quepa debajo de la barra fija de Streamlit (64 px); a la derecha,
   los controles y el texto. La barra, la tira y la leyenda van debajo, a todo el ancho. */
@media (min-width: 1024px) {
  .tl { display: grid; grid-template-columns: auto minmax(0, 1fr); column-gap: 1.75rem; align-items: start; }
  .tl .marco { grid-column: 1; grid-row: 1; margin: 0;
    width: min(60vw, calc(max(260px, 100dvh - 64px - 17.5rem) * 1.25)); }
  .tl .lado { grid-column: 2; grid-row: 1; }
  .tl .lado .controles { margin-top: 0; }
  .tl .lado .pos { margin-left: 0; width: 100%; }
  .tl .barra, .tl .ley, .tl .sr { grid-column: 1 / -1; }
  .tl .barra { margin-top: 0.5rem; }
}
/* Pantalla completa (Fullscreen API sobre todo el bloque): la foto toma el mayor alto posible y
   deja visibles, a la derecha, los controles y, debajo, la barra, la tira y la leyenda. Los 7rem
   son la barra, la tira, las marcas y la leyenda; los 2rem, el relleno de arriba y de abajo. */
.tl.pc { box-sizing: border-box; width: 100vw; height: 100vh; overflow: hidden; padding: 1rem 1.5rem;
  background: var(--st-background-color); display: grid; grid-template-columns: auto minmax(0, 1fr);
  grid-template-rows: auto auto auto; align-content: center; column-gap: 1.75rem; }
.tl.pc .marco { grid-column: 1; grid-row: 1; margin: 0;
  width: min(calc(100vw - 3rem - 1.75rem - 17rem), calc((100vh - 2rem - 7rem) * 1.25)); }
.tl.pc .lienzo img { cursor: default; }
.tl.pc .lado { grid-column: 2; grid-row: 1; }
.tl.pc .lado .controles { margin-top: 0; }
.tl.pc .lado .pos { margin-left: 0; width: 100%; }
.tl.pc .barra, .tl.pc .ley, .tl.pc .sr { grid-column: 1 / -1; }
.tl.pc .barra { margin-top: 0.5rem; }
.tl.pc .ley { margin-bottom: 0; }
/* Pantalla completa angosta (celular): una columna; la foto deja lugar a los controles debajo. */
@media (max-width: 760px) {
  .tl.pc { grid-template-columns: minmax(0, 1fr); padding: 0.75rem; }
  .tl.pc .marco { width: min(100%, calc((100vh - 1.5rem - 15rem) * 1.25)); margin: 0 auto; }
  .tl.pc .lado { grid-column: 1; grid-row: 2; margin-top: 0.5rem; }
  .tl.pc .lado .texto { display: none; }
}
"""

TIMELAPSE_JS = """
export default function (component) {
  const { data, parentElement } = component;
  parentElement.querySelectorAll('.tl').forEach((e) => e.remove());
  const raiz = document.createElement('div');
  raiz.className = 'tl';
  Object.entries(data.colores).forEach(([k, v]) => raiz.style.setProperty('--' + k, v));
  parentElement.appendChild(raiz);
  const C = data.cuadros, N = C.length;
  const VELOCIDADES = data.velocidades;  // [etiqueta, cuadros por segundo]
  let i = data.inicio, vel = 1, reproduciendo = false, temporizador = null;
  const cache = new Map();

  raiz.innerHTML = '<div class="marco"><div class="lienzo"><img alt=""></div>' +
    '<div class="vacio" aria-hidden="true"><b>Sin foto de la obra</b><span></span></div>' +
    '<span class="fecha" aria-hidden="true"></span><span class="aviso" aria-hidden="true"></span>' +
    '<button type="button" class="ampliar"></button></div>' +
    '<div class="lado"><div class="controles"><button type="button" class="play"></button>' +
    '<div class="vel" role="group" aria-label="Velocidad"><span class="rot" aria-hidden="true">Velocidad</span>' +
    VELOCIDADES.map((v, k) => '<button type="button" data-v="' + k + '">' + v[0] + '</button>').join('') + '</div>' +
    '<span class="pos" aria-hidden="true"></span></div><p class="texto"></p></div>' +
    '<div class="barra"><input type="range" min="0" max="' + (N - 1) + '" step="1" aria-label="Día del time-lapse">' +
    '<div class="tira" aria-hidden="true">' + C.map((c) => '<span class="' + c.e + '"></span>').join('') + '</div>' +
    '<div class="marcas" aria-hidden="true">' + data.marcas.map((m) =>
      '<span class="' + (m.vista ? 'vista' : '') + '" style="left:' + m.x + '%">' + m.texto + '</span>').join('') + '</div></div>' +
    '<ul class="ley" aria-label="Leyenda de la tira de días">' + data.leyenda.map((l) =>
      '<li><span class="' + l.e + '" aria-hidden="true"></span>' + l.texto + '</li>').join('') + '</ul>' +
    '<p class="sr" aria-live="polite"></p>';

  const img = raiz.querySelector('.lienzo img'), lienzo = raiz.querySelector('.lienzo');
  const fecha = raiz.querySelector('.fecha'), aviso = raiz.querySelector('.aviso');
  const vacio = raiz.querySelector('.vacio span'), pos = raiz.querySelector('.pos');
  const play = raiz.querySelector('.play'), rango = raiz.querySelector('input'), vivo = raiz.querySelector('.sr');
  const botonesVel = [...raiz.querySelectorAll('.vel button')];
  raiz.querySelector('.texto').textContent = data.texto || '';

  function precargar(desde) {
    for (let k = desde; k < Math.min(N, desde + 12); k++) {
      const u = C[k].u;
      if (u && !cache.has(u)) { const im = new Image(); im.src = u; cache.set(u, im); }
    }
  }
  const listo = (k) => !C[k].u || (cache.has(C[k].u) && cache.get(C[k].u).complete);

  function dibujar(anunciar) {
    const c = C[i];
    raiz.classList.toggle('sin-foto', !c.u);
    if (c.u) {
      img.src = c.u;
      img.alt = c.alt;
      const v = data.vistas[c.v];
      lienzo.style.transform = v ? 'scale(' + v.zoom + ') translate(' + (-v.vx) + '%,' + (-v.vy) + '%)' : 'none';
      img.style.transform = c.a ? 'translate(' + c.a.tx + '%,' + c.a.ty + '%) rotate(' + c.a.rot + 'deg) scale(' + c.a.escala + ')' : 'none';
    } else vacio.textContent = c.motivo;
    fecha.innerHTML = c.t + (c.h ? '<small class="' + (c.lejos ? 'lejos' : '') + '">' + c.h + '</small>' : '');
    btnAmpliar.hidden = !c.u && !enPantallaCompleta();  // en pantalla completa, siempre se puede salir
    aviso.textContent = c.aviso || '';
    aviso.classList.toggle('visible', !!c.aviso);
    pos.textContent = 'Día ' + (i + 1) + ' de ' + N;
    rango.value = i;
    rango.setAttribute('aria-valuetext', c.largo + (c.u ? ', foto de las ' + c.h : ', sin foto de la obra'));
    if (anunciar) vivo.textContent = c.largo + (c.u ? '' : ', sin foto de la obra') + (c.aviso ? '. ' + c.aviso : '');
    precargar(i + 1);
  }
  function paso() {
    if (i >= N - 1) { pausar(); return; }
    if (!listo(i + 1)) { precargar(i + 1); return; }  // la siguiente foto aún no llega: se espera
    i += 1;
    dibujar(false);
  }
  function reproducir() {
    if (i >= N - 1) i = 0;
    reproduciendo = true;
    clearInterval(temporizador);
    temporizador = setInterval(paso, 1000 / VELOCIDADES[vel][1]);
    actualizarBotones();
    dibujar(false);
  }
  function pausar() {
    reproduciendo = false;
    clearInterval(temporizador);
    actualizarBotones();
    vivo.textContent = 'En pausa: ' + C[i].largo;
  }
  function actualizarBotones() {
    play.textContent = reproduciendo ? '❚❚ Pausar' : (i >= N - 1 ? '▶ Reproducir' : '▶ Reproducir');
    play.setAttribute('aria-label', reproduciendo ? 'Pausar el time-lapse' : 'Reproducir el time-lapse');
    botonesVel.forEach((b, k) => b.setAttribute('aria-pressed', k === vel ? 'true' : 'false'));
  }
  play.addEventListener('click', () => (reproduciendo ? pausar() : reproducir()));
  // «Ampliar» pone todo el bloque en pantalla completa (Fullscreen API) sin tocar la reproducción;
  // Escape o «Salir de pantalla completa» vuelven a la vista normal en el mismo día. Si el
  // navegador no la admite (p. ej., Safari de iPhone), se pausa y se abre el visor de fotos.
  const btnAmpliar = raiz.querySelector('.ampliar');
  const puedePC = !!(document.fullscreenEnabled || document.webkitFullscreenEnabled) &&
    !!(raiz.requestFullscreen || raiz.webkitRequestFullscreen);
  const enPantallaCompleta = () => raiz.classList.contains('pc');
  function rotularAmpliar() {
    const pc = enPantallaCompleta();
    btnAmpliar.innerHTML = pc ? '&#10005; Salir de pantalla completa' : '&#10530; Ampliar';
    btnAmpliar.setAttribute('aria-label', pc ? 'Salir de pantalla completa (Escape)'
      : (puedePC ? 'Ver el time-lapse en pantalla completa' : 'Pausar y ampliar la foto a pantalla completa'));
  }
  function alCambiarPC() {
    const el = document.fullscreenElement || document.webkitFullscreenElement;
    // Si el componente vive en un shadow root, el documento informa el anfitrión: se mira también :fullscreen
    const coincide = (sel) => { try { return raiz.matches(sel); } catch (e) { return false; } };
    const pc = el === raiz || coincide(':fullscreen') || coincide(':-webkit-full-screen');
    const antes = enPantallaCompleta();
    if (pc === antes) return;
    raiz.classList.toggle('pc', pc);
    rotularAmpliar();
    dibujar(false);
    if (!pc) btnAmpliar.focus();  // de vuelta en la vista normal, el foco queda en «Ampliar»
  }
  function ampliar() {
    if (enPantallaCompleta()) {
      (document.exitFullscreen || document.webkitExitFullscreen).call(document);
      return;
    }
    if (puedePC) {
      const r = (raiz.requestFullscreen || raiz.webkitRequestFullscreen).call(raiz);
      if (r && r.catch) r.catch(() => { if (reproduciendo) pausar(); visor(); });
      return;
    }
    if (reproduciendo) pausar();
    visor();
  }
  function visor() {
    const c = C[i];
    if (c.u) abrirVisor(raiz, [{ u: c.u, alt: c.alt, t: c.largo + ', ' + c.h }], 0);
  }
  document.addEventListener('fullscreenchange', alCambiarPC);
  document.addEventListener('webkitfullscreenchange', alCambiarPC);
  rotularAmpliar();
  btnAmpliar.addEventListener('click', ampliar);
  img.addEventListener('click', () => { if (!enPantallaCompleta()) ampliar(); });
  botonesVel.forEach((b, k) => b.addEventListener('click', () => {
    vel = k;
    if (reproduciendo) reproducir(); else actualizarBotones();
  }));
  rango.addEventListener('input', () => { if (reproduciendo) pausar(); i = Number(rango.value); dibujar(true); });

  precargar(Math.max(0, i - 2));
  dibujar(false);
  actualizarBotones();
  const soltar = () => { clearInterval(temporizador); document.removeEventListener('fullscreenchange', alCambiarPC);
    document.removeEventListener('webkitfullscreenchange', alCambiarPC); };
  const vigia = new MutationObserver(() => { if (!raiz.isConnected) { soltar(); vigia.disconnect(); } });
  vigia.observe(parentElement, { childList: true });
  return () => { soltar(); raiz.remove(); };
}
"""

timelapse_componente = componente("timelapse", TIMELAPSE_CSS, TIMELAPSE_JS)


def estabilizacion(alineacion: pd.DataFrame) -> tuple[dict, dict]:
    """Por día: ajuste CSS que lleva su foto al marco del día central de su vista; por vista: el
    recorte común que oculta los bordes sin imagen de todas sus fotos."""
    por_dia, por_vista = {}, {}
    for v, g in alineacion.groupby("vista"):
        g = g.sort_values("fecha")
        centro = matriz_dia(alineacion, g["fecha"].iloc[len(g) // 2])
        inversas = []
        for f in g["fecha"]:
            inversa = np.linalg.inv(matriz_dia(alineacion, f) @ np.linalg.inv(centro))  # foto del día -> marco central
            inversas.append(inversa)
            por_dia[f] = transformacion_css(inversa)
        por_vista[int(v)] = ventana_comun(inversas)
    return por_dia, por_vista


def datos_timelapse(d: dict, c: dict) -> dict:
    dias, vistas = d["dias"], d["vistas"]
    ajustes, recortes = estabilizacion(d["alineacion"])
    cambios = list(cambios_de_vista(vistas))
    cuadros = []
    for r in dias.itertuples():
        base = {"t": fecha(r.fecha, dia_semana=True), "largo": fecha_larga(r.fecha, dia_semana=True),
                "e": CLAVE_ESTADO[r.estado]}
        aviso = next((f"Desde el {fecha(f, anio=False)} la cámara muestra otra vista" for f in cambios
                      if pd.Timedelta(0) <= r.fecha - f < pd.Timedelta(days=4)), None)
        if r.estado == UTIL:
            minutos = abs(r.fecha_hora_foto.hour * 60 + r.fecha_hora_foto.minute - 720)
            cuadros.append({**base, "u": url_foto(r.foto), "h": hora(r.fecha_hora_foto),
                            "lejos": minutos > MINUTOS_LEJOS_MEDIODIA, "v": int(r.vista), "a": ajustes.get(r.fecha),
                            "alt": alt_foto(r.fecha_hora_foto), "aviso": aviso})
        else:
            motivo = "No hay foto ese día" if r.estado == SIN_FOTO else "Hay fotos, pero no se ve la obra"
            cuadros.append({**base, "u": None, "motivo": motivo, "aviso": aviso})
    inicio, fin = dias["fecha"].min(), dias["fecha"].max()
    x = lambda f: round((f - inicio) / (fin - inicio + pd.Timedelta(days=1)) * 100, 3)
    marcas = [{"x": x(m + pd.Timedelta(days=15)), "texto": MESES[m.month - 1], "vista": False}
              for m in pd.date_range(inicio.to_period("M").to_timestamp(), fin, freq="MS") if m + pd.Timedelta(days=15) >= inicio]
    marcas += [{"x": x(f), "texto": "otra vista", "vista": True} for f in cambios]
    ultimo_util = int(np.flatnonzero(dias["estado"].eq(UTIL).to_numpy())[-1])
    return {"cuadros": cuadros, "vistas": {str(k): v for k, v in recortes.items()}, "marcas": marcas,
            "inicio": ultimo_util, "velocidades": [["Lenta", 3], ["Normal", 6], ["Rápida", 12]],
            "leyenda": [{"e": CLAVE_ESTADO[e], "texto": LEYENDA[e]} for e in ESTADOS],
            "colores": {"si": c["si"], "no": c["no"], "hueco": c["hueco"], "borde": c["borde"], "fondo2": c["fondo2"]}}


def hoy(d: dict) -> None:
    dias, hitos = d["dias"], d["hitos"]
    util = utiles(dias)
    ultima = util.iloc[-1]
    cambio = cambios_de_vista(d["vistas"])
    seccion("Parte 3 · Cómo está hoy", f"La última foto útil es del {fecha_larga(ultima['fecha'])}", id_="parte-hoy",
            frase="Un cuadro por día. Los días sin foto útil aparecen como una pausa.", parte=3)
    lejos = util[(util["fecha_hora_foto"].dt.hour * 60 + util["fecha_hora_foto"].dt.minute - 720).abs()
                 > MINUTOS_LEJOS_MEDIODIA]
    texto = []
    estado = frase_estado(hitos)
    if estado:
        texto.append(estado)
    if len(cambio):
        texto.append(f"Desde el {fecha_larga(cambio.iloc[0])} la cámara muestra otra vista, más cerca de la vía, y el "
                     "puente casi no se ve.")
    # El texto va dentro del componente: al lado de la foto en computadora, debajo de los controles en celular
    timelapse_componente(data={**datos_timelapse(d, d["c"]), "texto": " ".join(texto)}, key="timelapse")
    descripcion(
        f"Time-lapse de {len(dias)} días, {rango_largo(dias['fecha'].min(), dias['fecha'].max())}. "
        f"{len(util)} cuadros tienen foto y {len(dias) - len(util)} son pausas «sin foto de la obra» (cuadro con borde "
        "punteado). La tira bajo la barra muestra cada día: relleno azul si hay foto útil, rayado si hay fotos pero "
        "no se ve la obra y franja inferior si no hay foto. "
        + (f"Una línea punteada marca el cambio de vista del {fecha_larga(cambio.iloc[0])}. " if len(cambio) else "")
        + (f"En {plural(len(lejos), 'día')} no hay foto útil cerca del mediodía y se muestra la más cercana; su hora "
           "aparece resaltada junto a la fecha. " if len(lejos) else "")
        + "Las fotos se alinean entre sí porque la cámara se desplaza unos píxeles casi a diario; por eso se ven un "
          "poco recortadas.",
        "Descripción del time-lapse")


# ============================================================================
# Fotos por mes, en «Ficha técnica» (un punto por foto; componente propio)
# ============================================================================

# Una fila por mes; cada punto es una foto. Los puntos se agrupan por estado (útil, excluida
# por calidad, de noche, sin vista de la obra), siempre en ese orden y separados por un
# espacio: la posición identifica el estado además del color. Todas las filas tienen el mismo
# alto, así que el largo es proporcional al número de fotos. Las cifras de cada mes van en
# texto junto a la fila. El paso entre puntos se elige según el ancho disponible.
PUNTOS_CSS = """
.pts { font-family: var(--st-font, sans-serif); color: var(--st-text-color); position: relative; }
.pts .ley { list-style: none; display: flex; flex-wrap: wrap; gap: 0.35rem 1.1rem; padding: 0; margin: 0 0 0.8rem; font-size: 0.9rem; }
.pts .ley li { display: flex; align-items: center; gap: 0.4rem; }
.pts .ley i { width: 0.8rem; height: 0.8rem; border-radius: 50%; display: inline-block; }
.pts .ley small { opacity: 0.75; font-variant-numeric: tabular-nums; }
.pts .fila { display: grid; grid-template-columns: 8.5rem minmax(0, 1fr); column-gap: 0.9rem; align-items: center;
  padding: 0.35rem 0; border-top: 1px solid var(--borde); }
.pts .rot { font-size: 0.88rem; line-height: 1.3; }
.pts .rot b { display: block; font-size: 0.95rem; }
.pts .rot span { opacity: 0.78; font-variant-numeric: tabular-nums; }
.pts canvas { display: block; }
.pts .tip { position: absolute; pointer-events: none; padding: 6px 9px; border-radius: 5px; background: var(--st-text-color);
  color: var(--st-background-color); font-size: 0.85rem; line-height: 1.3; white-space: nowrap; display: none; z-index: 3; }
@media (max-width: 560px) {
  .pts .fila { grid-template-columns: minmax(0, 1fr); row-gap: 0.25rem; }
  .pts .rot b { display: inline; margin-right: 0.4rem; }
}
"""

PUNTOS_JS = """
export default function (component) {
  const { data, parentElement } = component;
  parentElement.querySelectorAll('.pts').forEach((e) => e.remove());
  const raiz = document.createElement('div');
  raiz.className = 'pts';
  raiz.style.setProperty('--borde', data.borde);
  parentElement.appendChild(raiz);
  const orden = data.orden;
  const fmt = (n) => n.toLocaleString('es-CR').replace(/\\s|\\./g, '\\u202f');

  raiz.innerHTML = '<ul class="ley" aria-label="Leyenda: cada punto es una foto">' + orden.map((k) =>
    '<li><i style="background:' + data.colores[k] + '"></i>' + data.etiquetas[k] + ' <small>' + fmt(data.totales[k]) +
    '</small></li>').join('') + '</ul>' +
    data.meses.map((m, j) => '<div class="fila"><div class="rot"><b>' + m.nombre + '</b><span>' + fmt(m.total) + ' fotos · ' +
      fmt(m.n.util) + ' útiles</span></div><canvas data-j="' + j + '" role="img" aria-label="' + m.aria + '"></canvas></div>').join('') +
    '<div class="tip" aria-hidden="true"></div>';
  const lienzos = [...raiz.querySelectorAll('canvas')];
  const tip = raiz.querySelector('.tip');
  let disposicion = null;

  function disponer(ancho) {
    // Paso (px entre puntos) y filas por mes: el mayor paso con el que el mes más grande cabe
    // en el ancho sin que una fila pase de ALTO_MAX px.
    const ALTO_MAX = ancho < 560 ? 54 : 64, HUECO = 2;
    for (const p of [6, 5, 4.5, 4, 3.5, 3, 2.5, 2, 1.5]) {
      for (let r = 1; r * p <= ALTO_MAX; r++) {
        const cols = data.meses.map((m) => orden.reduce((s, k) => s + Math.ceil(m.n[k] / r) + (m.n[k] ? HUECO : 0), -HUECO));
        if (Math.max(...cols) * p <= ancho) return { p, r, HUECO };
      }
    }
    return { p: 1.5, r: Math.ceil(ALTO_MAX / 1.5), HUECO };
  }

  function dibujar() {
    const ancho = lienzos[0].parentElement.clientWidth - (raiz.clientWidth >= 560 ? lienzos[0].previousElementSibling.offsetWidth + 14 : 0);
    if (ancho <= 0) return;
    disposicion = disponer(ancho);
    const { p, r, HUECO } = disposicion;
    const dpr = window.devicePixelRatio || 1;
    lienzos.forEach((cv) => {
      const m = data.meses[Number(cv.dataset.j)];
      cv.width = Math.round(ancho * dpr); cv.height = Math.round(r * p * dpr);
      cv.style.width = ancho + 'px'; cv.style.height = (r * p) + 'px';
      const ctx = cv.getContext('2d');
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, ancho, r * p);
      let col = 0;
      cv._segmentos = [];
      orden.forEach((k) => {
        const n = m.n[k];
        if (!n) return;
        ctx.fillStyle = data.colores[k];
        const x0 = col * p;
        for (let i = 0; i < n; i++) {
          const x = (col + Math.floor(i / r)) * p, y = (i % r) * p;
          if (p >= 3) { ctx.beginPath(); ctx.arc(x + p / 2, y + p / 2, p * 0.4, 0, 6.2832); ctx.fill(); }
          else ctx.fillRect(x, y, Math.max(p - 0.4, 1), Math.max(p - 0.4, 1));
        }
        col += Math.ceil(n / r);
        cv._segmentos.push({ x0, x1: col * p, k, n });
        col += HUECO;
      });
    });
  }
  lienzos.forEach((cv) => {
    cv.addEventListener('mousemove', (ev) => {
      const rc = cv.getBoundingClientRect(), x = ev.clientX - rc.left;
      const s = (cv._segmentos || []).find((g) => x >= g.x0 && x <= g.x1 + 2);
      if (!s) { tip.style.display = 'none'; return; }
      const m = data.meses[Number(cv.dataset.j)];
      tip.textContent = m.nombre + ' · ' + data.etiquetas[s.k] + ': ' + fmt(s.n) + ' fotos';
      const rr = raiz.getBoundingClientRect();
      tip.style.display = 'block';
      tip.style.left = Math.min(ev.clientX - rr.left + 12, rr.width - tip.offsetWidth - 4) + 'px';
      tip.style.top = (rc.top - rr.top - 34) + 'px';
    });
    cv.addEventListener('mouseleave', () => { tip.style.display = 'none'; });
  });
  dibujar();
  const obs = new ResizeObserver(() => { if (!raiz.isConnected) { obs.disconnect(); return; } dibujar(); });
  obs.observe(raiz);
  return () => { obs.disconnect(); raiz.remove(); };
}
"""

puntos_componente = componente("puntos_por_mes", PUNTOS_CSS, PUNTOS_JS)


def conteo_mensual(fotos: pd.DataFrame) -> pd.DataFrame:
    """Fotos por mes y estado (columnas en el orden de ESTADOS_FOTO)."""
    return pd.crosstab(fotos["mes"], fotos["estado"]).reindex(columns=ESTADOS_FOTO, fill_value=0)


def fotos_por_mes(d: dict, c: dict) -> None:
    tabla = conteo_mensual(d["fotos"])
    util = tabla["útil"]
    poco = util.idxmin()
    seccion("Fotos por mes",
            f"{mes_largo(poco)} es el mes con menos fotos útiles: {miles(util[poco])}, frente a "
            f"{miles(util.drop(poco).min())} o más en los demás",
            f"Cada punto es una de las {miles(len(d['fotos']))} fotos de la cámara, según su estado.")
    etiquetas = {CLAVE_FOTO[e]: mayuscula(e) for e in ESTADOS_FOTO}
    meses = []
    for periodo, fila in tabla.iterrows():
        n = {CLAVE_FOTO[e]: int(fila[e]) for e in ESTADOS_FOTO}
        aria = f"{mes_largo(periodo)}: " + ", ".join(f"{miles(fila[e])} {e}" for e in ESTADOS_FOTO)
        meses.append({"nombre": f"{mayuscula(MESES[periodo.month - 1])} {periodo.year}", "n": n, "total": int(fila.sum()),
                      "aria": html.escape(aria)})
    puntos_componente(data={"meses": meses, "orden": [CLAVE_FOTO[e] for e in ESTADOS_FOTO], "etiquetas": etiquetas,
                            "totales": {CLAVE_FOTO[e]: int(tabla[e].sum()) for e in ESTADOS_FOTO},
                            "colores": {k: c[k] for k in ("util", "calidad", "noche", "sinvista")}, "borde": c["borde"]},
                      key="puntos_mes")
    tramos = tramos_sin_evidencia(d["dias"])
    sin_util = int(d["dias"]["estado"].ne(UTIL).sum())
    st.markdown(
        f"{miles(sin_util)} de los {miles(len(d['dias']))} días {'no tiene' if sin_util == 1 else 'no tienen'} ninguna foto útil"
        + (f"; el tramo más largo suma {plural(int(tramos.iloc[0]['dias']), 'día')} seguidos, "
           f"{rango_largo(tramos.iloc[0]['inicio'], tramos.iloc[0]['fin'])}." if len(tramos) else "."))
    with st.expander("Descripción del gráfico y tabla"):
        st.markdown(
            f"Una fila por mes, {rango_largo(d['dias']['fecha'].min(), d['dias']['fecha'].max())}. Cada punto es una foto; "
            "dentro de cada fila los puntos van agrupados, de izquierda a derecha, en fotos útiles, excluidas por calidad, "
            "de noche y sin vista de la obra, separados por un espacio. El largo de cada grupo es proporcional a su número "
            "de fotos. Las fotos «excluidas por calidad» incluyen las de luz insuficiente, dañadas, sobreexpuestas, "
            "empañadas, de orientación dudosa e ilegibles.")
        tabla_html = "".join(
            f"<tr><th scope='row'>{mes_largo(p)}</th>" + "".join(f"<td class='n'>{miles(v)}</td>" for v in fila)
            + f"<td class='n'>{miles(fila.sum())}</td></tr>" for p, fila in tabla.iterrows())
        st.html(f"<div class='envoltura'><table class='tabla'><caption>Fotos por mes y estado</caption><thead><tr><th>Mes</th>"
                + "".join(f"<th class='n'>{mayuscula(e)}</th>" for e in ESTADOS_FOTO)
                + f"<th class='n'>Total</th></tr></thead><tbody>{tabla_html}</tbody></table></div>")


def cierre_historia(d: dict) -> str | None:
    """Dos frases: qué permiten afirmar las fotos y qué no."""
    dias, hitos = d["dias"], d["hitos"]
    sin_util = int(dias["estado"].ne(UTIL).sum())
    no_permiten = (f"No permiten saber qué pasó en los {plural(sin_util, 'día')} sin fotos útiles, ni el costo, los "
                   "plazos o el avance de la obra.")
    if hitos.empty:
        return no_permiten
    # Meses del primer y el último cambio de la historia: «en noviembre de 2025», «entre octubre y
    # noviembre de 2025» o «entre diciembre de 2025 y enero de 2026».
    a, b = hitos["fecha_inicio"].min().to_period("M"), hitos["fecha_fin"].max().to_period("M")
    if a == b:
        cuando = f"en {minuscula(mes_largo(a))}"
    elif a.year == b.year:
        cuando = f"entre {MESES_LARGO[a.month - 1]} y {minuscula(mes_largo(b))}"
    else:
        cuando = f"entre {minuscula(mes_largo(a))} y {minuscula(mes_largo(b))}"
    n = len(hitos)
    afirmar = f"Las fotos permiten afirmar que {cuando} hubo {cambios_principales(n)} en el puente"
    uso = hito_en_uso(hitos)
    if uso is not None:
        afirmar += f" y que desde el {fecha_larga(uso['fecha_fin'])} circulan vehículos sobre él"
    return f"{afirmar}. {no_permiten}"


def pestana_historia(d: dict, c: dict) -> None:
    lo_esencial(d)
    recorrido(d, c)
    hoy(d)
    st.html('<div class="seccion" aria-hidden="true"></div>')
    cierre = cierre_historia(d)
    if cierre:
        st.html(f'<p class="cierre">{html.escape(cierre)}</p>')
    st.html('<p class="alcance">El sitio no informa la ubicación exacta de la obra ni su motivo, porque no se desprenden '
            'de las fotos. El detalle de cada día y el método están en las pestañas «Explorar y verificar» y «Ficha '
            'técnica».</p>')


# ============================================================================
# Calendario de días (componente propio)
# ============================================================================

# Una cuadrícula por mes con los días de la semana. Cada día se distingue por color y por
# forma: relleno azul (con foto útil), rayado (con fotos, sin vista de la obra) y contorno
# punteado (sin foto). Dos modos, los dos con botones de 44 px y meses en una fila con
# desplazamiento horizontal:
#   dia     se elige un día cualquiera del periodo para ver su detalle.
#   elegir  se eligen dos días con foto útil para compararlos.
# Teclado: Tab entra al calendario, las flechas recorren los días elegibles, Inicio/Fin van al
# primero y al último, Enter o Espacio eligen.
CALENDARIO_CSS = """
.cal { position: relative; font-family: var(--st-font, sans-serif); color: var(--tinta); }
.cal td, .cal .dia, .cal .meses { position: relative; }
.cal .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
.cal button { font: inherit; color: inherit; -webkit-tap-highlight-color: transparent; touch-action: manipulation; }

.cal .c { position: relative; display: flex; align-items: center; justify-content: center; box-sizing: border-box;
  width: 100%; height: 100%; border-radius: 5px; border: 1.5px solid transparent; font-variant-numeric: tabular-nums; }
.cal .c.util { background: var(--si); color: var(--si-texto); }
.cal .c.nose { border-color: var(--no); color: var(--tinta);
  background: repeating-linear-gradient(135deg, var(--no-suave) 0 2.5px, transparent 2.5px 6px); }
.cal .c.sin { border: 1.5px dashed var(--no); color: var(--tinta); }
.cal .c.fuera { color: var(--tenue); opacity: 0.5; }
.cal .c.sel { background: var(--tinta); color: var(--fondo); border-color: var(--tinta); }

.cal .leyenda { list-style: none; display: flex; flex-wrap: wrap; gap: 0.4rem 1.25rem; padding: 0; margin: 0 0 0.9rem;
  font-size: 0.9rem; color: var(--tenue); }
.cal .leyenda li { display: flex; align-items: center; gap: 0.45rem; }
.cal .leyenda .c { width: 1.15rem; height: 1.15rem; border-radius: 4px; }

.cal table { border-collapse: collapse; border-spacing: 0; table-layout: fixed; width: calc(7 * var(--celda)); }
.cal caption { text-align: left; font-weight: 700; font-size: 0.95rem; padding: 0 0 0.3rem; }
.cal th { font-size: 0.7rem; font-weight: 600; color: var(--tenue); height: 1.4rem; padding: 0; }
.cal td { width: var(--celda); height: var(--celda); padding: 0; box-sizing: border-box; }
.cal { --celda: 44px; --hueco: 3px; }
.cal .dia { display: block; width: var(--celda); height: var(--celda); padding: var(--hueco); margin: 0;
  border: 0; background: none; box-sizing: border-box; }
.cal button.dia { cursor: pointer; border-radius: 8px; }
.cal button.dia:hover .c { box-shadow: 0 0 0 2px var(--tinta); }
.cal button.dia:focus-visible { outline: 3px solid var(--tinta); outline-offset: -1px; }
.cal .c { font-size: 0.85rem; }
.cal .c.util, .cal .c.sel { font-weight: 700; }
.cal .marca { display: inline-flex; align-items: center; justify-content: center; min-width: 18px; height: 18px;
  border-radius: 9px; box-sizing: border-box; border: 1.5px solid var(--tinta); background: var(--fondo);
  color: var(--tinta); font-size: 0.7rem; font-weight: 700; line-height: 1; }
.cal .c .marca { position: absolute; top: -6px; right: -6px; }
.cal .meses { display: flex; gap: 16px; overflow-x: auto; scroll-snap-type: x mandatory; overscroll-behavior-x: contain;
  padding: 2px 2px 10px; scrollbar-width: thin; max-width: 100%; box-sizing: border-box; }
.cal .mes { flex: 0 0 auto; scroll-snap-align: start; }

.cal .controles { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; margin: 0 0 0.6rem; }
.cal .boton { min-height: 44px; display: inline-flex; align-items: center; gap: 0.6rem; padding: 0.35rem 0.9rem;
  border: 1px solid var(--borde); border-radius: var(--radio); background: transparent; cursor: pointer; text-align: left; }
.cal .boton:hover { border-color: var(--tinta); }
.cal .boton:focus-visible { outline: 3px solid var(--tinta); outline-offset: 2px; }
.cal .boton:disabled { opacity: 0.4; cursor: default; border-color: var(--borde); }
.cal .ranura { padding-left: 0.6rem; }
.cal .ranura .rot { display: block; font-size: 0.78rem; color: var(--tenue); line-height: 1.2; }
.cal .ranura b { display: block; line-height: 1.25; }
.cal .ranura[aria-pressed="true"] { border-color: var(--tinta); box-shadow: inset 0 0 0 1px var(--tinta); }
.cal .nav { margin-left: auto; display: flex; gap: 0.5rem; }
.cal .nav .boton { width: 44px; justify-content: center; padding: 0; font-size: 1.2rem; }
.cal .aviso { margin: 0 0 0.6rem; font-size: 0.95rem; min-height: 1.4em; }
@media (max-width: 640px) { .cal .nav { margin-left: 0; } }
/* Las flechas quedan sobre el borde derecho del último mes visible (ancho calculado en el JS). */
.cal > .controles { max-width: var(--ancho-meses, none); }
/* En pantallas anchas, celdas un poco menores para que quepan cuatro meses completos. */
@media (min-width: 1600px) { .cal { --celda: 42px; } }
"""

CALENDARIO_JS = """
const memoria = new Map();  // estado de cada calendario entre redibujos: ranura activa, foco, desplazamiento

export default function (component) {
  const { data, setTriggerValue, parentElement } = component;
  const m = memoria.get(data.id) || {};
  memoria.set(data.id, m);
  const activoAntes = parentElement.getRootNode().activeElement;
  if (activoAntes && parentElement.contains(activoAntes)) m.enfocar = selector(activoAntes);
  const viejo = parentElement.querySelector('.cal');
  if (viejo) m.scroll = viejo.querySelector('.meses').scrollLeft;
  // «Ver en detalle» (data.ir cambia en cada pedido): mostrar el mes del día elegido aunque el
  // calendario recuerde otro desplazamiento.
  const irAlMes = data.ir != null && data.ir !== m.ir;
  if (irAlMes) { m.ir = data.ir; m.scroll = undefined; }
  parentElement.querySelectorAll('.cal').forEach((e) => e.remove());

  const unico = data.modo === 'dia';  // un día cualquiera; si no, dos días con foto útil
  const raiz = document.createElement('div');
  raiz.className = 'cal ' + data.modo;
  Object.entries(data.colores).forEach(([k, v]) => raiz.style.setProperty('--' + k, v));
  parentElement.appendChild(raiz);

  const SEMANA = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo'];
  const TEXTO = { util: 'hay foto útil', nose: 'hay fotos pero no se ve la obra', sin: 'no hay foto', fuera: 'fuera del periodo' };
  const NOMBRE = { primera: 'primera', segunda: 'segunda' };
  const esc = (s) => String(s).replace(/[&<>"]/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[ch]));
  const dia = {};
  const elegibles = [];
  data.meses.forEach((mes) => mes.dias.forEach((d) => {
    dia[d.f] = d;
    if (unico ? !!d.e : d.e === 'util') elegibles.push(d.f);
  }));
  let primera = data.primera, segunda = data.segunda, elegido = data.dia;
  let activo = m.activo || 'primera';
  let foco = m.foco && elegibles.includes(m.foco) ? m.foco : (unico ? elegido : (activo === 'primera' ? primera : segunda)) || elegibles[0];
  let aviso = '', avisoSr = '';

  function selector(el) {
    if (el.dataset && el.dataset.f) return '[data-f="' + el.dataset.f + '"]';
    if (el.dataset && el.dataset.ranura) return '[data-ranura="' + el.dataset.ranura + '"]';
    if (el.dataset && el.dataset.nav) return '[data-nav="' + el.dataset.nav + '"]';
    return null;
  }

  function celda(d) {
    const estado = d.e || 'fuera';
    if (elegibles.includes(d.f)) {
      const n = unico ? (d.f === elegido ? 1 : 0) : (d.f === primera ? 1 : d.f === segunda ? 2 : 0);
      const etiqueta = d.t + ', ' + TEXTO[estado] +
        (unico ? (n ? ', día elegido' : '') : (n === 1 ? ', primera fecha' : n === 2 ? ', segunda fecha' : ''));
      return '<td><button type="button" class="dia" data-f="' + d.f + '" tabindex="' + (d.f === foco ? 0 : -1) +
        '" aria-pressed="' + (n ? 'true' : 'false') + '" aria-label="' + esc(etiqueta) + '"><span class="c ' +
        (n ? 'sel' : estado) + '" aria-hidden="true">' + d.d + (n && !unico ? '<span class="marca">' + n + '</span>' : '') +
        '</span></button></td>';
    }
    const extra = d.e ? '; no se puede elegir' : '';
    return '<td><span class="dia"><span class="c ' + estado + '" aria-hidden="true">' + d.d + '</span>' +
      '<span class="sr">' + esc(d.t + ', ' + TEXTO[estado] + extra) + '</span></span></td>';
  }

  function mesHtml(mes) {
    const celdas = [];
    for (let i = 0; i < mes.salto; i++) celdas.push('<td></td>');
    mes.dias.forEach((d) => celdas.push(celda(d)));
    while (celdas.length % 7) celdas.push('<td></td>');
    let filas = '';
    for (let i = 0; i < celdas.length; i += 7) filas += '<tr>' + celdas.slice(i, i + 7).join('') + '</tr>';
    return '<div class="mes"><table><caption>' + esc(mes.nombre) + '</caption><thead><tr>' +
      SEMANA.map((s) => '<th scope="col"><span aria-hidden="true">' + s[0].toUpperCase() + '</span><span class="sr">' +
        s + '</span></th>').join('') + '</tr></thead><tbody>' + filas + '</tbody></table></div>';
  }

  function ranura(nombre, n, f) {
    return '<button type="button" class="boton ranura" data-ranura="' + nombre + '" aria-pressed="' +
      (activo === nombre) + '" aria-label="' + esc((n === 1 ? 'Primera' : 'Segunda') + ' fecha: ' + dia[f].t +
      '. Pulse para cambiarla') + '"><span class="marca" aria-hidden="true">' + n + '</span><span aria-hidden="true">' +
      '<span class="rot">' + (n === 1 ? 'Primera' : 'Segunda') + ' fecha</span><b>' + esc(dia[f].c) + '</b></span></button>';
  }

  function dibujar(enfocar) {
    const scroll = raiz.querySelector('.meses') ? raiz.querySelector('.meses').scrollLeft : m.scroll;
    let h = '<div class="controles">';
    if (!unico) h += '<div role="group" aria-label="Fechas a comparar" class="controles" style="margin:0">' +
      ranura('primera', 1, primera) + ranura('segunda', 2, segunda) + '</div>';
    h += '<div class="nav"><button type="button" class="boton" data-nav="-1" aria-label="Ver meses anteriores">&#8249;</button>' +
      '<button type="button" class="boton" data-nav="1" aria-label="Ver meses siguientes">&#8250;</button></div></div>';
    const porDefecto = unico ? 'Toque un día para ver su detalle.' : 'Toque un día con foto útil para elegir la ' + NOMBRE[activo] + ' fecha.';
    h += '<p class="aviso" aria-live="polite">' + (avisoSr ? '<span class="sr">' + esc(avisoSr) + '</span>' : '') +
      esc(aviso || porDefecto) + '</p>';
    h += '<ul class="leyenda" aria-label="Leyenda del calendario">' + data.leyenda.map((l) =>
      '<li><span class="c ' + l.e + '" aria-hidden="true"></span>' + esc(l.texto) + '</li>').join('') + '</ul>';
    h += '<div class="meses">' + data.meses.map(mesHtml).join('') + '</div>';
    raiz.innerHTML = h;

    const meses = raiz.querySelector('.meses');
    ajustar(meses);
    if (scroll !== undefined) meses.scrollLeft = scroll;
    else if (irAlMes) {  // viene de «Ver en detalle»: el mes del día elegido (o de la segunda fecha)
      const el = raiz.querySelector('[data-f="' + (unico ? elegido : segunda) + '"]');
      const mes = el && el.closest('.mes');
      if (mes) meses.scrollLeft = Math.max(0, mes.offsetLeft + mes.offsetWidth - meses.clientWidth + 2);
    } else meses.scrollLeft = 0;  // primera vez: desde el primer mes con fotos; se avanza con las flechas
    raiz.querySelectorAll('button.dia').forEach((b) => {
      b.addEventListener('click', () => elegirDia(b.dataset.f));
      b.addEventListener('keydown', (ev) => mover(ev, b.dataset.f));
      b.addEventListener('focus', () => { foco = m.foco = b.dataset.f; });
    });
    raiz.querySelectorAll('[data-ranura]').forEach((b) => b.addEventListener('click', () => {
      activo = m.activo = b.dataset.ranura;
      aviso = ''; avisoSr = '';
      foco = m.foco = activo === 'primera' ? primera : segunda;
      dibujar('[data-ranura="' + activo + '"]');
    }));
    const navs = raiz.querySelectorAll('[data-nav]');
    navs.forEach((b) => b.addEventListener('click', () => {
      meses.scrollBy({ left: Number(b.dataset.nav) * pasoMes(meses), behavior: 'smooth' });
    }));
    const bordes = () => {
      navs[0].disabled = meses.scrollLeft <= parseFloat(getComputedStyle(meses).paddingLeft) + 1;  // el ajuste deja el primer mes a 2 px
      navs[1].disabled = meses.scrollLeft + meses.clientWidth >= meses.scrollWidth - 1;
      m.scroll = meses.scrollLeft;
    };
    meses.addEventListener('scroll', bordes, { passive: true });
    bordes();
    if (enfocar) {
      const el = raiz.querySelector(enfocar);
      if (el && !el.disabled) el.focus({ preventScroll: true });
      else if (el) raiz.querySelector('[data-f="' + foco + '"]')?.focus({ preventScroll: true });
    }
  }

  function elegirDia(f) {
    if (unico) {
      elegido = f;
      foco = m.foco = f;
      avisoSr = 'Día elegido: ' + dia[f].t + '.';
      aviso = 'Detalle del ' + dia[f].c + ' debajo del calendario.';
      dibujar('[data-f="' + f + '"]');
      m.aviso = [aviso, avisoSr];
      setTriggerValue('dia', f);
      return;
    }
    const otra = activo === 'primera' ? segunda : primera;
    if (f === otra) {
      avisoSr = '';
      aviso = 'Ese día ya es la ' + (activo === 'primera' ? 'segunda' : 'primera') + ' fecha; elija otro.';
      dibujar('[data-f="' + f + '"]');
      return;
    }
    let p = activo === 'primera' ? f : primera, s = activo === 'segunda' ? f : segunda;
    if (p > s) [p, s] = [s, p];  // la primera fecha es siempre la más antigua (va a la izquierda)
    primera = p; segunda = s;
    const siguiente = activo === 'primera' ? 'segunda' : 'primera';
    avisoSr = 'Primera fecha: ' + dia[primera].t + '. Segunda fecha: ' + dia[segunda].t + '. ';
    aviso = 'Toque otro día para cambiar la ' + NOMBRE[siguiente] + ' fecha.';
    activo = m.activo = siguiente;
    foco = m.foco = f;
    dibujar('[data-f="' + f + '"]');
    m.aviso = [aviso, avisoSr];
    setTriggerValue('fechas', { primera: primera, segunda: segunda });
  }

  // Solo meses completos: el ancho de la tira es el de los meses que caben enteros (al menos uno),
  // y las flechas avanzan de a un mes.
  function pasoMes(meses) {
    const mes = meses.querySelector('.mes');
    return mes.offsetWidth + (parseFloat(getComputedStyle(meses).columnGap) || 0);
  }
  function ajustar(meses) {
    const mes = meses.querySelector('.mes');
    if (!mes || !raiz.clientWidth) return;
    const hueco = pasoMes(meses) - mes.offsetWidth;
    const estilo = getComputedStyle(meses);
    const relleno = parseFloat(estilo.paddingLeft) + parseFloat(estilo.paddingRight);
    const caben = Math.max(1, Math.min(meses.children.length,
      Math.floor((raiz.clientWidth - relleno + hueco) / (mes.offsetWidth + hueco))));
    const ancho = caben * mes.offsetWidth + (caben - 1) * hueco + relleno;
    meses.style.width = ancho + 'px';
    raiz.style.setProperty('--ancho-meses', ancho + 'px');
  }
  const observador = new ResizeObserver(() => {
    const meses = raiz.querySelector('.meses');
    if (!meses) return;
    const antes = meses.style.width;
    ajustar(meses);
    if (meses.style.width !== antes) {  // al cambiar el ancho, volver a empezar en un mes entero
      const paso = pasoMes(meses);
      meses.scrollLeft = Math.round(meses.scrollLeft / paso) * paso;
    }
  });
  observador.observe(raiz);

  function sumar(f, n) {
    const t = new Date(f + 'T12:00:00Z');
    t.setUTCDate(t.getUTCDate() + n);
    return t.toISOString().slice(0, 10);
  }

  function mover(ev, f) {
    const i = elegibles.indexOf(f);
    let destino = null;
    if (ev.key === 'ArrowRight') destino = elegibles[i + 1];
    else if (ev.key === 'ArrowLeft') destino = elegibles[i - 1];
    else if (ev.key === 'ArrowDown') { const t = sumar(f, 7); destino = elegibles.find((x) => x >= t); }
    else if (ev.key === 'ArrowUp') { const t = sumar(f, -7); destino = [...elegibles].reverse().find((x) => x <= t); }
    else if (ev.key === 'Home') destino = elegibles[0];
    else if (ev.key === 'End') destino = elegibles[elegibles.length - 1];
    else return;
    ev.preventDefault();
    if (!destino) return;
    raiz.querySelectorAll('button.dia').forEach((b) => { b.tabIndex = b.dataset.f === destino ? 0 : -1; });
    const b = raiz.querySelector('[data-f="' + destino + '"]');
    b.focus({ preventScroll: true });
    b.scrollIntoView({ block: 'nearest', inline: 'nearest' });
  }

  if (m.aviso) { [aviso, avisoSr] = m.aviso; m.aviso = null; }
  dibujar(m.enfocar);
  m.enfocar = null;
  return () => { observador.disconnect(); raiz.remove(); };
}
"""

calendario_componente = st.components.v2.component("calendario_dias", css=CALENDARIO_CSS, js=CALENDARIO_JS)


def datos_calendario(dias: pd.DataFrame, c: dict, modo: str, primera: str | None = None,
                     segunda: str | None = None, dia: str | None = None) -> dict:
    """Datos del calendario. Empieza en el primer mes; si en esta ejecución hay un «Ver en
    detalle» pendiente (st.session_state.desplazar), «ir» hace que muestre el mes del día elegido."""
    estado = dias.set_index("fecha")["estado"]
    meses = []
    for periodo in pd.period_range(dias["fecha"].min(), dias["fecha"].max(), freq="M"):
        inicio = periodo.start_time.normalize()
        lista = []
        for k in range(periodo.days_in_month):
            f = inicio + pd.Timedelta(days=k)
            lista.append({"d": f.day, "f": f.strftime("%Y-%m-%d"), "e": CLAVE_ESTADO.get(estado.get(f)),
                          "t": fecha_larga(f, dia_semana=True), "c": fecha(f, dia_semana=True)})
        meses.append({"nombre": f"{mayuscula(MESES_LARGO[periodo.month - 1])} {periodo.year}",
                      "salto": inicio.weekday(), "dias": lista})
    colores = {"si": c["si"], "si-texto": c["si_texto"], "no": c["no"], "no-suave": c["no_suave"], "tinta": c["tinta"],
               "tenue": c["tenue"], "fondo": c["fondo"], "borde": c["borde"], "radio": "0.6rem"}
    leyenda = [{"e": CLAVE_ESTADO[e], "texto": LEYENDA[e]} for e in ESTADOS]
    # El calendario del comparador solo se mueve si el pedido trae un par de fechas (destino «comparar»)
    pedido = st.session_state.get("desplazar")
    if pedido and modo == "elegir" and pedido["id"] != "comparar":
        pedido = None
    return {"id": modo, "modo": modo, "meses": meses, "leyenda": leyenda, "colores": colores,
            "primera": primera, "segunda": segunda, "dia": dia, "ir": pedido["n"] if pedido else None}



# ============================================================================
# Explorar y verificar
# ============================================================================

def grafico_por_hora(fotos_dia: pd.DataFrame, c: dict) -> go.Figure:
    tabla = pd.crosstab(fotos_dia["hora_h"], fotos_dia["estado"]).reindex(index=range(24), columns=ESTADOS_FOTO, fill_value=0)
    fig = go.Figure()
    for e in ESTADOS_FOTO:
        fig.add_bar(x=tabla.index, y=tabla[e], name=mayuscula(e), marker_color=c[CLAVE_FOTO[e]], marker_line_width=0,
                    hovertemplate=f"%{{x}}:00–%{{x}}:59 · {e}: %{{y}} fotos<extra></extra>")
    fig.update_layout(barmode="stack", bargap=0.15, height=230, margin=dict(l=36, r=8, t=8, b=30),
                      plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", showlegend=False,
                      font=dict(color=c["tinta"]), separators=", ")
    fig.update_xaxes(tickvals=list(range(0, 24, 3)), ticktext=[f"{h} h" for h in range(0, 24, 3)], showgrid=False,
                     fixedrange=True, range=[-0.6, 23.6])
    fig.update_yaxes(gridcolor=c["borde"], zeroline=False, fixedrange=True, title=None)
    return fig


def leyenda_fotos(c: dict) -> None:
    st.html('<div class="leyenda" role="list" aria-label="Leyenda: estado de cada foto">'
            + "".join(f'<span role="listitem" style="--c:{c[CLAVE_FOTO[e]]}">{mayuscula(e)}</span>' for e in ESTADOS_FOTO)
            + "</div>")


def dia_util_anterior(d: dict, f: pd.Timestamp) -> pd.Timestamp | None:
    """Día con evidencia anterior a f en la misma vista (None si f es el primero o no es útil)."""
    util = utiles(d["dias"])
    if f not in util.index:
        return None
    antes = util[(util["fecha"] < f) & util["vista"].eq(util.loc[f, "vista"])]
    return None if antes.empty else antes["fecha"].iloc[-1]


def detalle_dia(d: dict, c: dict, f: pd.Timestamp) -> None:
    """Foto del día y, debajo en celular o a la derecha en escritorio, los datos del día."""
    dia = d["dias"].set_index("fecha").loc[f]
    fotos_dia = d["fotos"][d["fotos"]["fecha"].eq(f)]
    excluidas = int(dia["fotos"] - dia["fotos_utiles"])
    st.subheader(mayuscula(fecha_larga(f, dia_semana=True)), anchor=False)
    vista = f"vista {int(dia['vista'])} de la cámara" if pd.notna(dia["vista"]) else "sin vista de la obra"
    st.html(f'<p class="bajada">{mayuscula(dia["estado"])} · {vista}</p>')
    foto, datos = st.columns([3, 2], gap="medium")
    with foto:
        if dia["estado"] == UTIL:
            momento = pd.Timestamp(dia["fecha_hora_foto"])
            mostrar_foto(dia["foto"], momento, f"Foto del día (la utilizable más cercana a las 12:00): {hora(momento)}. "
                                               "Toque la foto para ampliarla.", c, key=f"foto_{f.date()}")
        else:
            st.info("Este día no tiene foto del día: ninguna foto es utilizable.", icon="ℹ️")
    with datos:
        st.html(html_cifras([("", miles(dia["fotos"]), "", "fotos tomadas"),
                             ("si", miles(dia["fotos_utiles"]), "", "utilizables"),
                             ("no", miles(excluidas), "", "excluidas")], "tres"))
        if excluidas:
            filas = "".join(f"<tr><td>{nombre}<br><span class='tenue'>{criterio}</span></td><td class='n'>{int(dia[col])}</td></tr>"
                            for col, nombre, criterio in MOTIVOS if dia[col])
            st.html(f"<div class='envoltura'><table class='tabla'><caption>Motivos de exclusión</caption><thead><tr>"
                    f"<th>Criterio de exclusión</th><th class='n'>Fotos</th></tr></thead><tbody>{filas}</tbody></table></div>")
        else:
            st.markdown("Ninguna foto excluida." if dia["fotos"] else "La cámara no envió fotos este día.")
        idx = d["indice"][d["indice"]["fecha"].eq(f)]
        if len(idx) and pd.notna(idx.iloc[0]["indice"]):
            r = idx.iloc[0]
            st.markdown(f"**Índice de cambio visual:** {decimal(r['indice'])} % respecto del "
                        f"{fecha(r['fecha_anterior'])}" + (" — **pico** (10 % más alto de su vista)." if r["pico"] else ".")
                        + f" Registro: {r['registro']}.")
        elif len(idx):
            r = idx.iloc[0]
            motivo = ("es el primer día de su vista" if r["registro"] == "referencia"
                      else "no se pudo alinear con el día con evidencia anterior")
            st.markdown(f"**Índice de cambio visual:** sin valor; {motivo}.")
        anterior = dia_util_anterior(d, f)
        if anterior is not None:
            par = (f"{anterior:%Y-%m-%d}", f"{f:%Y-%m-%d}")
            st.button(f"Comparar con el {fecha(anterior)} (día con evidencia anterior) ↓", key="comparar_anterior",
                      on_click=ir_a_detalle, args=(par[1], par, f"Comparador con el {fecha(anterior)} y el {fecha(f)}."))
    if len(fotos_dia):
        st.markdown("**Fotos por hora**")
        leyenda_fotos(c)
        st.plotly_chart(grafico_por_hora(fotos_dia, c), width="stretch", config={"displayModeBar": False},
                        key=f"horas_{f.date()}")
        conteo = fotos_dia["estado"].value_counts()
        descripcion(f"Barras apiladas por hora (0 a 23 h) con las {len(fotos_dia)} fotos del día: "
                    + ", ".join(f"{conteo.get(e, 0)} {e}" for e in ESTADOS_FOTO)
                    + f". La primera foto es de las {fotos_dia['hora'].min()[:5]} y la última de las "
                      f"{fotos_dia['hora'].max()[:5]}.")


def dia_por_dia(d: dict, c: dict) -> None:
    dias = d["dias"]
    seccion("Día por día", "Detalle de cualquier día",
            "Elija un día en el calendario: foto del día, fotos tomadas y utilizables, motivos de exclusión e índice de "
            "cambio.", id_="detalle-dia")
    aviso_de_detalle("detalle-dia")
    validas = set(dias["fecha"].dt.strftime("%Y-%m-%d"))
    # Por defecto, el primer día con foto útil: coincide con el primer mes que muestra el calendario.
    # «Ver en detalle» lo cambia (dia_explora).
    por_defecto = utiles(dias)["fecha"].iloc[0].strftime("%Y-%m-%d")
    actual = st.session_state.get("dia_explora", por_defecto)
    if actual not in validas:
        actual = por_defecto
    resultado = calendario_componente(data=datos_calendario(dias, c, "dia", dia=actual), key="calendario_dia",
                                      on_dia_change=lambda: None)
    nuevo = getattr(resultado, "dia", None)
    if nuevo and nuevo in validas and nuevo != actual:
        st.session_state.dia_explora = nuevo
        st.rerun()
    detalle_dia(d, c, pd.Timestamp(actual))


def par_inicial(d: dict, validas: set[str]) -> tuple[str, str]:
    """Par por defecto del comparador: el del primer cambio de la historia (fotos de antes y de
    después), que cae en los primeros meses del calendario; si no sirve, los dos primeros días útiles."""
    hitos = d["hitos"]
    if len(hitos):
        h = hitos.iloc[0]
        par = (f"{h['fecha_hora_antes']:%Y-%m-%d}", f"{h['fecha_hora_despues']:%Y-%m-%d}")
        if set(par) <= validas and par[0] < par[1]:
            return par
    primeros = sorted(validas)[:2]
    return primeros[0], primeros[1]


def comparar(d: dict, c: dict) -> None:
    dias = d["dias"]
    seccion("Comparar", "Compare dos días cualquiera",
            "Dos días con foto útil; las fechas se cambian en el calendario de abajo. Dentro de una misma vista de la "
            "cámara las fotos se alinean para corregir el corrimiento diario de la cámara.", id_="comparar")
    aviso_de_detalle("comparar")
    util = utiles(dias)
    validas = set(util.index.strftime("%Y-%m-%d"))
    por_defecto = par_inicial(d, validas)
    actual = tuple(st.session_state.get("fechas_explora", por_defecto))
    if not (set(actual) <= validas and actual[0] < actual[1]):
        actual = por_defecto
    st.session_state.fechas_explora = actual
    # Primero el resultado (las dos fotos) y después el calendario para cambiar las fechas
    a, b = util.loc[pd.Timestamp(actual[0])], util.loc[pd.Timestamp(actual[1])]
    mostrar_comparacion(d, c, a, b, cambiar="cambiar-fechas")
    entre = d["hitos"][(d["hitos"]["fecha_fin"] > a["fecha"]) & (d["hitos"]["fecha_inicio"] < b["fecha"])]
    if len(entre):
        st.markdown("Hitos entre estas fechas: " + "; ".join(f"{h.numero}. {minuscula(h.titulo)}" for h in entre.itertuples()) + ".")
    st.html('<div id="cambiar-fechas" tabindex="-1" class="ancla"></div>')
    st.markdown("**Cambiar las fechas**")
    resultado = calendario_componente(data=datos_calendario(dias, c, "elegir", *actual), key="calendario_explora",
                                      on_fechas_change=lambda: None)
    nuevas = getattr(resultado, "fechas", None)
    if nuevas:
        par = tuple(sorted((str(nuevas.get("primera")), str(nuevas.get("segunda")))))
        if par != actual and set(par) <= validas and par[0] != par[1]:
            st.session_state.fechas_explora = par
            st.rerun()


def pestana_explorar(d: dict, c: dict) -> None:
    st.html('<p class="bajada" style="margin-top:0.75rem">Para verificar lo que muestra «La historia»: el detalle '
            'de cada día y un comparador libre de dos fechas. Aquí se usan los términos del '
            'procesamiento (vista de la cámara, corrimiento, criterio de exclusión).</p>')
    dia_por_dia(d, c)
    comparar(d, c)
    destino = st.session_state.pop("desplazar", None)
    if destino:
        desplazar_componente(data=destino, key="desplazar")


# ============================================================================
# Ficha técnica
# ============================================================================

def estilo_figura(fig: go.Figure, c: dict, alto: int) -> go.Figure:
    fig.update_layout(height=alto, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                      font=dict(color=c["tinta"], size=13), separators=", ", hoverlabel=dict(align="left"),
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title=None))
    fig.update_xaxes(fixedrange=True, showgrid=False, zeroline=False, linecolor=c["borde"], tickfont=dict(color=c["tenue"]))
    fig.update_yaxes(fixedrange=True, gridcolor=c["borde"], zeroline=False, tickfont=dict(color=c["tenue"]))
    return fig


def grafico_dias_mes(dias: pd.DataFrame, c: dict) -> tuple[go.Figure, pd.DataFrame]:
    tabla = pd.crosstab(dias["fecha"].dt.to_period("M"), dias["estado"]).reindex(columns=ESTADOS, fill_value=0)
    etiquetas = [f"{MESES[p.month - 1]}<br>{p.year}" if i == 0 or p.month == 1 else MESES[p.month - 1]
                 for i, p in enumerate(tabla.index)]
    fig = go.Figure()
    estilos_barra = {UTIL: dict(color=c["si"]), NO_SE_VE: dict(color=c["no_suave"], pattern=dict(shape="/", fgcolor=c["no"])),
                     SIN_FOTO: dict(color=c["no"])}
    for e in ESTADOS:
        fig.add_bar(x=etiquetas, y=tabla[e], name=LEYENDA[e], marker=dict(**estilos_barra[e], line=dict(width=1.5, color=c["fondo"])),
                    text=[str(v) if v >= 3 and e != NO_SE_VE else "" for v in tabla[e]], textposition="inside",
                    insidetextanchor="middle", textangle=0,
                    textfont=dict(color=c["si_texto"] if e == UTIL else c["tinta"] if e == NO_SE_VE else "#FFFFFF"),
                    hovertemplate=f"%{{x}}: %{{y}} días · {LEYENDA[e].lower()}<extra></extra>")
    # En los tramos rayados el número va sobre un fondo sólido pequeño para que se lea sobre las rayas
    for x, util, n in zip(etiquetas, tabla[UTIL], tabla[NO_SE_VE]):
        if n >= 3:
            fig.add_annotation(x=x, y=util + n / 2, text=str(n), showarrow=False, bgcolor=c["fondo"], borderpad=2,
                               font=dict(color=c["tinta"], size=13))
    estilo_figura(fig, c, 340)
    fig.update_layout(barmode="stack", bargap=0.3, margin=dict(l=36, r=8, t=40, b=8), legend_traceorder="normal")
    fig.update_yaxes(title=None, dtick=10)
    return fig, tabla


def grafico_motivos(dias: pd.DataFrame, c: dict) -> tuple[go.Figure, pd.Series]:
    totales = pd.Series({nombre: int(dias[col].sum()) for col, nombre, _ in MOTIVOS}).sort_values()
    fig = go.Figure(go.Bar(x=totales.values, y=totales.index, orientation="h", marker=dict(color=c["no"], line=dict(width=0)),
                           text=[miles(v) for v in totales.values], textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}: %{x} fotos<extra></extra>"))
    estilo_figura(fig, c, 300)
    fig.update_layout(margin=dict(l=8, r=48, t=8, b=8), bargap=0.35)
    fig.update_xaxes(showticklabels=False, showgrid=False)
    fig.update_yaxes(showgrid=False, automargin=True)
    return fig, totales


def grafico_indice(d: dict, c: dict) -> go.Figure:
    indice, hitos = d["indice"], d["hitos"]
    con = indice[indice["indice"].notna()]
    fig = go.Figure()
    tope = float(con["indice"].max()) * 1.22
    nivel, anterior = 0, None
    for h in hitos.itertuples():
        fig.add_vrect(x0=h.fecha_inicio + pd.Timedelta(hours=12), x1=h.fecha_fin + pd.Timedelta(hours=12),
                      fillcolor=c["banda"], line_width=0, layer="below")
        # Números de hitos cercanos en dos alturas, para que no se encimen
        nivel = 1 - nivel if anterior is not None and (h.fecha_fin - anterior).days < 6 else 0
        anterior = h.fecha_fin
        fig.add_annotation(x=h.fecha_fin, y=tope * (1 - 0.07 * nivel), text=str(h.numero), showarrow=False, yanchor="top",
                           font=dict(size=11, color=c["tinta"]))
    for pico, nombre, color in [(False, "Resto de los días", c["tenue"]), (True, "Pico (10 % más alto de su vista)", c["tinta"])]:
        g = con[con["pico"].eq(pico)]
        fig.add_bar(x=g["fecha"], y=g["indice"], name=nombre, marker=dict(color=color, opacity=0.45 if not pico else 1,
                    line=dict(width=0)), width=24 * 3600 * 1000 * 0.75,
                    customdata=np.stack([g["fecha_anterior"].dt.strftime("%d/%m"), g["registro"]], axis=-1),
                    hovertemplate="%{x|%d/%m/%Y} vs %{customdata[0]}: %{y:.1f} % · registro %{customdata[1]}<extra></extra>")
    for v, g in con.groupby("vista"):
        umbral = float(g.loc[g["pico"], "indice"].min())
        fig.add_shape(type="line", x0=g["fecha"].min() - pd.Timedelta(days=1), x1=g["fecha"].max() + pd.Timedelta(days=1),
                      y0=umbral, y1=umbral, line=dict(color=c["tinta"], width=1, dash="dot"))
    sin = indice[indice["indice"].isna() & indice["registro"].eq("sin registro")]
    if len(sin):
        fig.add_scatter(x=sin["fecha"], y=[0] * len(sin), mode="markers", name="Sin índice (no se pudo alinear)",
                        marker=dict(symbol="x-thin", size=9, line=dict(width=2, color=c["no"])),
                        hovertemplate="%{x|%d/%m/%Y}: no se pudo alinear con el día anterior<extra></extra>")
    for f in cambios_de_vista(d["vistas"]):
        x = f - pd.Timedelta(hours=12)
        fig.add_shape(type="line", x0=x, x1=x, y0=0, y1=tope, line=dict(color=c["tinta"], width=1.5, dash="dot"))
        fig.add_annotation(x=x, y=tope * 0.9, text="otra vista", showarrow=False, xanchor="left", xshift=4,
                           font=dict(size=11, color=c["tinta"]))
    estilo_figura(fig, c, 380)
    fig.update_layout(barmode="overlay", margin=dict(l=40, r=8, t=56, b=8))
    fig.update_yaxes(title=dict(text="% de la zona analizada", font=dict(size=12)), range=[0, tope])
    # Meses en español, centrados en cada mes; el año, en el primero y en enero (como en la cobertura)
    meses = pd.date_range(indice["fecha"].min().to_period("M").to_timestamp(), indice["fecha"].max(), freq="MS")
    fig.update_xaxes(tickvals=[m + pd.Timedelta(days=14) for m in meses],
                     ticktext=[f"{MESES[m.month - 1]}<br>{m.year}" if i == 0 or m.month == 1 else MESES[m.month - 1]
                               for i, m in enumerate(meses)])
    return fig


def ver_pico(d: dict) -> None:
    """Callback de los botones de picos: lleva el par (día anterior, pico) a «Explorar y verificar»."""
    elegido = st.session_state.get("pico_detalle")
    st.session_state.pico_detalle = None
    if not elegido:
        return
    f = pd.Timestamp(elegido)
    r = d["indice"][d["indice"]["fecha"].eq(f)].iloc[0]
    ir_a_detalle(elegido, (f"{r['fecha_anterior']:%Y-%m-%d}", elegido),
                 f"Pico del índice de cambio del {fecha(f)} ({decimal(r['indice'])} %), comparado con el "
                 f"{fecha(r['fecha_anterior'])}. Active «Mostrar dónde cambió» para ver las zonas detectadas.")


def indice_cambio(d: dict, c: dict) -> None:
    indice, hitos = d["indice"], d["hitos"]
    con = indice[indice["indice"].notna()]
    picos = con[con["pico"]]
    seccion("Índice de cambio visual", "Qué parte de la imagen cambia de un día con evidencia al siguiente",
            "Mide qué parte de la imagen cambió respecto del día con evidencia anterior. Sirve como alerta para revisar "
            "días concretos, no para identificar cambios por sí solo.")
    st.html('<p class="solo-celular">Para revisar con detalle se recomienda una computadora o el teléfono en horizontal; '
            'el gráfico se puede desplazar hacia los lados.</p>')
    seleccion = st.plotly_chart(grafico_indice(d, c), width="stretch", config={"displayModeBar": False}, key="indice",
                                on_select="rerun", selection_mode="points")
    puntos = (seleccion or {}).get("selection", {}).get("points", []) if hasattr(seleccion, "get") else []
    if puntos:
        f = pd.Timestamp(str(puntos[0].get("x"))[:10])
        fila = con[con["fecha"].eq(f)]
        if len(fila):
            r = fila.iloc[0]
            ir_a_detalle(f"{f:%Y-%m-%d}", (f"{r['fecha_anterior']:%Y-%m-%d}", f"{f:%Y-%m-%d}"),
                         f"Día {fecha(f)} del índice de cambio ({decimal(r['indice'])} %), comparado con el "
                         f"{fecha(r['fecha_anterior'])}.")
            st.rerun()
    opciones = {f"{r.fecha:%Y-%m-%d}": f"{fecha(r.fecha, anio=False)} · {decimal(r.indice)} %"
                for r in picos.sort_values("fecha").itertuples()}
    st.pills("Ver un pico en detalle (abre el par de fotos en «Explorar y verificar»; también puede tocar una barra)",
             list(opciones), format_func=lambda k: opciones[k], key="pico_detalle", on_change=ver_pico, args=(d,))
    st.caption(f"Bandas azules numeradas: ventana de {de_los_cambios(len(hitos))} de «La historia» (de la foto de antes "
               "a la de después). Línea punteada horizontal: umbral de pico de cada vista.")
    sin = indice[indice["indice"].isna()]
    descripcion(
        f"Barras por día con evidencia, {rango_largo(con['fecha'].min(), con['fecha'].max())}: {len(con)} días con "
        f"índice, de {decimal(con['indice'].min())} % a {decimal(con['indice'].max())} % (mediana {decimal(con['indice'].median())} %). "
        f"{len(picos)} días son pico (barras oscuras). {len(sin)} días no tienen índice: el primero de cada vista y "
        f"{int(sin['registro'].eq('sin registro').sum())} que no se pudieron alinear con su día anterior (marcados con ×). "
        f"Las bandas sombreadas son las ventanas de {de_los_cambios(len(hitos))} de «La historia».")

    with st.expander("Cómo se calcula"):
        st.markdown(
            "1. **Imagen del día:** mediana de hasta 5 fotos utilizables tomadas a menos de 60 minutos de la foto del "
            "día; borra vehículos y personas que pasan (no los que están detenidos).\n"
            "2. **Registro:** la cámara se corre unos píxeles casi a diario (hasta ~75 px y 2° en la primera vista). "
            "Cada día se alinea con el anterior por puntos característicos (ORB + RANSAC) o, si no alcanza, por "
            "intensidad (ECC); el corrimiento del 16-17 de enero coincide con el medido por `06` (< 2 px). Si ninguno "
            "es confiable, el día queda sin índice.\n"
            "3. **Diferencia de estructura:** término de contraste y estructura del SSIM, que cambia poco con la luz.\n"
            "4. **Lo que no es obra:** se excluye el 30 % de la imagen que más cambia en cualquier par de días "
            "(hojas del árbol y vegetación del primer plano, nubes) y un píxel cuenta solo si cambia al menos 2,5 "
            "veces más que lo habitual en ese punto (atenúa el tráfico de la carretera). No se usa una máscara fija "
            "del cielo porque ocultaría la grúa y la perforadora.\n"
            "5. **Índice:** % de la zona analizada que cambió. **Pico:** 10 % de días más altos de cada vista.\n\n"
            f"Script: `src/07_indice_cambio.py`. Detalle en la [nota metodológica]({NOTA_URL}).")


def descargas() -> None:
    seccion("Descargas", "Tablas de la aplicación", "Las mismas tablas que usa esta aplicación, en CSV (UTF-8).")
    archivos = [
        ("dias.csv", "Un día por fila: estado, vista, fotos, fotos útiles, foto del día y fotos excluidas por motivo."),
        ("fotos.csv", "Una fila por foto (21 644): fecha, hora y estado (útil, excluida por calidad, de noche, sin vista de la obra)."),
        ("hitos.csv", "Todos los hitos identificados: fechas, título, descripción, fotos de antes y después, confianza "
                      "(claridad) y si aparecen en «La historia» (en_historia)."),
        ("indice_cambio.csv", "Índice de cambio visual por día: día anterior comparado, registro, índice y pico."),
        ("alineacion_dia.csv", "Transformación de cada día al marco del primer día de su vista (registro de la cámara)."),
        ("vistas.csv", "Fechas de cada vista de la cámara."),
    ]
    for nombre, texto in archivos:
        ruta = DATOS / nombre
        if not ruta.exists():
            continue
        izq, der = st.columns([3, 1], vertical_alignment="center")
        izq.markdown(f"**{nombre}** · {texto}")
        der.download_button("Descargar", ruta.read_bytes(), file_name=nombre, mime="text/csv", key=f"dl_{nombre}",
                            width="stretch")


def cifras_por_vista(d: dict) -> tuple[list[tuple[str, str, str, str]], str]:
    """Una cifra por vista de la cámara (días con evidencia de los días que duró la vista) y una
    nota con el periodo total y los días que no corresponden a ninguna vista."""
    dias = d["dias"]
    cifras = []
    for v in d["vistas"].sort_values("fecha_inicio").itertuples():
        de_vista = dias[dias["vista"].eq(v.vista)]
        que = DESCRIPCION_VISTA.get(int(v.vista))
        cifras.append(("si", miles(de_vista["estado"].eq(UTIL).sum()), f"de {plural(len(de_vista), 'día')}",
                       f"con evidencia en la vista {v.vista}{f', {que}' if que else ''} "
                       f"({rango(v.fecha_inicio, v.fecha_fin)})"))
    nota = f"Periodo: {plural(len(dias), 'día')}, {rango(dias['fecha'].min(), dias['fecha'].max())}."
    sin_vista = dias[dias["vista"].isna()]
    if len(sin_vista):
        nota += (f" {mayuscula(plural(len(sin_vista), 'día'))} no {'corresponde' if len(sin_vista) == 1 else 'corresponden'} "
                 f"a ninguna vista porque la cámara no mostró la obra"
                 + (f" ({rango(sin_vista['fecha'].min(), sin_vista['fecha'].max())})."
                    if len(sin_vista) == (sin_vista['fecha'].max() - sin_vista['fecha'].min()).days + 1 else "."))
    return cifras, nota


def pestana_datos(d: dict, c: dict) -> None:
    dias, fotos = d["dias"], d["fotos"]
    utilizables = int(fotos["estado"].eq("útil").sum())
    por_vista, nota = cifras_por_vista(d)
    cifras = [("", miles(len(fotos)), "", "fotos originales"),
              ("si", miles(utilizables), "", f"utilizables ({round(100 * utilizables / len(fotos))} %)")] + por_vista
    st.html('<div style="height:0.75rem"></div>' + html_cifras(cifras, "cuatro" if len(cifras) == 4 else ""))
    st.caption(nota)

    fig, tabla = grafico_dias_mes(dias, c)
    peor = (tabla[UTIL] / tabla.sum(axis=1)).idxmin()
    seccion("Cobertura", f"{mes_largo(peor)} es el mes con menos días con evidencia",
            f"{tabla.loc[peor, UTIL]} de {tabla.loc[peor].sum()} días con foto útil de la obra.")
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, key="dias_mes")
    descripcion(
        "Barras apiladas, una por mes, con los días según su estado: con evidencia (azul), con fotos pero sin vista de "
        "la obra (rayado; incluye los días con solo fotos nocturnas) y sin foto (bermellón). "
        + "; ".join(f"{mes_largo(p)}: {f[UTIL]} con evidencia, {f[NO_SE_VE]} sin vista, {f[SIN_FOTO]} sin foto"
                    for p, f in tabla.iterrows()) + ".")

    fotos_por_mes(d, c)

    fig, totales = grafico_motivos(dias, c)
    seccion("Depuración", f"De {miles(len(fotos))} fotos, {miles(utilizables)} son utilizables",
            f"Se excluyeron {miles(totales.sum())}; la mayoría, por ser nocturnas.")
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, key="motivos")
    descripcion("Barras horizontales con las fotos excluidas por cada motivo, de mayor a menor: "
                + "; ".join(f"{k}: {miles(v)}" for k, v in totales.sort_values(ascending=False).items()) + ". "
                + " ".join(f"**{nombre}:** {criterio}" for _, nombre, criterio in MOTIVOS))

    indice_cambio(d, c)

    seccion("Método", "Cómo se hizo")
    st.markdown(
        "Las fotos son de la cámara instalada en la obra por la Contraloría General de la República (CGR), proyecto "
        "dIAra, y son de uso público. Se revisaron todas y se descartaron las de noche, las demasiado oscuras, borrosas "
        "o dañadas y las de los días en que la cámara no apuntaba a la obra. De cada día con fotos útiles se eligió una "
        "cercana al mediodía. Los hitos se identificaron a mano, comparando una foto por semana y, para precisar la "
        "fecha, una foto por día; el índice de cambio visual se calculó después, de forma automática, y se contrastó "
        "con ellos. No se usan datos externos: el sitio no informa presupuesto, plazos ni porcentaje de avance.\n\n"
        f"El procedimiento completo, con cifras y limitaciones, está en la [nota metodológica]({NOTA_URL}). "
        f"Código y datos: [repositorio]({REPO_URL}).")
    descargas()
    st.caption("Proyecto Integrador III · Visualización de datos, Lead University, 2026")


# ============================================================================

# Componente invisible que acompaña a las pestañas (escucha en el documento, antes que Streamlit):
# 1. Foco con flechas. Al cambiar de pestaña con las flechas, Streamlit vuelve a dibujar las
#    pestañas y a veces el foco cae al <body>, así que la siguiente flecha no hace nada. Si eso
#    ocurre en los segundos siguientes a una flecha (o Inicio y Fin) sobre las pestañas, devuelve el
#    foco a la pestaña seleccionada; un clic o toque en otra parte cancela la vigilancia.
# 2. Desplazamiento. Si al cambiar de pestaña la página está desplazada más abajo de las pestañas,
#    sostiene el alto de la página (el panel anterior se vacía de inmediato y el navegador saltaría)
#    y la lleva con desplazamiento suave hasta dejar las pestañas justo bajo la barra de Streamlit;
#    sin animación con prefers-reduced-motion. Solo reacciona a clics y teclas sobre las pestañas:
#    «Ver en detalle» cambia de pestaña desde Python y su desplazamiento a la sección manda.
FOCO_PESTANAS_JS = """
export default function () {
  const TECLAS = ['ArrowLeft', 'ArrowRight', 'Home', 'End'];
  const reducir = window.matchMedia('(prefers-reduced-motion: reduce)');
  let hasta = 0, iv = null, soltar = null;
  function revisar() {
    if (performance.now() > hasta) { clearInterval(iv); iv = null; return; }
    if (document.activeElement && document.activeElement !== document.body) return;
    const t = document.querySelector('[role="tablist"] > [role="tab"][aria-selected="true"]');
    if (t) t.focus({ preventScroll: true });
  }
  function subirAPestanas(tab) {
    if (soltar) return;  // ya hay un desplazamiento en curso (pointerdown y click del mismo toque)
    const main = document.querySelector('[data-testid="stMain"]');
    const lista = tab.closest('[role="tablist"]');
    const raiz = tab.closest('[data-testid="stTabs"]');
    if (!main || !lista || !raiz) return;
    const barra = document.querySelector('[data-testid="stHeader"]');
    const bajoBarra = (barra ? barra.getBoundingClientRect().bottom : 0) + 8;
    const sobra = lista.getBoundingClientRect().top - bajoBarra;
    if (sobra >= 0) return;  // las pestañas se ven: el alto mínimo del panel basta
    const destino = Math.max(0, main.scrollTop + sobra);
    // Sostiene el alto: el panel anterior se vacía al instante y el navegador saltaría hacia arriba.
    const arribaRaiz = raiz.getBoundingClientRect().top - main.getBoundingClientRect().top + main.scrollTop;
    raiz.style.minHeight = Math.ceil(main.scrollHeight - arribaRaiz) + 'px';
    let reserva = null;
    const llego = () => { if (Math.abs(main.scrollTop - destino) < 2) fin(); };
    const fin = () => {
      raiz.style.minHeight = ''; main.removeEventListener('scrollend', llego); clearTimeout(reserva); soltar = null;
    };
    soltar = fin;
    reserva = setTimeout(fin, 2500);
    // Se desplaza después de que la pestaña recibe el foco y la selección, que cortarían el desplazamiento.
    setTimeout(() => {
      if (soltar !== fin) return;
      if (reducir.matches) { main.scrollTo({ top: destino, behavior: 'auto' }); requestAnimationFrame(fin); return; }
      main.addEventListener('scrollend', llego);
      main.scrollTo({ top: destino, behavior: 'smooth' });
    }, 30);
  }
  const pestanaNueva = (e) => {
    const tab = e.target instanceof Element && e.target.closest('[role="tablist"] > [role="tab"]');
    return tab && tab.getAttribute('aria-selected') !== 'true' ? tab : null;
  };
  const alTocar = (e) => {
    hasta = 0;
    const tab = pestanaNueva(e);
    if (tab) subirAPestanas(tab);
  };
  const alTeclear = (e) => {
    if (!TECLAS.includes(e.key) || !(e.target instanceof Element) || !e.target.closest('[role="tab"]')) return;
    hasta = performance.now() + 5000;
    if (!iv) iv = setInterval(revisar, 50);
    subirAPestanas(e.target.closest('[role="tab"]'));
  };
  document.addEventListener('keydown', alTeclear, true);
  document.addEventListener('pointerdown', alTocar, true);
  document.addEventListener('click', alTocar, true);
  return () => {
    document.removeEventListener('keydown', alTeclear, true);
    document.removeEventListener('pointerdown', alTocar, true);
    document.removeEventListener('click', alTocar, true);
    clearInterval(iv);
    if (soltar) soltar();
  };
}
"""

foco_pestanas = st.components.v2.component("foco_pestanas", js=FOCO_PESTANAS_JS)


def main() -> None:
    d = cargar()
    c = COLORES[tema()]
    d = {**d, "c": c}
    estilos(c)
    # Pestañas con estado (key + on_change) y sincronizadas con la URL (?pestana=...): así
    # «Ver en detalle» puede cambiar de pestaña y un enlace abre directamente una de ellas. Solo
    # se dibuja la pestaña abierta.
    if "ir_pestana" in st.session_state:
        st.session_state.pestana = st.session_state.pop("ir_pestana")
    foco_pestanas(key="foco_pestanas")
    historia, explorar, datos = st.tabs(PESTANAS, key="pestana", on_change="rerun", bind="query-params")
    if historia.open:
        with historia:
            pestana_historia(d, c)
    if explorar.open:
        with explorar:
            pestana_explorar(d, c)
    if datos.open:
        with datos:
            pestana_datos(d, c)


main()
