"""Generate the editable Sprint 3 presentation and its slide speaker notes."""

# ruff: noqa: E501 -- slide copy and notes are kept as complete readable prose.

import re
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "RutaSmart — Sprint 3 v2.pptx"
W, H = 13.333, 7.5

NAVY = "142539"
INK = "172B3F"
INK2 = "30465C"
ORANGE = "EB6B2D"
ORANGE_LIGHT = "FFF0E5"
TEAL = "338667"
TEAL_LIGHT = "E7F4EC"
BLUE = "4B7F9D"
BLUE_LIGHT = "E9F2F6"
RED = "C75455"
RED_LIGHT = "FBECEC"
GOLD = "D8A340"
GOLD_LIGHT = "FAF2DF"
PAPER = "F6F4EF"
WHITE = "FFFFFF"
MUTED = "65778B"
LINE = "DDE4E8"
PALE = "F1ECF8"

prs = Presentation()
prs.slide_width = Inches(W)
prs.slide_height = Inches(H)
prs.core_properties.title = "RutaSmart · Sprint 3 · entrega final del MVP"
prs.core_properties.subject = "Entrega académica Sprint 3 · P05 Logística"
prs.core_properties.author = "Equipo RutaSmart"
prs.core_properties.keywords = "RutaSmart, Sprint 3, seguimiento, reasignación, KPIs"


def rgb(value: str) -> RGBColor:
    return RGBColor.from_string(value)


def shape(slide, kind, x, y, w, h, fill=None, line=None, radius=False, transparency=0):
    item = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill:
        item.fill.solid()
        item.fill.fore_color.rgb = rgb(fill)
        item.fill.transparency = transparency
    else:
        item.fill.background()
    if line:
        item.line.color.rgb = rgb(line)
        item.line.width = Pt(0.8)
    else:
        item.line.fill.background()
    return item


def rect(slide, x, y, w, h, fill, line=None):
    return shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill, line)


def text(
    slide,
    value,
    x,
    y,
    w,
    h,
    size=14,
    color=INK,
    bold=False,
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.TOP,
    font="Aptos",
    margin=0.04,
    italic=False,
):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = Inches(margin)
    frame.margin_right = Inches(margin)
    frame.margin_top = Inches(margin)
    frame.margin_bottom = Inches(margin)
    frame.vertical_anchor = valign
    for index, line in enumerate(value.split("\n")):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = align
        paragraph.space_after = Pt(3 if "\n" in value else 0)
        run = paragraph.add_run()
        run.text = line
        run.font.name = font
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = rgb(color)
    return box


def connector(slide, x1, y1, x2, y2, color=LINE, width=1.5, dash=None):
    line = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT,
        Inches(x1),
        Inches(y1),
        Inches(x2),
        Inches(y2),
    )
    line.line.color.rgb = rgb(color)
    line.line.width = Pt(width)
    if dash:
        line.line.dash_style = dash
    return line


def dot(slide, x, y, diameter, fill, line=WHITE, width=1.2):
    item = shape(slide, MSO_SHAPE.OVAL, x, y, diameter, diameter, fill, line)
    item.line.width = Pt(width)
    return item


def pill(slide, label, x, y, w, fill=BLUE_LIGHT, fg=BLUE, h=0.30):
    rect(slide, x, y, w, h, fill)
    text(
        slide, label, x + 0.07, y + 0.01, w - 0.14, h - 0.02, 9, fg, True, valign=MSO_ANCHOR.MIDDLE
    )


def card(slide, x, y, w, h, title, body, accent=ORANGE, fill=WHITE, body_size=13):
    rect(slide, x, y, w, h, fill, LINE if fill == WHITE else None)
    rect(slide, x, y, 0.07, h, accent)
    text(slide, title, x + 0.20, y + 0.17, w - 0.38, 0.34, 16, INK, True)
    text(slide, body, x + 0.20, y + 0.60, w - 0.40, h - 0.72, body_size, MUTED)


def stat(slide, x, y, w, label, value, note, accent=ORANGE):
    rect(slide, x, y, w, 1.12, WHITE, LINE)
    text(slide, label.upper(), x + 0.16, y + 0.12, w - 0.30, 0.23, 9, MUTED, True)
    text(slide, value, x + 0.16, y + 0.39, w - 0.30, 0.38, 23, accent, True)
    text(slide, note, x + 0.16, y + 0.81, w - 0.30, 0.23, 9, MUTED)


def picture(slide, name, x, y, w=None, h=None):
    """Inserta una captura de recursos/ con borde fino."""
    path = ROOT / "recursos" / name
    kwargs = {}
    if w is not None:
        kwargs["width"] = Inches(w)
    if h is not None:
        kwargs["height"] = Inches(h)
    item = slide.shapes.add_picture(str(path), Inches(x), Inches(y), **kwargs)
    item.line.color.rgb = rgb(LINE)
    item.line.width = Pt(0.75)
    return item


def notes(slide, script: str):
    slide.notes_slide.notes_text_frame.text = script


def base_slide(eyebrow: str, title: str, subtitle: str = ""):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(PAPER)
    text(slide, eyebrow.upper(), 0.55, 0.26, 10.8, 0.24, 9, ORANGE, True)
    text(slide, title, 0.55, 0.59, 12.15, 0.55, 28, NAVY, True)
    if subtitle:
        text(slide, subtitle, 0.57, 1.18, 12.0, 0.34, 11, MUTED)
    connector(slide, 0.55, 7.02, 12.78, 7.02, LINE, 0.8)
    text(
        slide,
        "RUTASMART  ·  SPRINT 3  ·  ENTREGA FINAL 30/11/2026",
        0.57,
        7.12,
        10.2,
        0.16,
        7,
        MUTED,
        True,
    )
    text(
        slide,
        f"{len(prs.slides):02}",
        12.15,
        7.10,
        0.56,
        0.18,
        8,
        MUTED,
        True,
        align=PP_ALIGN.RIGHT,
    )
    return slide


# 01 · Cover
slide = prs.slides.add_slide(prs.slide_layouts[6])
slide.background.fill.solid()
slide.background.fill.fore_color.rgb = rgb(NAVY)
for x1, y1, x2, y2, col in [
    (8.6, 1.2, 10.1, 2.4, "338667"),
    (10.1, 2.4, 11.4, 1.8, "EB6B2D"),
    (11.4, 1.8, 12.6, 3.1, "4B7F9D"),
    (8.6, 1.2, 8.3, 3.8, "65778B"),
    (8.3, 3.8, 10.0, 4.8, "EB6B2D"),
    (10.0, 4.8, 11.6, 4.1, "338667"),
    (11.6, 4.1, 12.6, 5.3, "4B7F9D"),
]:
    connector(slide, x1, y1, x2, y2, col, 3.0)
    dot(slide, x2 - 0.09, y2 - 0.09, 0.18, col, NAVY, 1)
