# RutaSmart — Entrega final (Sprint 3 + cierre del MVP)

Esta carpeta contiene el incremento del **Sprint 3** (03/11–30/11), la review/retrospectiva, la presentación editable y el guion de exposición.

| Archivo/carpeta | Contenido |
|---|---|
| [`RutaSmart/`](RutaSmart/) | Aplicación React/FastAPI, pruebas, simulador y configuración de despliegue. |
| [`RutaSmart — Sprint 3 v2.pptx`](RutaSmart%20%E2%80%94%20Sprint%203%20v2.pptx) | Presentación final con notas del expositor. |
| [`Guion de presentación v2.md`](Guion%20de%20presentaci%C3%B3n%20v2.md) | Guion vigente + recorrido de demo. |
| [`recursos/`](recursos/) | Capturas reales del cierre (`sprint3-*.png`), capturas del Sprint 2 e ilustraciones sintéticas. |
| [`scripts/generate_deck_v2.py`](scripts/generate_deck_v2.py) | Generador de la presentación vigente (formas editables y notas). |
| [`requirements-presentation.txt`](requirements-presentation.txt) | Dependencia opcional para regenerar la PPT. |

## Alcance Sprint 3

- HU-07 / RF7: seguimiento de conductores con WebSocket.
- HU-08 / RF8: reasignación protegida ante avería.
- HU-09 / RF9: KPIs operativos y exportación CSV.
- HU-19 / RF19: simulación reproducible de rutas sintéticas.
- HU-18b / RF18: configuración CI/CD y entornos separables.

## Historias de cliente y calidad del Sprint 3

- HU-10 / RF10: aviso al cliente con ETA y enlace de seguimiento.
- HU-11 / RF11: latencia medida (p95 1,15 s con 50 conductores).
- HU-14 / RF14: datos personales enmascarados en los logs.
- HU-16 / RF16: modo guantes / una mano en la app del conductor.
- HU-20 / RF20: documentación completa del algoritmo.
- RF12 (offline) sale del compromiso. Resultado: **16/20 requerimientos completos**.

Los resultados técnicos medidos, las métricas de gestión (horas simuladas con 6 h por persona a la semana) y los límites de aceptación están en `RutaSmart/docs/11_Sprint3_Review_Retro.md`. El despliegue queda como “configuración preparada”: falta un servidor de staging con HTTPS y las credenciales de Mapbox/Twilio.

## Regenerar la PPT

Desde esta carpeta, con Python instalado:

```powershell
python -m pip install -r requirements-presentation.txt
python scripts/generate_deck_v2.py
```
