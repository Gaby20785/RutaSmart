# Guion de exposición — RutaSmart, Entrega 2

**Reunión:** checkpoint H5 · 09/11/2026
**Duración sugerida:** 10 minutos (6–7 de exposición y 3 de demo)
**Nota para el equipo:** las horas, costes, velocity, SPI/CPI y satisfacción del equipo son una **simulación académica** porque no se recibieron planillas ni una exportación del tablero. Los resultados de tests, lint, cobertura y build se midieron en la copia del código. La foto y la firma de las capturas son ilustraciones sintéticas, no evidencias de clientes reales.

## Diapositiva por diapositiva

### 1. Portada — 15 s

> “Somos RutaSmart, P05 del sector logístico. En esta entrega avanzamos desde planificar rutas hasta ejecutarlas con el conductor y dejar constancia del resultado. Presentamos el cierre del Sprint 2 y el estado para el checkpoint del 9 de noviembre.”

### 2. Resumen — 30 s

> “El incremento comprometía 34 puntos. Tenemos 29 puntos implementados y demostrables localmente, correspondientes a asignación, app del repartidor y evidencia. RF17 aporta los 5 puntos restantes y necesita validar Mapbox y SMS con credenciales reales. En el alcance total llevamos 8 de 18 requisitos comprometidos; la meta final es al menos 16 de 20. El código pasa 61 pruebas backend, 8 frontend y alcanza 81 % de cobertura backend.”

### 3. Punto de partida — 25 s

> “El Sprint 1 dejó resuelto el inventario, los pedidos y la optimización VRP. Esa ruta optimizada se convertía en el trabajo diario de despacho. En el Sprint 2 conectamos la planificación con lo que hace el conductor en cada parada.”

### 4. Alcance y backlog — 35 s

> “RF4 permite asignar conductores disponibles y conservar la notificación; RF5 incorpora navegación y check-in; RF6 guarda firma, foto, observaciones y resultado. Las tres suman 29 puntos. Los 5 de RF17 quedan pendientes de prueba extremo a extremo. El sistema informa si trabaja con proveedores reales o con modo demo.”

### 5. Diseño y control de ejecución — 30 s

> “La SPA mantiene los roles existentes y añade el estado de la ruta y de cada parada. El backend valida que no se asigne una persona dos veces el mismo día, que el check-in siga el orden previsto y que la evidencia corresponda al usuario autorizado. También protege un plan cuando ya se asignó una ruta.”

### 6. Despacho — 25 s

> “Esta es una captura de la aplicación ejecutándose con datos sintéticos: 40 pedidos, cuatro vehículos y asignación por conductor. El panel muestra carga, ETA, paradas y estado; las rutas en ejecución no se pueden sobrescribir accidentalmente.”

### 7. App del repartidor — 30 s

> “En el móvil el repartidor solo ve sus rutas. Abre el destino en su app de mapas, registra la llegada con GPS y avanza parada por parada. Si no hay GPS durante la exposición, podemos usar las coordenadas sintéticas del pedido; debemos decirlo antes de pulsar.”

### 8. Evidencia de entrega — 30 s

> “Al llegar, la PWA permite adjuntar la foto, dibujar una firma y escribir observaciones. Para confirmar una entrega el servidor verifica la firma y una imagen PNG o JPEG; para una entrega fallida exige el motivo. Despacho puede consultar fecha, coordenadas y evidencia. La captura de la diapositiva usa una ilustración de prueba.”

### 9. Integraciones — 25 s

> “Los conectores de Mapbox y Twilio ya están preparados y configurables por variables de entorno. En este entorno no tenemos cuentas ni claves: el mapa y los mensajes aparecen marcados como demostración. Por eso RF17 no se presenta como validado; la acción es obtener credenciales de sandbox y repetir la prueba.”

### 10. Calidad — 25 s

> “La suite cubre asignación, rutas duplicadas, privacidad por rol, orden del check-in, evidencia válida, geocodificación, instrucciones y envío SMS simulado. Ejecutamos 61 pruebas backend, 8 frontend, Ruff, ESLint y build de producción. El 81 % supera el mínimo del programa de 40 %.”

### 11. Cronograma y flujo ágil — 35 s

