# Sprint 3 y cierre del MVP — Review, métricas y retrospectiva

> **Periodo:** Sprint 3 (03/11–30/11/2026). Checkpoint H5 el 09/11, revisión de avance H6 el 16/11 y RFC-004 el 17/11.<br>
> **Verificación técnica:** 30/11/2026 sobre la copia `sprint 3/RutaSmart/`.<br>
> **Datos de gestión:** horas simuladas con 6 h por persona a la semana y tarifa de $15.000 CLP/h (mismo criterio que la planificación). Los datos de demo y del simulador son sintéticos.

---

## 1. Objetivo y resultado

> “Dar visibilidad al despacho, responder a un imprevisto sin perder pedidos ni evidencias y cerrar el MVP con el cliente final informado.”

- **Sprint 3:** 34 SP planificados (HU-07 8, HU-08 13, HU-09 5, HU-19 5, HU-18b 3). **31 SP terminados**; los 3 SP de HU-18b quedan con la configuración lista y sin servidor de staging.
- **Historias de cliente y calidad (RFC-004 ajustó el alcance el 17/11):** se completaron **RF10, RF11, RF14, RF16 y RF20 (24 SP)**; RF12 salió del compromiso.
- **MVP final:** **16 de 20 requerimientos completos**, 2 parciales (RF17, RF18) y 2 fuera del compromiso (RF12, RF13). Se alcanza el mínimo de 16.

## 2. Incrementos demostrables

| Historia | Qué hace | Evidencia | Pendiente |
|---|---|---|---|
| HU-07 / RF7 · Seguimiento en vivo · 8 SP | El conductor publica su posición cada 3 s; despacho la ve en un mapa por WebSocket y el panel marca en gris los datos con más de 15 s. | Pruebas de autorización, persistencia y entrega por WebSocket; vista `/seguimiento`. | Probar GPS real en dos móviles con HTTPS. |
| HU-08 / RF8 · Reasignación ante avería · 13 SP | Reparte las paradas pendientes del vehículo averiado entre rutas compatibles; todo o nada; conserva entregas cerradas y deja auditoría. | Pruebas de redistribución, rechazo por capacidad (409) y bloqueo con parada en curso. | — |
| HU-09 / RF9 · KPIs · 5 SP | Entregas/día, fallidas, tiempo medio de servicio y tasa de éxito, con filtros y CSV. | Prueba de fórmulas (2 entregas, 1 fallida → 66,7 %; 20 min) y del CSV. | — |
| HU-19 / RF19 · Simulador · 5 SP | `python -m app.simulate --orders N --seed S` compara el optimizador con el reparto en orden de alta. | 40 pedidos: −65,7 % km en 3,03 s · 100 pedidos: −81,0 % km en 3,08 s. | — |
| HU-18b / RF18 · CD y entornos · 3 SP | CI en la raíz (Ruff, pytest, PostgreSQL, ESLint, Vitest, build); workflow manual de despliegue; configuración separada staging/producción. | `docker compose config` correcto con ambos entornos. | Ejecutar el despliegue en un servidor HTTPS y probar la vuelta atrás. |
| HU-10 / RF10 · Aviso al cliente · 5 SP | Al asignar la ruta, cada cliente recibe un SMS con su ventana de llegada (ETA ± 15 min) y un enlace `/rastreo/…`. La página pública muestra estado, entregas antes de la suya y la posición del repartidor. Tras una avería, recibe la nueva hora. | 6 pruebas: avisos al asignar, página pública sin datos personales, token inválido, nueva ETA tras avería, estado entregado. | SMS real: necesita credenciales de Twilio (hoy modo demo, igual que RF17). |
| HU-11 / RF11 · Latencia ≤ 5 s · 8 SP | Cada posición viaja con su hora de envío; el panel muestra la latencia p95 de las últimas 50 posiciones. Script `python -m app.latency_check`. | **50 conductores × 10 rondas: 500/500 posiciones, p95 = 1,15 s, máx. 1,31 s** (`docs/evidencia_latencia_rf11.json`). | Repetir la medición en un servidor y con red móvil. |
| HU-14 / RF14 · Datos personales en logs · 3 SP | Filtro en todos los logs que enmascara teléfonos, correos y RUT; los avisos guardan solo el teléfono enmascarado. | 4 pruebas: máscaras, fechas e IP intactas, filtro sobre argumentos, logs de avisos sin el teléfono completo. | — |
| HU-16 / RF16 · Uso con guantes / una mano · 5 SP | “Modo guantes” (activado por defecto): botones de 60–64 px, campos más grandes y barra inferior fija con la acción principal al alcance del pulgar. | Captura `recursos/sprint3-conductor-modo-guantes.png`. | Prueba con conductores reales. |
| HU-20 / RF20 · Documentación del algoritmo · 3 SP | `docs/algoritmo_optimizacion.md` v2.0: modelo, restricciones, objetivo, reasignación, parámetros, rendimiento, pruebas y cómo modificarlo. | Documento versionado. | — |