text(
    slide,
    "P05  ·  LOGÍSTICA  ·  GESTIÓN DE PROYECTOS TI",
    0.72,
    0.61,
    7.0,
    0.28,
    10,
    "F3C4A5",
    True,
)
dot(slide, 0.72, 1.20, 0.47, ORANGE, ORANGE)
text(
    slide,
    "R",
    0.72,
    1.21,
    0.47,
    0.40,
    20,
    WHITE,
    True,
    align=PP_ALIGN.CENTER,
    valign=MSO_ANCHOR.MIDDLE,
)
text(slide, "RUTASMART", 1.35, 1.17, 5.5, 0.48, 23, WHITE, True)
text(slide, "La operación\nse vuelve visible", 0.72, 2.08, 7.4, 1.60, 40, WHITE, True)
text(
    slide,
    "Sprint 3  ·  seguimiento  ·  averías  ·  cliente informado",
    0.76,
    4.04,
    7.0,
    0.55,
    17,
    "DDE4E8",
)
pill(slide, "H8  ·  ENTREGA FINAL DEL MVP", 0.75, 5.10, 2.75, "30465C", "FFFFFF", 0.38)
text(
    slide,
    "16 de 20 requerimientos  ·  118 de 126 SP  ·  SPI 0,95  ·  CPI 1,02",
    0.76,
    5.76,
    8.7,
    0.40,
    12,
    "F3C4A5",
    True,
)
text(
    slide,
    "Datos de demo sintéticos  ·  dedicación: 6 h por persona a la semana  ·  verificación 30/11/2026",
    0.76,
    6.83,
    9.2,
    0.22,
    9,
    "AAB8C7",
)

# 02 · Executive summary
slide = base_slide(
    "01 · resumen ejecutivo",
    "Del dato de ruta a una decisión operativa",
    "Sprint 3: seguimiento, averías, KPIs, cliente informado, latencia medida, privacidad y modo guantes.",
)
for x, label, value, note, accent in [
    (0.58, "Requerimientos MVP", "16 / 20", "de 18 comprometidos · 2 parciales", ORANGE),
    (3.72, "Pruebas backend", "82 OK", "+ 11 frontend · 1 PostgreSQL en CI", TEAL),
    (6.86, "Cobertura", "81,61 %", "líneas del backend cubiertas por pruebas", BLUE),
    (10.00, "Gestión al cierre", "SPI 0,95", "CPI 1,02 · bajo presupuesto", GOLD),
]:
    stat(slide, x, 1.83, 2.76, label, value, note, accent)
card(
    slide,
    0.58,
    3.22,
    5.92,
    2.45,
    "Producto disponible para demo",
    "• Seguimiento en vivo y latencia p95 1,15 s\n• Avería con reasignación todo o nada\n• KPIs + CSV · simulador reproducible\n• Aviso al cliente con enlace · modo guantes",
    TEAL,
    WHITE,
    13,
)
card(
    slide,
    6.72,
    3.22,
    6.00,
    2.45,
    "Lo que queda pendiente",
    "RF17 y RF18 parciales: faltan credenciales de Mapbox/Twilio y un servidor HTTPS para staging. RF12 (offline) salió por la RFC-004. Todo lo demás está en la demo.",
    GOLD,
    GOLD_LIGHT,
    14,
)
pill(slide, "PRUEBAS AUTOMATIZADAS EN VERDE", 0.60, 6.10, 2.98, TEAL_LIGHT, TEAL)
pill(slide, "DEDICACIÓN: 6 h POR PERSONA A LA SEMANA", 3.72, 6.10, 3.80, GOLD_LIGHT, "946A15")

# 03 · Continuity
slide = base_slide(
    "02 · continuidad del producto",
    "S1 planificó; S2 ejecutó; S3 observa y corrige",
    "Se mantiene el monolito modular React + FastAPI y el historial de paradas.",
)
for index, (x, label, title, body, color) in enumerate(
    [
        (
            0.65,
            "SPRINT 1",
            "Planificar",
            "Flota · pedidos · optimizador VRP\n40 pedidos sintéticos · 4 vehículos",
            ORANGE,
        ),
        (4.58, "SPRINT 2", "Ejecutar", "Asignación · check-in GPS\nFirma · foto · estado", BLUE),
        (
            8.52,
            "SPRINT 3",
            "Supervisar",
            "Posición en vivo · averías\nKPIs diarios · exportación",
            TEAL,
        ),
    ]
):
    rect(slide, x, 2.15, 3.55, 2.48, WHITE, LINE)
    pill(
        slide,
        label,
        x + 0.21,
        2.39,
        1.20,
        ORANGE_LIGHT if index == 0 else BLUE_LIGHT if index == 1 else TEAL_LIGHT,
        color,
    )
    text(slide, title, x + 0.22, 2.95, 3.0, 0.42, 22, NAVY, True)
    text(slide, body, x + 0.22, 3.54, 3.10, 0.77, 13, MUTED)
    if index < 2:
        connector(slide, x + 3.55, 3.38, x + 3.88, 3.38, ORANGE, 2.3)
        dot(slide, x + 3.78, 3.28, 0.20, ORANGE, ORANGE, 0.8)
rect(slide, 0.65, 5.05, 11.42, 0.83, NAVY)
text(slide, "Un solo flujo auditable", 0.90, 5.20, 2.55, 0.28, 14, WHITE, True)
text(
    slide,
    "plan → responsable → ubicación → parada → resultado → indicador",
    3.22,
    5.17,
    8.35,
    0.34,
    15,
    "F3C4A5",
    True,
)
text(
    slide,
    "El estado de cada parada permite distinguir una entrega ya cerrada de un pedido que todavía se puede reasignar.",
    0.68,
    6.20,
    11.5,
    0.35,
    10,
    MUTED,
    italic=True,
)