> “Sprint 1 completó 34 puntos y Sprint 2 deja 29 de 34, equivalente al 85 % del compromiso. En este escenario simulado, la velocidad media es 31,5 puntos, H1 a H4 se cumplieron y H5 es el checkpoint del 9 de noviembre. El burndown dibujado también es un ejemplo, no un export del tablero.”

### 12. Costos y EVM — 45 s

> “Para practicar el seguimiento usamos la baseline vigente de 5,55 millones de pesos. Al corte ilustrativo, EV es 3,167 millones, PV 3,315 y AC 3 millones. El SPI de 0,96 indica leve atraso; el CPI de 1,06 indica eficiencia en este escenario. Horas y costes no son timesheets reales y se reemplazarán al recibir los registros.”

### 13. Riesgos — 30 s

> “El riesgo nuevo de mayor exposición es R16: sin sandbox no se demuestra RF17. R02 y R04 siguen vigilados por disponibilidad y estimación. Mitigamos con modo demo identificado, solicitud de credenciales al inicio del próximo sprint y pruebas reales antes de marcar integración como terminada. No se solicitó cambio de baseline en esta entrega.”

### 14. Gestión transversal — 25 s

> “La rúbrica pondera 70 % la gestión y 30 % el MVP. Además del código, mantenemos backlog, cronograma, riesgos, EVM, RACI, comunicaciones, control de cambios, review/retro y CI. La documentación separa el dato que sí medimos del escenario académico preparado para ilustrar el método.”

### 15. Retrospectiva — 35 s

> “Funcionó bien proteger el orden y la evidencia desde el backend, y cerrar el circuito con una prueba automatizada. Debemos mejorar la disponibilidad de servicios externos y probar cámara/GPS en móviles reales. La acción es obtener sandbox, agregar E2E y registrar horas/burndown durante el trabajo, no reconstruirlos al final.”

### 16. Demo en vivo — 3 min

1. Como **Despachador**, entra a `Rutas`, selecciona la fecha 09/11 y revisa una ruta asignada.
2. Abre el perfil de **Carlos** (`conductor1@rutasmart.dev`, `Conductor1234`). Muestra el aviso y el mapa de su ruta.
3. Abre una parada. Pulsa **He llegado** y acepta el GPS. Si el equipo no tiene permisos, explica la opción de ubicación demo.
4. Captura o elige una foto de prueba, dibuja una firma y añade observaciones. Pulsa **Entrega confirmada**.
5. Regresa a despacho y abre **Ver evidencia** para mostrar hora, coordenadas, foto y firma. Una segunda parada puede usarse para probar el motivo de fallo.
6. Cierra en `/docs` enseñando `GET /api/routes/integrations/status`: en esta entrega debe reportar Mapbox/SMS no configurados.

**Respaldo:** si el GPS no autoriza o no hay cámara, utilizar *Usar ubicación demo* y una imagen sintética guardada en `recursos/`. No indicar que se mandó SMS real.

### 17. Próximos pasos y cierre — 20 s

> “En Sprint 3 abordaremos seguimiento en vivo, reasignación ante averías y KPIs, junto con los criterios pendientes de la integración. Solicitamos al sponsor tres decisiones: acceso a sandbox de Mapbox, acceso a Twilio o proveedor SMS, y aprobación de una prueba Web Push en móviles. Con eso podremos presentar las integraciones con evidencia de extremo a extremo.”

## Respuestas breves a posibles preguntas

**¿Los datos EVM son reales?** No; son una simulación académica explícitamente marcada. La carpeta pide sustituirlos por timesheets/tablero si el equipo los tiene.

**¿El mensaje se envió al celular?** En esta entrega la notificación persistente aparece en la app y la página abierta puede emitir un aviso de navegador. Twilio/Web Push de fondo requiere credenciales y validación real.

**¿Por qué 29 de 34 puntos?** HU4, HU5 y HU6 están implementados en el entorno local. Los 5 SP de RF17 quedan pendientes de credenciales y prueba externa antes de considerarlos aceptados por DoD.

**¿La foto es de una entrega real?** No; las capturas usan datos, firma e ilustración sintéticos para proteger datos personales y preparar la demo.
