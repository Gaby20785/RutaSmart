# Trazabilidad de requerimientos y Definition of Done — cierre del MVP

> Estado al 30/11/2026, tras la RFC-004. “Completo” = código + pruebas automatizadas + evidencia. Staging no está disponible (RF18 parcial), así que la aceptación se hace sobre el entorno local de demo.

## 1. Estado de los 20 requerimientos

| # | Requerimiento | Sprint | Estado | Evidencia principal |
|---|---|---|---|---|
| RF1 | Alta de flota, conductores y vehículos | S1 | ✅ Completo | `test_fleet.py` |
| RF2 | Carga de pedidos con ventana y peso/volumen | S1 | ✅ Completo | `test_orders.py` (formulario y CSV) |
| RF3 | Optimización automática (VRP) | S1 | ✅ Completo | `test_optimizer.py`; 100 pedidos en 3,08 s (< 30 s) |
| RF4 | Asignación con notificación | S2 | ✅ Completo | `test_routes_api.py`; aviso en app + SMS demo |
| RF5 | App del repartidor con mapa y check-in | S2 | ✅ Completo | `test_routes_api.py`; `/mis-rutas` |
| RF6 | Evidencia: firma, foto y observaciones | S2 | ✅ Completo | `test_routes_api.py` (validación de imágenes) |
| RF7 | Seguimiento en vivo | S3 | ✅ Completo | `test_sprint3_api.py`, `test_mvp_cierre.py` (WebSocket) |
| RF8 | Reasignación ante avería | S3 | ✅ Completo | `test_sprint3_api.py` (todo o nada, historial) |
| RF9 | KPIs: entregas/día, tiempo medio, éxito | S3 | ✅ Completo | `test_sprint3_api.py` (fórmulas y CSV) |
| RF10 | Aviso al cliente con ETA y enlace | S3 | ✅ Completo (SMS en modo demo) | `test_mvp_cierre.py`; `/rastreo/{token}` |
| RF11 | Latencia de posición ≤ 5 s | S3 | ✅ Completo | `app/latency_check.py`: 50 conductores, p95 1,15 s |
| RF12 | Offline con sincronización | — | ❌ Fuera (RFC-004) | Riesgo aceptado |
| RF13 | 200 rutas simultáneas | — | ❌ Fuera (RFC-003) | — |
| RF14 | Anonimización de datos en logs | S3 | ✅ Completo | `app/services/privacy.py`; `test_mvp_cierre.py` |
| RF15 | Autenticación por rol | S1 | ✅ Completo | `test_auth.py`; WebSocket solo para despacho |
| RF16 | UI para guantes / una mano | S3 | ✅ Completo | Modo guantes + barra inferior; captura en `recursos/` |
| RF17 | Integración Mapbox y SMS | S2 | 🟡 Parcial | Código listo; sin credenciales funciona en modo demo |
| RF18 | CI/CD y entornos dev/stg/prod | S1 + S3 | 🟡 Parcial | CI y configuración listos; sin servidor de staging |
| RF19 | Tests + simulación sintética | S3 | ✅ Completo | `test_simulate.py`; `app/simulate.py` |
| RF20 | Documentación del algoritmo | S3 | ✅ Completo | `docs/algoritmo_optimizacion.md` v2.0 |

**Total: 16 completos · 2 parciales · 2 fuera del compromiso.** Mínimo para aprobar: 16.

## 2. Criterios de aceptación de las historias del cierre

| Historia | Criterio | Implementación | Prueba |
|---|---|---|---|
| HU-10 / RF10 | Al asignar la ruta, el cliente recibe la hora estimada y un enlace. | `services/customer_notify.py`: SMS por parada pendiente con ventana ETA ± 15 min y `/rastreo/{token}`; se registra en `customer_notifications` con el teléfono enmascarado. | `test_assigned_route_notifies_customers_with_eta_and_tracking_link` |
| HU-10 / RF10 | El enlace muestra el estado sin exponer datos personales. | `GET /api/public/tracking/{token}`: token aleatorio de 22 caracteres; sin nombre, teléfono ni dirección; destino redondeado (~100 m). | `test_public_tracking_shows_eta_and_position_without_personal_data`, `test_public_tracking_rejects_unknown_tokens` |
| HU-10 / RF10 | Si cambia la hora (avería), el cliente lo sabe. | La reasignación envía “nueva hora estimada” a los pedidos movidos. | `test_breakdown_sends_new_eta_to_customers_of_moved_orders` |
| HU-11 / RF11 | La posición llega al panel en ≤ 5 s (p95) con 50 conductores. | `client_sent_at` en cada posición; KPI “Latencia p95” en `/seguimiento`; `python -m app.latency_check --drivers 50`. | `test_position_reaches_dispatch_websocket_with_send_timestamp`, `test_percentile_and_summary_apply_five_second_limit`; medición en `evidencia_latencia_rf11.json` |
| HU-14 / RF14 | Ningún log contiene teléfono, correo o RUT del cliente en claro. | `PersonalDataFilter` instalado en los loggers de la app y de uvicorn; máscaras en los avisos. | `test_redact_*`, `test_log_filter_masks_message_and_args`, `test_customer_notification_logs_never_contain_full_phone` |
| HU-16 / RF16 | Se puede operar con guantes o una mano. | Modo guantes activado por defecto (botones ≥ 60 px, campos de 56 px) y barra inferior con la acción principal. | Revisión visual en 540 px; `p95` y utilidades en Vitest |
| HU-20 / RF20 | El algoritmo está documentado para su mantenimiento. | Documento v2.0 con modelo, restricciones, parámetros, rendimiento, pruebas y guía de cambios. | Revisión del PM |

## 3. Comprobación rápida con la API interactiva (`/docs`)

1. `POST /api/auth/login` como despacho y pulsa **Authorize**.
2. `POST /api/routes/optimize` con la fecha de hoy.
3. `GET /api/routes/{route_id}/customer-notices` → copia un `tracking_url` y ábrelo en otra pestaña (no requiere sesión).
4. Como conductor, `PUT /api/routes/{route_id}/position`.
5. `POST /api/routes/{route_id}/breakdown` con `{"reason":"Pinchazo de demostración"}`.
6. `GET /api/reports/kpis?start_date=…&end_date=…` y `/export.csv`.
7. Latencia: con la API levantada, `python -m app.latency_check --drivers 50 --rounds 10`.