# 04 · Scope
slide = base_slide(
    "03 · alcance del Sprint 3",
    "Diez historias: 9 completas y 1 parcial",
    "Sprint 3 (03/11–30/11): 68 SP planificados. La RFC-004 (17/11) sacó RF12 y sumó RF20 → 58 SP. RF17 sigue fuera: depende de un proveedor.",
)
rows = [
    ("HU-07 · RF7", "Seguimiento en vivo", "8 SP", "Completa", TEAL),
    ("HU-08 · RF8", "Redistribuir pendientes ante avería", "13 SP", "Completa", TEAL),
    ("HU-09 · RF9", "KPIs, filtros y CSV", "5 SP", "Completa", TEAL),
    ("HU-19 · RF19", "Simulador de rutas reproducible", "5 SP", "Completa", TEAL),
    ("HU-18b · RF18", "CD + entornos separados", "3 SP", "Parcial: falta el servidor de staging", GOLD),
    ("HU-10 · RF10", "Aviso al cliente con ETA y enlace", "5 SP", "Completa", TEAL),
    ("HU-11 · RF11", "Latencia de posición ≤ 5 s", "8 SP", "Completa", TEAL),
    ("HU-14 · RF14", "Datos personales ocultos en logs", "3 SP", "Completa", TEAL),
    ("HU-16 · RF16", "App usable con guantes / una mano", "5 SP", "Completa", TEAL),
    ("HU-20 · RF20", "Documentación del algoritmo", "3 SP", "Completa · RFC-004", TEAL),
]
for index, (key, desc, points, state, accent) in enumerate(rows):
    y = 1.68 + index * 0.43
    rect(slide, 0.62, y, 12.03, 0.36, WHITE if accent == TEAL else GOLD_LIGHT, LINE)
    text(slide, key, 0.82, y + 0.06, 2.12, 0.24, 11, accent if accent == TEAL else "946A15", True)
    text(slide, desc, 3.10, y + 0.05, 4.40, 0.25, 12, INK, True)
    text(slide, points, 7.67, y + 0.05, 0.86, 0.25, 12, NAVY, True, align=PP_ALIGN.CENTER)
    text(slide, ("✓ " if accent == TEAL else "◐ ") + state, 8.75, y + 0.06, 3.75, 0.24, 11, accent if accent == TEAL else "946A15", True)
rect(slide, 0.62, 6.13, 12.03, 0.50, TEAL_LIGHT)
text(
    slide,
    "55 de 58 SP terminados  ·  9 historias completas  ·  HU-18b parcial  ·  RF12 salió con la RFC-004",
    0.82,
    6.25,
    11.6,
    0.24,
    12,
    TEAL,
    True,
)

# 05 · Architecture
slide = base_slide(
    "04 · diseño técnico",
    "La ubicación viaja con identidad y alcance de ruta",
    "API autentica al conductor; el panel de despacho recibe eventos WebSocket del mismo proceso.",
)
nodes = [
    (0.72, "PWA\nCONDUCTOR", "GPS o demo", BLUE, BLUE_LIGHT),
    (3.29, "API\nFASTAPI", "JWT + pertenencia\na la ruta", ORANGE, ORANGE_LIGHT),
    (5.88, "DATOS\nSQLALCHEMY", "Posición actual\n+ historial", TEAL, TEAL_LIGHT),
    (8.48, "WEBSOCKET\nAUTENTICADO", "Solo admin /\ndespachador", GOLD, GOLD_LIGHT),
    (11.01, "PANEL\nLEAFLET", "Mapa + estado\nobsoleto", BLUE, BLUE_LIGHT),
]
for x, title, detail, accent, fill in nodes:
    rect(slide, x, 2.47, 1.75, 1.65, fill)
    text(slide, title, x + 0.11, 2.75, 1.53, 0.55, 13, accent, True, align=PP_ALIGN.CENTER)
    text(slide, detail, x + 0.11, 3.43, 1.53, 0.48, 10, MUTED, align=PP_ALIGN.CENTER)
for x in [2.50, 5.09, 7.70, 10.30]:
    connector(slide, x, 3.28, x + 0.66, 3.28, ORANGE, 2.1)
    dot(slide, x + 0.57, 3.19, 0.17, ORANGE, ORANGE, 0.7)
card(
    slide,
    0.75,
    4.73,
    5.78,
    1.63,
    "Persistencia del Sprint 3",
    "driver_positions conserva una coordenada vigente por conductor/ruta.\nreassignment_events registra motivo, pedidos movidos y asignación.",
    TEAL,
    WHITE,
    12,
)
card(
    slide,
    6.70,
    4.73,
    5.79,
    1.63,
    "Límite explícito del diseño",
    "El hub WebSocket vive en memoria: usamos una sola instancia de la API hasta agregar un broker compartido.",
    GOLD,
    GOLD_LIGHT,
    12,
)

# 06 · Tracking panel (captura real)
slide = base_slide(
    "05 · RF7 · panel de seguimiento",
    "El despacho ve posición, conductor y antigüedad del dato",
    "Captura real de la aplicación con datos de demo sintéticos.",
)
picture(slide, "sprint3-seguimiento-real.png", 0.60, 1.70, h=4.95)
for index, (title, body, accent) in enumerate(
    [
        ("Posición por conductor", "Nombre, vehículo, ruta y hora del último dato.", TEAL),
        ("Gris si pasa de 15 s", "Despacho sabe dónde fue visto, no asume que sigue ahí.", GOLD),
        ("Latencia p95", "El panel mide cuánto tarda cada posición (meta RF11 ≤ 5 s).", BLUE),
        ("Sin recargar", "El mapa se actualiza por WebSocket.", ORANGE),
    ]
):
    y = 1.70 + index * 1.25
    rect(slide, 8.75, y, 3.95, 1.08, WHITE, LINE)
    rect(slide, 8.75, y, 0.07, 1.08, accent)
    text(slide, title, 8.95, y + 0.12, 3.6, 0.28, 13, INK, True)
    text(slide, body, 8.95, y + 0.47, 3.6, 0.52, 11, MUTED)

# 07 · position flow / limits
slide = base_slide(
    "06 · posición · ciclo de actualización",
    "La PWA publica cada 3 s mientras está activa",
    "La visualización se refresca por WebSocket; RF11 (latencia ≤ 5 s) quedó medido con 50 conductores.",
)
steps = [
    (0.82, "01", "Permiso GPS", "Ubicación HTTPS o\nlocalhost", BLUE),
    (3.27, "02", "Enviar", "PUT /position\ncada 3 s", ORANGE),
    (5.74, "03", "Validar", "JWT + ruta\nasignada", TEAL),
    (8.20, "04", "Persistir", "Última posición\n+ hora + precisión", GOLD),
    (10.66, "05", "Mostrar", "WebSocket\n+ estado obsoleto", BLUE),
]
for x, number, title, detail, accent in steps:
    dot(slide, x + 0.58, 2.07, 0.50, accent, accent)
    text(slide, number, x + 0.58, 2.18, 0.50, 0.20, 11, WHITE, True, align=PP_ALIGN.CENTER)
    text(slide, title, x, 2.90, 1.72, 0.32, 15, NAVY, True, align=PP_ALIGN.CENTER)
    text(slide, detail, x - 0.05, 3.43, 1.82, 0.58, 11, MUTED, align=PP_ALIGN.CENTER)
