# Sprint 2 — Review, métricas y retrospectiva — RutaSmart (P05)

> Corte académico: **02/11/2026 (H4)** · checkpoint de entrega: **09/11/2026 (H5)** · RFC-003 vigente.
> **Importante:** horas, costes, burndown, satisfacción, lead/cycle time y datos de gestión de este informe son una *simulación académica verosímil*, no registros históricos del equipo. Los tests, lint, build y cobertura sí se ejecutaron en la copia Sprint 2 el 08/11/2026.

---

## 1. Objetivo y resultado

> *“Asignar una ruta a cada conductor, acompañar la ejecución en el móvil y registrar el resultado de cada entrega con evidencia.”*

**Resultado del incremento:** las historias HU-04, HU-05 y HU-06 están implementadas y demostrables en entorno local (29 SP). RF-17 tiene los conectores de Mapbox y Twilio configurables y un modo de demostración; faltan las claves de proveedor y la prueba extremo a extremo para aceptar formalmente sus 5 SP. La notificación del navegador es visible cuando la app está abierta y tiene permiso; el push en segundo plano queda pendiente.

## 2. Historias, Definition of Done y trazabilidad

| Historia | SP | Incremento verificable | Estado al checkpoint |
|---|---:|---|---|
| HU-04 / RF4 · asignación y aviso | 8 | Asignación por conductor y fecha, disponibilidad, bloqueo de doble ruta activa, bandeja persistente de notificaciones y aviso del navegador en la app abierta. | **Implementado en demo** · Web Push en segundo plano pendiente de VAPID/proveedor. |
| HU-05 / RF5 · app repartidor | 13 | PWA adaptable, ruta propia, orden de paradas, destino en navegación externa y check-in GPS con hora/coordenadas. Las paradas se completan en secuencia. | **Implementado** · Directions usa Mapbox cuando se configura; sin token, modo demo. |
| HU-06 / RF6 · prueba de entrega | 8 | Firma táctil, foto optimizada, observaciones, entrega fallida con motivo y consulta de evidencia por el despachador. | **Implementado y probado localmente.** |
| HU-17 / RF17 · Mapbox + SMS | 5 | Conectores para geocodificación/Directions y Twilio con claves por entorno y estado de integración. | **Parcial / 5 SP por validar:** no hay cuentas ni credenciales de proveedor en este entorno. |
| **Total** | **34** | **29 SP implementados para la demo local.** | **5 SP de integración externa pendientes de validar.** |

### Criterios que protege el backend

- Una persona con cuenta activa no recibe dos rutas asignadas/en ejecución en la misma fecha.
- El conductor solo accede a rutas vinculadas a su cuenta; el despachador/admin puede consultar la evidencia.
- El check-in guarda hora y coordenadas y exige completar la parada anterior primero.
- Una entrega exitosa requiere firma y foto PNG/JPEG válidas; una fallida requiere motivo.
- Optimizar de nuevo no elimina un plan en cuanto una ruta fue asignada o comenzó a ejecutarse.

## 3. Demo y aceptación

1. Despachador: cargar pedidos, optimizar y revisar ruta/conductor/estado.
2. Conductor: recibir la notificación persistente, abrir el destino y registrar llegada GPS.
3. En el dispositivo móvil: capturar foto, dibujar firma, guardar observaciones y cerrar la parada.
4. Despachador: abrir la ruta y consultar evidencia, coordenadas, hora y resultado.
5. Mostrar `/docs` → `integrations/status` para distinguir credenciales reales del modo demo.