## 3. Calidad

| Verificación | Resultado |
|---|---:|
| Backend pytest | **82 aprobadas, 1 omitida** (prueba de PostgreSQL, se ejecuta en CI) |
| Cobertura backend | **81,61 %** |
| Ruff (lint + formato) | OK |
| Frontend Vitest | **11 aprobadas** |
| ESLint | OK |
| Build de producción (Vite) | OK |
| Docker Compose (staging y producción) | Configuración válida |

**Defecto encontrado y corregido en el cierre:** en desarrollo, el proxy de Vite no reenviaba el WebSocket, así que el panel se actualizaba solo cada 10 s. Se activó `ws: true` en `vite.config.js` (en Docker, nginx ya lo hacía bien).

## 4. Métricas de gestión

| Indicador | H6 (16/11) | Cierre (30/11) |
|---|---:|---:|
| Avance | 75,3 % (94/136 SP) | 94,9 % (118/126 SP) |
| PV / EV / AC | $4.420.000 / $4.178.824 / $4.080.000 | $5.550.000 / $5.268.095 / $5.160.000 |
| **SPI / CPI** | **0,95 / 1,02** | **0,95 / 1,02** |
| EAC / VAC | $5.418.750 / +$131.250 | $5.436.120 / +$113.880 |
| Velocity | S1 34 · S2 29 · S3 31 (al 16/11) | S3 55 (4 semanas) |
| Hitos | H1–H6 cumplidos | H1–H8 cumplidos |
| Requerimientos MVP | 11/20 | **16/20** |
| RFC | 3 | 4 (RFC-004) |

Burndown del Sprint 3 (SP pendientes): 34 → 29 → 24 → **19 al checkpoint del 09/11** → 13 → 8 → **3 al 16/11**.

Burnup del proyecto (SP terminados / compromiso): S1 34/136 · S2 63/136 · S3 94/136 · cierre **118/126**.

Detalle de los cálculos en `07_Presupuesto_EVM.md` §9 y §10.

## 5. Riesgos al cierre

| Riesgo | Estado | Respuesta |
|---|---|---|
| R05 · latencia | Mitigado | Medido p95 1,15 s con 50 conductores en local; falta repetir en servidor y red móvil. |
| R11 · servidor / staging | Abierto (aceptado) | Configuración lista; falta un servidor con HTTPS. |
| R15 · base de datos | Mitigado en CI | El smoke test de PostgreSQL corre en el pipeline; en local queda omitido. |
| R16 · proveedor externo | Abierto (aceptado) | Mapbox y Twilio en modo demo hasta tener credenciales. |
| RF12 · sin conexión | Aceptado (RFC-004) | Sin señal, el conductor no puede cerrar paradas hasta recuperarla. |

## 6. Retrospectiva

### Qué funcionó

- La reasignación “todo o nada” evitó repartos a medias en todas las pruebas.
- Reutilizar el mismo optimizador para la avería y para el plan diario ahorró trabajo.
- Medir la latencia con un script repetible convirtió RF11 en un dato, no en una promesa.

### Qué mejorar

- Las horas se estimaron con la dedicación planificada; en un siguiente proyecto, registrarlas cada semana.
- El defecto del proxy WebSocket apareció tarde: faltaba una prueba de punta a punta en el navegador.
- RF17 dependió todo el proyecto de credenciales externas; pedirlas en la semana 1.

### Acciones (si el proyecto continúa)

| Acción | Responsable | Evidencia de salida |
|---|---|---|
| Publicar en un servidor HTTPS y probar la vuelta atrás | M6 / M1 | URL protegida y registro del rollback |
| Probar GPS, permisos y reconexión en dos móviles | M6 / QA | Checklist de dispositivos |
| Implementar RF12 (offline con sincronización) | M4 | Cierre de paradas sin señal y sincronización posterior |
| Conectar Mapbox y Twilio con cuentas de prueba | M5 | RF17 y SMS de RF10 en modo real |

## 7. Límites que mantenemos visibles en la defensa

1. El seguimiento necesita permiso de ubicación y la app abierta; no hay rastreo en segundo plano.
2. El WebSocket vive en memoria: una sola instancia de la API.
3. La latencia se midió en un equipo local; en un servidor y con red móvil será mayor.
4. Los SMS (conductor y cliente) están en modo demo sin credenciales.
5. Los datos de demo, el simulador y las horas del equipo son simulados.