for x in [2.45, 4.92, 7.37, 9.83]:
    connector(slide, x, 2.32, x + 0.58, 2.32, LINE, 2.0)
rect(slide, 0.82, 4.63, 5.62, 1.25, TEAL_LIGHT)
text(slide, "MEDIDO EN EL CÓDIGO", 1.08, 4.84, 2.30, 0.22, 9, TEAL, True)
text(slide, "Intervalo cliente: 3 s · stale en UI: >15 s", 1.08, 5.22, 4.95, 0.28, 14, INK, True)
rect(slide, 6.74, 4.63, 5.63, 1.25, BLUE_LIGHT)
text(slide, "MEDIDO · RF11", 7.02, 4.84, 2.30, 0.22, 9, BLUE, True)
text(slide, "50 conductores · 500/500 · p95 1,15 s", 7.02, 5.22, 5.00, 0.28, 14, INK, True)
text(
    slide,
    "La PWA puede detener geolocalización al quedar en segundo plano o perder conectividad; se muestra el último dato con antigüedad.",
    0.85,
    6.27,
    11.2,
    0.30,
    10,
    MUTED,
    italic=True,
)

# 08 · breakdown workflow
slide = base_slide(
    "07 · RF8 · reasignación dinámica",
    "Ante una avería, la continuidad tiene reglas explícitas",
    "La propuesta se confirma solo si toda la carga pendiente cabe en rutas receptoras compatibles.",
)
blocks = [
    (0.73, "REPORTAR", "Despacho añade\ncausa de avería", ORANGE, ORANGE_LIGHT),
    (3.22, "RECALCULAR", "VRP · ventanas\n· capacidad kg/m³", BLUE, BLUE_LIGHT),
    (5.71, "VALIDAR", "¿Hay pedidos\nsin solución?", GOLD, GOLD_LIGHT),
    (8.20, "MOVER", "Renumera paradas\ny preserva evidencia", TEAL, TEAL_LIGHT),
    (10.69, "NOTIFICAR", "Conductores en la app\ny SMS a clientes", BLUE, BLUE_LIGHT),
]
for i, (x, label, body, accent, fill) in enumerate(blocks):
    rect(slide, x, 2.28, 1.92, 1.43, fill)
    text(slide, label, x + 0.12, 2.51, 1.68, 0.25, 11, accent, True, align=PP_ALIGN.CENTER)
    text(slide, body, x + 0.12, 2.98, 1.68, 0.53, 10, INK, align=PP_ALIGN.CENTER)
    if i < 4:
        connector(slide, x + 1.92, 3.01, x + 2.38, 3.01, MUTED, 1.6)
rect(slide, 3.29, 4.30, 3.82, 0.72, RED_LIGHT)
text(
    slide,
    "SI NO CABE  →  HTTP 409 · no modifica la ruta",
    3.48,
    4.52,
    3.45,
    0.24,
    10,
    RED,
    True,
    align=PP_ALIGN.CENTER,
)
rect(slide, 7.47, 4.30, 4.00, 0.72, TEAL_LIGHT)
text(
    slide,
    "SI CABE  →  transacción + evento auditable",
    7.68,
    4.52,
    3.58,
    0.24,
    10,
    TEAL,
    True,
    align=PP_ALIGN.CENTER,
)
card(
    slide,
    0.73,
    5.40,
    5.85,
    1.25,
    "La propuesta no pierde entregas cerradas",
    "Firma, foto, hora y estado entregado/fallido permanecen en su parada histórica.",
    TEAL,
    WHITE,
    11,
)
card(
    slide,
    6.79,
    5.40,
    5.82,
    1.25,
    "Auditoría y comunicación",
    "Se guarda motivo, lista de pedidos movidos y destino; los conductores afectados reciben aviso persistente.",
    ORANGE,
    WHITE,
    11,
)

# 09 · safety constraints
slide = base_slide(
    "08 · RF8 · controles de seguridad operativa",
    "Redistribuir no significa sobrescribir la operación",
    "El MVP prefiere bloquear una propuesta ambigua antes que duplicar pedidos o perder evidencia.",
)
rect(slide, 0.76, 1.83, 5.83, 3.91, WHITE, LINE)
pill(slide, "RUTA AVERIADA", 1.01, 2.06, 1.60, RED_LIGHT, RED)
text(slide, "Furgón 3456GFD", 1.02, 2.63, 3.80, 0.38, 19, NAVY, True)
for i, (label, status, color) in enumerate(
    [
        ("PED-021", "Entregado", TEAL),
        ("PED-024", "Fallido", RED),
        ("PED-027", "Pendiente", ORANGE),
        ("PED-030", "Pendiente", ORANGE),
    ]
):
    y = 3.28 + i * 0.48
    dot(slide, 1.06, y + 0.04, 0.15, color, color, 0.5)
    text(slide, label, 1.34, y, 1.46, 0.22, 11, INK, True)
    text(slide, status, 3.62, y, 1.85, 0.22, 11, color, True)
rect(slide, 6.88, 1.83, 5.68, 3.91, WHITE, LINE)
pill(slide, "RUTAS RECEPTORAS", 7.13, 2.06, 1.80, TEAL_LIGHT, TEAL)
text(slide, "Recálculo completo de carga abierta", 7.13, 2.63, 4.90, 0.38, 17, NAVY, True)
for i, (vehicle, load, col) in enumerate(
    [("5678KJH · Ana", "capacidad kg + m³", BLUE), ("9012HGF · Javier", "ventanas horarias", TEAL)]
):
    y = 3.38 + i * 0.82
    rect(slide, 7.14, y, 4.95, 0.58, BLUE_LIGHT if i == 0 else TEAL_LIGHT)
    text(slide, vehicle, 7.34, y + 0.17, 2.30, 0.22, 11, col, True)
    text(slide, load, 9.83, y + 0.17, 2.02, 0.22, 10, MUTED, align=PP_ALIGN.RIGHT)
rect(slide, 0.85, 6.10, 11.72, 0.49, NAVY)
text(
    slide,
    "Pendientes = origen de la redistribución  ·  entregadas/fallidas = historial de solo conservación",
    1.07,
    6.23,
    11.2,
    0.22,
    11,
    WHITE,
    True,
    align=PP_ALIGN.CENTER,
)