El [README](../README.md#guion-de-la-demo-entrega-2--h4h5) contiene las cuentas de demo y los pasos reproducibles. Los puntos de integración deben presentarse con transparencia: **no se simula una llamada exitosa a Mapbox ni un SMS enviado cuando no hay proveedor configurado.**

## 4. Calidad y resultados medidos en la copia

| Control ejecutado el 08/11/2026 | Resultado |
|---|---:|
| Tests backend | **61 passed** |
| Tests frontend | **8 passed** |
| Cobertura `pytest --cov=app` | **81 %** global |
| Ruff | Sin errores |
| ESLint | Sin errores |
| Build Vite de producción | Correcto |
| Defectos detectados al ejecutar la suite | 0 fallos abiertos en los tests |

La cobertura supera el umbral del programa (40 %). El 81 % frente al 83 % reportado al cierre del Sprint 1 se explica porque el total incluye ahora el script de seed, todavía sin cobertura completa. Prioridad: sumar pruebas E2E de cámara/GPS antes de staging.

## 5. Seguimiento ágil — simulación académica

| Indicador | Valor simulado | Lectura |
|---|---:|---|
| Sprint 1 | 34/34 SP | Baseline de velocity del proyecto. |
| Sprint 2 | 29/34 SP | 85 % del compromiso; RF17 queda como carry-over condicionado a acceso del proveedor. |
| Velocity media | 31,5 SP/sprint | Promedio de dos iteraciones. |
| Requisitos comprometidos concluidos | 8/18 | RF1–RF6, RF15 y RF18; RF17 sigue condicionado al proveedor. Objetivo MVP final de la rúbrica: ≥16/20 requisitos. |
| Hitos a fecha 02/11 | 4/4 (100 %) | H1 kick-off, H2 baseline, H3 demo S1, H4 demo S2; H5 queda para 09/11. |
| Lead time medio | 6,2 días | Backlog priorizado → terminado. |
| Cycle time medio | 4,1 días | En progreso → terminado. |
| Satisfacción del equipo | 4,2/5 | Pulso hipotético al cierre; sustituir por encuesta del equipo si está disponible. |

**Burndown resumido (simulado, SP pendientes):** inicio 34 → fin de S1 28 → 23 → 17 → 11 → 6 → 0. La última línea llega a cero con retraso de integración; H4 muestra 29 SP terminados y 5 SP por validar. Esta serie es ilustrativa, no una exportación del tablero.

## 6. EVM — mes 2 al corte H4, escenario académico

Se conserva BAC re-baseline de **$5.550.000 CLP**, tarifa simulada de **$15.000 CLP/h** y la regla del informe del mes 1: gestión = 20 % del BAC; producto = 80 % ponderado por SP del alcance de 136. Valores de gestión simulados para mostrar el método; no se presentan como timesheet real.

| Dato / indicador | Fórmula o supuesto | Valor simulado |
|---|---|---:|
| PV | $2.210.000 del mes 1 + mitad del PV mensual del mes 2 | $3.315.000 |
| Avance | 20 % + (63 SP / 136 SP × 80 %) | 57,1 % |
| EV | BAC × 57,1 % (valor sin redondear en el cálculo) | $3.166.765 |
| AC | 200 h acumuladas × $15.000/h (130 h mes 1 + 70 h mes 2) | $3.000.000 |
| SV / SPI | EV − PV / EV ÷ PV | −$148.235 / **0,96** |
| CV / CPI | EV − AC / EV ÷ AC | +$166.765 / **1,06** |
| EAC / ETC / VAC | BAC ÷ CPI / EAC − AC / BAC − EAC | $5.257.732 / $2.257.732 / +$292.268 |

**Lectura:** escenario ligeramente retrasado frente al valor planificado (SPI < 1), pero bajo el BAC por la estimación de horas (CPI > 1). La desviación principal es dejar 5 SP de RF17 para la integración autenticada. En una presentación real, reemplazar horas y PV/AC por registros del equipo y validar el EV contra la baseline vigente.

## 7. Riesgos, cambios y gestión de interesados

| Riesgo / control | Evidencia o acción al checkpoint |
|---|---|
| R02 disponibilidad / R04 subestimación | Sprint entrega 29/34 SP; priorizar Must y registrar horas a diario. El 85 % es un valor hipotético, no el tablero real. |
| R06 cuota / credenciales de proveedor | RF17 queda en demo; pedir token de prueba o mantener el mock explícito, con límites de coste para Mapbox/Twilio. |
| R13 entrega de push en móviles | Aviso en app y navegador cuando la pestaña está abierta; verificar Web Push real y compatibilidad iOS/PWA antes de declarar RF4 plenamente aceptado. |
| R09 calidad | Suite automatizada y ≥40 % de cobertura; medir defect leakage cuando exista un entorno UAT/staging. |
| Cambios | No se aprueban nuevos requerimientos en este informe; continuar RFC/CCB para modificar alcance o baseline. |

## 8. Retrospectiva

### Qué funcionó

- El flujo de parada queda protegido por roles y su secuencia se comprueba en backend.
- La evidencia de entrega persiste y puede revisarla el despacho.
- El incremento se conserva como copia independiente y supera lint, build y suites automatizadas.

### Qué mejorar

- RF17 requiere acceso de integración antes del último día del sprint, no al preparar la demo.
- Las pruebas actuales de navegador/proveedor deben añadirse a CI; los tests unitarios no validan GPS, cámara o permisos móviles.
- Capturar horas y burndown durante el trabajo, no reconstruirlos al final.

### Acciones para Sprint 3

| Acción | Responsable | Evidencia / medida |
|---|---|---|
| Solicitar credenciales de sandbox Mapbox y Twilio y guardar secretos fuera de Git | M5 / M6 | Geocodificación, Directions y SMS de prueba documentados; RF17 solo pasa a Done al cumplir sus criterios. |
| Spike de suscripción Web Push (VAPID) y prueba en dos navegadores móviles | M6 | Recibir aviso incluso con pestaña suspendida o registrar RFC si el alcance cambia. |
| Automatizar la revisión de evidencia y el circuito principal en navegador | M6 | CI verde; añadir pruebas E2E y mocks HTTP de Mapbox/Twilio. |
| Actualizar métricas y riesgo cada semana | M1 / M3 | Tablero y registro de riesgos actualizados antes de la Review. |