# 10 · KPI definitions
slide = base_slide(
    "09 · RF9 · métricas de servicio",
    "KPIs calculados a partir de marcas persistidas",
    "Filtros por rango de fechas y conductor · descarga CSV UTF-8 · periodos sin entregas sin tasa ficticia.",
)
metric_data = [
    (0.76, "ENTREGAS / DÍA", "Conteo de stops\ncon status delivered", ORANGE, ORANGE_LIGHT),
    (4.66, "TIEMPO MEDIO", "Minutos entre\ncheck-in y cierre", BLUE, BLUE_LIGHT),
    (8.57, "TASA DE ÉXITO", "Entregadas ÷\n(entregadas + fallidas)", TEAL, TEAL_LIGHT),
]
for x, title, definition, accent, fill in metric_data:
    rect(slide, x, 2.05, 3.44, 2.25, fill)
    dot(slide, x + 0.24, 2.34, 0.24, accent, accent)
    text(slide, title, x + 0.65, 2.33, 2.50, 0.27, 12, accent, True)
    text(slide, definition, x + 0.26, 2.97, 2.92, 0.65, 15, INK, True)
    text(slide, "Granularidad diaria", x + 0.26, 3.78, 2.90, 0.20, 10, MUTED)
card(
    slide,
    0.77,
    4.78,
    5.64,
    1.57,
    "Filtros",
    "Fechas de inicio y fin\nConductor opcional\nHasta 366 días por consulta",
    BLUE,
    WHITE,
    12,
)
card(
    slide,
    6.68,
    4.78,
    5.67,
    1.57,
    "Calidad del indicador",
    "Las paradas abiertas no se incluyen en el total. Sin cierres, el promedio y la tasa aparecen como —; el CSV conserva el rango diario.",
    TEAL,
    WHITE,
    12,
)

# 11 · KPI mockup
slide = base_slide(
    "10 · lectura del informe diario",
    "Dos entregas confirmadas de tres intentos",
    "Ejemplo del test de la API con paradas sintéticas · 10 de noviembre de 2026.",
)
rect(slide, 0.72, 1.78, 11.92, 4.90, WHITE, LINE)
text(slide, "Indicadores de entrega", 1.02, 2.02, 4.8, 0.37, 20, NAVY, True)
pill(slide, "DESDE 10/11", 7.20, 2.06, 1.56, BLUE_LIGHT, BLUE)
pill(slide, "HASTA 10/11", 8.91, 2.06, 1.62, BLUE_LIGHT, BLUE)
pill(slide, "TODOS", 10.68, 2.06, 1.15, TEAL_LIGHT, TEAL)
for x, title, val, accent in [
    (1.02, "CONFIRMADAS", "2", TEAL),
    (3.78, "FALLIDAS", "1", RED),
    (6.54, "SERVICIO MEDIO", "20 min", BLUE),
    (9.30, "ÉXITO", "66,7 %", ORANGE),
]:
    rect(slide, x, 2.77, 2.48, 0.98, "FAFBFC", LINE)
    text(slide, title, x + 0.14, 2.92, 2.18, 0.19, 8, MUTED, True)
    text(slide, val, x + 0.14, 3.22, 2.18, 0.32, 18, accent, True)
card(slide, 1.02, 4.15, 5.26, 1.80, "¿Cuánto duró la atención?",
     "Las tres paradas duraron 10, 20 y 30 minutos. El promedio es 20 minutos por parada cerrada.", BLUE)
card(slide, 6.54, 4.15, 5.26, 1.80, "¿Cuántas tuvieron éxito?",
     "Dos entregadas y una fallida: 2 ÷ 3 = 66,7 %. El archivo CSV conserva el resultado del día.", TEAL)

# 12 · synthetic simulation results
slide = base_slide(
    "11 · RF19 · simulación reproducible",
    "40 pedidos: 65,7 % menos distancia en la simulación",
    "Ejecución medida: seed 20261128 · 4 vehículos · 40/40 asignados · no representa kilómetros reales.",
)
stat(slide, 0.76, 1.87, 2.78, "Secuencia base", "881,94 km", "orden de alta / capacidad", MUTED)
stat(slide, 3.78, 1.87, 2.78, "Optimizador VRP", "302,66 km", "CVRPTW · OR-Tools", ORANGE)
stat(slide, 6.80, 1.87, 2.78, "Ahorro simulado", "65,7 %", "comparación sintética", TEAL)
stat(slide, 9.82, 1.87, 2.78, "Tiempo", "3,03 s", "100 pedidos: 3,08 s", BLUE)
text(slide, "DISTANCIA TOTAL DE LA MUESTRA", 0.92, 3.45, 4.5, 0.24, 10, MUTED, True)
text(slide, "Base secuencial", 0.92, 4.09, 2.20, 0.25, 12, INK, True)
rect(slide, 3.16, 4.07, 8.68, 0.39, "DDE4E8")
rect(slide, 3.16, 4.07, 8.68, 0.39, MUTED)
text(slide, "881,94 km", 11.96, 4.09, 0.73, 0.23, 10, INK, True, align=PP_ALIGN.RIGHT)
text(slide, "OR-Tools", 0.92, 4.90, 2.20, 0.25, 12, INK, True)
rect(slide, 3.16, 4.88, 8.68, 0.39, "DDE4E8")
rect(slide, 3.16, 4.88, 2.98, 0.39, ORANGE)
text(slide, "302,66 km", 11.96, 4.90, 0.73, 0.23, 10, INK, True, align=PP_ALIGN.RIGHT)
rect(slide, 0.90, 5.77, 11.55, 0.63, GOLD_LIGHT)
text(
    slide,
    "Con 100 pedidos: 81,0 % menos km en 3,08 s  →  RF3 (menos de 30 s) cumplido. Datos sintéticos: no es ahorro real de combustible.",
    1.11,
    5.95,
    11.1,
    0.24,
    11,
    "946A15",
    True,
    align=PP_ALIGN.CENTER,
)

# 13 · quality evidence
slide = base_slide(
    "12 · calidad · verificación local",
    "82 pruebas de backend y 11 de frontend en verde",
    "Verificación del 30/11 · Python 3.12 · Node 22 · lint, formato y build de producción correctos.",
)
for x, label, value, detail, accent, fill in [
    (
        0.78,
        "BACKEND",
        "82 passed",
        "pytest · 1 prueba PostgreSQL\nque corre en CI",
        TEAL,
        TEAL_LIGHT,
    ),
    (
        3.83,
        "FRONTEND",
        "11 passed",
        "Vitest · utilidades\ny cálculo de latencia p95",
        BLUE,
        BLUE_LIGHT,
    ),
    (
        6.88,
        "COBERTURA",
        "81,61 %",
        "pytest-cov · backend\nlíneas cubiertas por pruebas",
        ORANGE,
        ORANGE_LIGHT,
    ),
    (9.93, "ESTÁTICO", "OK", "Ruff · ESLint · Vite build\nCompose config OK", TEAL, TEAL_LIGHT),
]:
    rect(slide, x, 2.06, 2.62, 2.03, fill)
    text(slide, label, x + 0.18, 2.31, 2.27, 0.22, 9, accent, True)
    text(slide, value, x + 0.18, 2.79, 2.27, 0.40, 22, NAVY, True)
    text(slide, detail, x + 0.18, 3.39, 2.27, 0.48, 10, MUTED)
card(
    slide,
    0.80,
    4.62,
    5.65,
    1.83,
    "Qué protegen las pruebas nuevas",
    "Identidad en posición · avería todo o nada\nKPIs y CSV · WebSocket con hora de envío\nAviso al cliente sin datos personales\nLogs sin teléfono, correo ni RUT",
    TEAL,
    WHITE,
    11,
)
card(
    slide,
    6.73,
    4.62,
    5.72,
    1.83,
    "Defecto encontrado y corregido",
    "El proxy de desarrollo no reenviaba el WebSocket:\nel mapa se actualizaba cada 10 s.\nSe activó ws: true y quedó en ~20 ms.\nPendiente: prueba E2E en móviles reales.",
    GOLD,
    GOLD_LIGHT,
    11,
)

# 14 · deployment/CI
slide = base_slide(
    "13 · RF18 · DevOps listo para probar",
    "CI vive en la raíz; despliegue manual con entornos separados",
    "Configuración validada con docker compose config; el siguiente paso es conectarla a un servidor de prueba.",
)
lane = [
    (0.85, "PUSH / PR", "main · develop", BLUE, BLUE_LIGHT),
    (3.33, "CI", "Ruff · pytest\nPostgres · ESLint", ORANGE, ORANGE_LIGHT),
    (5.81, "BUILD", "Vite · Compose\nconfig check", TEAL, TEAL_LIGHT),
    (8.29, "STAGING", "workflow dispatch\nSSH host key", GOLD, GOLD_LIGHT),
    (10.77, "PROD", "Environment\nprotegido", BLUE, BLUE_LIGHT),
]
for i, (x, title, detail, color, fill) in enumerate(lane):
    rect(slide, x, 2.36, 1.84, 1.31, fill)
    text(slide, title, x + 0.10, 2.61, 1.64, 0.23, 11, color, True, align=PP_ALIGN.CENTER)
    text(slide, detail, x + 0.10, 3.02, 1.64, 0.42, 9, MUTED, align=PP_ALIGN.CENTER)
    if i < len(lane) - 1:
        connector(slide, x + 1.85, 3.02, x + 2.34, 3.02, MUTED, 1.7)
card(
    slide,
    0.85,
    4.40,
    5.65,
    1.82,
    "Separación por configuración",
    "`.env.staging` y `.env.production` distintos\nPuertos de loopback por defecto en remoto\nDB / API sin publicación externa",
    TEAL,
    WHITE,
    11,
)
card(
    slide,
    6.73,
    4.40,
    5.74,
    1.82,
    "Qué falta para publicar",
    "Un servidor con HTTPS y sus datos de acceso (host, usuario, clave SSH) en GitHub. Con eso, el workflow publica y se puede probar la vuelta atrás.",
    GOLD,
    GOLD_LIGHT,
    11,
)

# 15 · cierre del MVP (RFC-004)
slide = base_slide(
    "14 · sprint 3 · cliente, latencia, privacidad y UX",
    "Cinco historias que completan el MVP: 16 de 20 requerimientos",
    "Parte del mismo Sprint 3. La RFC-004 (17/11) sacó RF12 por tamaño y riesgo y sumó RF20.",
)
rows = [
    ("HU-10 · RF10", "Aviso al cliente con ETA y enlace", "5 SP", "Completo · SMS en modo demo", TEAL),
    ("HU-11 · RF11", "Latencia de posición ≤ 5 s", "8 SP", "Completo · p95 1,15 s con 50", TEAL),
    ("HU-14 · RF14", "Datos personales ocultos en logs", "3 SP", "Completo", TEAL),
    ("HU-16 · RF16", "App usable con guantes / una mano", "5 SP", "Completo · modo guantes", TEAL),
    ("HU-20 · RF20", "Documentación del algoritmo", "3 SP", "Completo · v2.0", TEAL),
    ("HU-12 · RF12", "Modo sin conexión con sincronización", "13 SP", "Fuera del compromiso (RFC-004)", RED),
]
for index, (key, desc, points, state, accent) in enumerate(rows):
    y = 1.72 + index * 0.66
    rect(slide, 0.62, y, 12.03, 0.54, WHITE if accent == TEAL else RED_LIGHT, LINE)
    text(slide, key, 0.82, y + 0.13, 2.12, 0.25, 12, accent, True)
    text(slide, desc, 3.10, y + 0.12, 4.40, 0.27, 13, INK, True)
    text(slide, points, 7.67, y + 0.12, 0.86, 0.25, 13, NAVY, True, align=PP_ALIGN.CENTER)
    text(slide, state, 8.75, y + 0.13, 3.75, 0.24, 11, MUTED)
for x, label, value, accent in [
    (0.62, "SP DE ESTAS HISTORIAS", "24", TEAL),
    (3.70, "SP TERMINADOS / COMPROMISO", "118 / 126", ORANGE),
    (6.78, "REQUERIMIENTOS COMPLETOS", "16 / 20", NAVY),
    (9.86, "PARCIALES · FUERA", "2 · 2", MUTED),
]:
    rect(slide, x, 5.82, 2.79, 0.84, WHITE, LINE)
    text(slide, label, x + 0.14, 5.90, 2.55, 0.20, 8, MUTED, True)
    text(slide, value, x + 0.14, 6.13, 2.55, 0.40, 20, accent, True)

# 16 · historias del cierre en la app
slide = base_slide(
    "15 · RF10 · RF11 · RF14 · RF16",
    "El cliente sabe cuándo llega; el conductor opera con una mano",
    "Capturas reales en un teléfono, con datos de demo sintéticos.",
)
picture(slide, "sprint3-rastreo-cliente.png", 0.62, 1.66, h=4.75)
picture(slide, "sprint3-conductor-modo-guantes.png", 3.38, 1.66, h=4.75)
text(slide, "Cliente · enlace del SMS", 0.62, 6.48, 2.6, 0.22, 10, MUTED, True, align=PP_ALIGN.CENTER)
text(slide, "Conductor · modo guantes", 3.38, 6.48, 2.6, 0.22, 10, MUTED, True, align=PP_ALIGN.CENTER)
for index, (title, body, accent, fill) in enumerate(
    [
        ("RF10 · Aviso al cliente", "Al asignar la ruta, SMS con la llegada estimada (± 15 min) y un enlace. La página muestra estado, entregas antes de la suya y el repartidor en el mapa. Tras una avería llega la nueva hora.", TEAL, WHITE),
        ("RF11 · Latencia medida", "50 conductores simulados × 10 rondas: 500 de 500 posiciones recibidas, p95 = 1,15 s, máximo 1,31 s. Meta ≤ 5 s.", BLUE, BLUE_LIGHT),
        ("RF14 · Privacidad", "Los logs enmascaran teléfono, correo y RUT. El enlace del cliente no muestra nombre ni dirección exacta.", GOLD, GOLD_LIGHT),
        ("RF16 · Guantes y una mano", "Botones de 60 px o más y una barra inferior con la acción principal al alcance del pulgar.", ORANGE, ORANGE_LIGHT),
    ]
):
    y = 1.66 + index * 1.22
    rect(slide, 6.35, y, 6.35, 1.08, fill, LINE if fill == WHITE else None)
    rect(slide, 6.35, y, 0.07, 1.08, accent)
    text(slide, title, 6.55, y + 0.09, 5.9, 0.26, 13, INK, True)
    text(slide, body, 6.55, y + 0.40, 5.98, 0.66, 10, MUTED)

# 17 · cronograma
slide = base_slide(
    "16 · cronograma del Sprint 3",
    "Sprint 3: del 3 al 30 de noviembre",
    "68 SP planificados · la RFC-004 (17/11) ajusta el alcance a 58 SP · H8 entrega el 30/11.",
)
connector(slide, 1.05, 2.54, 12.08, 2.54, LINE, 3)
for x, date_label, label, color in [
    (1.12, "03 NOV", "Planning S3", BLUE),
    (3.85, "09 NOV", "H5 checkpoint", GOLD),
    (6.55, "16 NOV", "H6 revisión de avance", ORANGE),
    (9.05, "17 NOV", "RFC-004", RED),
    (11.50, "30 NOV", "H8 entrega", TEAL),
]:
    dot(slide, x, 2.37, 0.34, color, color)
    text(slide, date_label, x - 0.28, 2.91, 1.34, 0.22, 10, color, True, align=PP_ALIGN.CENTER)
    text(slide, label, x - 0.66, 3.26, 2.15, 0.28, 12, NAVY, True, align=PP_ALIGN.CENTER)
rect(slide, 0.85, 4.08, 5.70, 1.47, WHITE, LINE)
text(slide, "PLAN DEL SPRINT 3 · 68 SP", 1.09, 4.29, 4.6, 0.21, 9, MUTED, True)
text(slide, "Operación: HU-07, 08, 09, 19 y 18b (34 SP)", 1.09, 4.72, 5.2, 0.25, 12, INK, True)
text(slide, "Cliente y calidad: HU-10, 11, 12, 14 y 16 (34 SP)", 1.09, 5.08, 5.2, 0.23, 12, ORANGE, True)
rect(slide, 6.77, 4.08, 5.69, 1.47, RED_LIGHT)
text(slide, "RFC-004 · APROBADA EL 17/11", 7.02, 4.29, 4.8, 0.21, 9, RED, True)
text(slide, "RF12 sale (13 SP) y RF20 entra (3 SP) → 58 SP.", 7.02, 4.68, 5.3, 0.26, 12, INK, True)
text(slide, "Compromiso: 18 requerimientos · 126 SP · misma fecha y BAC.", 7.02, 5.04, 5.2, 0.26, 12, INK, True)
text(
    slide,
    "Hitos H1–H8: 8 de 8 cumplidos  ·  4 RFC evaluadas y aprobadas en el proyecto (RFC-001 a RFC-004).",
    0.89,
    6.10,
    11.0,
    0.28,
    11,
    MUTED,
    True,
)

# 18 · EVM al cierre
slide = base_slide(
    "17 · costos, plazo y métricas ágiles · cierre 30/11",
    "Al cierre: SPI 0,95 · CPI 1,02, dentro del presupuesto",
    "Compromiso RFC-004 (126 SP) · BAC $5.550.000 CLP · dedicación: 6 h por persona a la semana · $15.000 CLP/h.",
)
text(slide, "VALOR GANADO AL 30/11", 0.80, 1.66, 5.6, 0.22, 9, MUTED, True)
stat(slide, 0.78, 1.92, 2.78, "PV · planificado", "$5.550.000", "100 % del plan al cierre", BLUE)
stat(slide, 3.73, 1.92, 2.78, "EV · ganado", "$5.268.095", "94,9 % de avance (118/126 SP)", ORANGE)
stat(slide, 0.78, 3.17, 2.78, "AC · costo real", "$5.160.000", "344 h × $15.000", MUTED)
stat(slide, 3.73, 3.17, 2.78, "EAC · costo final previsto", "$5.436.120", "VAC +$113.880 bajo el BAC", TEAL)
for x, label, value, note, color, fill in [
    (0.78, "SPI · PLAZO", "0,95", "95 % del valor planificado", "946A15", GOLD_LIGHT),
    (3.73, "CPI · COSTO", "1,02", "Bajo el presupuesto", TEAL, TEAL_LIGHT),
]:
    rect(slide, x, 4.42, 2.78, 1.22, fill)
    text(slide, label, x + 0.16, 4.52, 2.45, 0.22, 9, color, True)
    text(slide, value, x + 0.16, 4.74, 1.30, 0.55, 30, NAVY, True)
    text(slide, note, x + 0.16, 5.30, 2.45, 0.24, 10, MUTED)

rect(slide, 6.80, 1.66, 5.70, 3.98, WHITE, LINE)
text(slide, "BURNUP DEL PROYECTO · SP TERMINADOS", 7.02, 1.80, 5.2, 0.22, 9, MUTED, True)
burnup = [("Sprint 1", 34), ("Sprint 2", 63), ("Sprint 3", 118)]
base_y, max_h, scope = 4.30, 1.95, 136
scope_y = base_y - 126 / scope * max_h
connector(slide, 7.02, scope_y, 12.30, scope_y, RED, 1.2)
text(slide, "Compromiso 126 SP (antes 136)", 9.55, scope_y - 0.27, 2.75, 0.22, 8, RED, True, align=PP_ALIGN.RIGHT)
for i, (label, value) in enumerate(burnup):
    bx = 7.55 + i * 1.65
    bh = value / scope * max_h
    rect(slide, bx, base_y - bh, 0.80, bh, ORANGE if label == "Sprint 3" else BLUE)
    text(slide, str(value), bx, base_y - bh + 0.06, 0.80, 0.24, 11, WHITE, True, align=PP_ALIGN.CENTER)
    text(slide, label, bx - 0.12, base_y + 0.05, 1.04, 0.20, 9, MUTED, True, align=PP_ALIGN.CENTER)
connector(slide, 7.02, base_y, 12.30, base_y, LINE, 1)
text(slide, "Burndown S3: 68 → 53 (09/11) → 37 (16/11) → 27 tras la RFC-004 → 3 (30/11)", 7.02, 4.62, 5.3, 0.22, 9, MUTED)
connector(slide, 7.02, 4.93, 12.30, 4.93, LINE, 0.8)
text(slide, "VELOCITY", 7.02, 5.02, 1.3, 0.20, 9, MUTED, True)
text(slide, "S1 34 · S2 29 · S3 55 (4 semanas)", 7.02, 5.25, 3.4, 0.25, 12, INK, True)
text(slide, "HITOS H1–H8", 10.45, 5.02, 1.9, 0.20, 9, MUTED, True)
text(slide, "8/8 · 100 %", 10.45, 5.25, 1.9, 0.25, 12, TEAL, True)

rect(slide, 0.78, 5.86, 11.72, 0.58, NAVY)
text(
    slide,
    "En H6 (16/11) ya era SPI 0,95 · CPI 1,02. El atraso son 8 SP que dependen de terceros: RF17 (cuentas de proveedor) y el servidor de RF18.",
    1.00,
    6.02,
    11.3,
    0.24,
    11,
    WHITE,
    True,
    align=PP_ALIGN.CENTER,
)
text(
    slide,
    "Fórmulas: avance = 20 % gestión + SP terminados ÷ compromiso × 80 %  ·  SPI = EV ÷ PV  ·  CPI = EV ÷ AC  ·  EAC = BAC ÷ CPI",
    0.80,
    6.58,
    11.7,
    0.22,
    8,
    MUTED,
    italic=True,
)

# 19 · risks & retro
slide = base_slide(
    "18 · retrospectiva y riesgos al cierre",
    "Lo que aprendimos: medir convierte una promesa en un dato",
    "Riesgos al 30/11 y acciones si el proyecto continúa.",
)
card(slide, 0.78, 1.91, 3.73, 2.24, "R05 · latencia · mitigado", "Medida con 50 conductores: p95 1,15 s. Falta repetir en un servidor y con red móvil.", TEAL, TEAL_LIGHT, 12)
card(slide, 4.79, 1.91, 3.73, 2.24, "R11 · staging · abierto", "La configuración está lista; falta un servidor con HTTPS para publicar y probar la vuelta atrás.", ORANGE, ORANGE_LIGHT, 12)
card(slide, 8.79, 1.91, 3.73, 2.24, "RF12 · offline · aceptado", "Salió por la RFC-004: sin señal, el conductor no puede cerrar paradas hasta recuperarla.", GOLD, GOLD_LIGHT, 12)
text(slide, "RETRO · QUÉ HARÍAMOS DISTINTO", 0.87, 4.49, 4.60, 0.23, 10, ORANGE, True)
for index, (n, action) in enumerate(
    [
        ("01", "Pedir las credenciales de proveedores (Mapbox, Twilio) en la primera semana."),
        ("02", "Registrar las horas cada semana en vez de estimarlas con la dedicación planificada."),
        ("03", "Agregar una prueba de punta a punta en el navegador: habría detectado antes el fallo del WebSocket."),
    ]
):
    y = 4.93 + index * 0.52
    dot(slide, 0.90, y, 0.29, ORANGE, ORANGE)
    text(slide, n, 0.90, y + 0.05, 0.29, 0.17, 8, WHITE, True, align=PP_ALIGN.CENTER)
    text(slide, action, 1.37, y + 0.02, 10.65, 0.26, 12, INK, True)

# 20 · demo
slide = base_slide(
    "19 · demo · cierre del MVP",
    "Tres minutos: posición → avería → cliente → KPI",
    "El caso inicial, ahora en la aplicación: del conductor al resultado del día.",
)
for index, (x, number, title, detail, accent) in enumerate(
    [
        (0.62, "01", "Ubicación", "El conductor comparte\nsu posición", BLUE),
        (3.71, "02", "Avería", "Despacho reasigna\nlos pedidos pendientes", ORANGE),
        (6.80, "03", "Cliente", "El cliente recibe\nsu nueva hora", TEAL),
        (9.89, "04", "Resultado", "Indicadores del día\ny exportación CSV", GOLD),
    ]
):
    rect(slide, x, 2.12, 2.82, 2.45, WHITE, LINE)
    dot(slide, x + 0.24, 2.39, 0.44, accent, accent)
    text(slide, number, x + 0.24, 2.50, 0.44, 0.19, 10, WHITE, True, align=PP_ALIGN.CENTER)
    text(slide, title, x + 0.25, 3.07, 2.40, 0.32, 17, NAVY, True)
    text(slide, detail, x + 0.25, 3.63, 2.45, 0.55, 12, MUTED)
    if index < 3:
        connector(slide, x + 2.85, 3.32, x + 3.07, 3.32, LINE, 2)
rect(slide, 0.63, 5.06, 12.07, 0.90, NAVY)
text(slide, "SI EL PROYECTO CONTINÚA", 0.88, 5.25, 2.6, 0.22, 9, "F3C4A5", True)
text(
    slide,
    "Offline (RF12) · servidor HTTPS + vuelta atrás · Mapbox y Twilio reales · 200 rutas (RF13)",
    3.40,
    5.22,
    9.1,
    0.34,
    12,
    WHITE,
    True,
)
text(
    slide,
    "Ubicaciones, pedidos y clientes de la demo son sintéticos. Los SMS se muestran en modo demo.",
    0.69,
    6.31,
    11.0,
    0.30,
    10,
    MUTED,
    italic=True,
)

guide = (ROOT / "Guion de presentación v2.md").read_text(encoding="utf-8")
sections = re.findall(r'^### (\d+)\. (.+?)\n\n> “(.+?)”$', guide, re.MULTILINE)
assert [int(i) for i, _, _ in sections] == list(range(1, len(prs.slides) + 1))
blocks = re.split(r"^### \d+\. ", guide.split("## Demo · indicaciones")[0], flags=re.MULTILINE)[1:]
for slide, (_, title, speech), block in zip(prs.slides, sections, blocks, strict=True):
    concepts = [
        "• " + re.sub(r"\*\*|`", "", line[2:]).strip()
        for line in block.splitlines()
        if line.startswith("- **")
    ]
    extra = "\n\nCONCEPTOS\n" + "\n".join(concepts) if concepts else ""
    notes(slide, f"{title}\n\n{speech}{extra}")
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
prs.save(OUTPUT)
print(f"Presentación creada: {OUTPUT} ({len(prs.slides)} diapositivas con notas)")
