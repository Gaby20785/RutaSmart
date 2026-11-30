# RutaSmart · Presentación final (Sprint 3 · entrega del MVP)

**Unos 11 minutos de exposición + 3 de demo.** Reparto sugerido para el equipo: diapositivas 1–4, 5–9, 10–14, 15–17 y 18–20, más una persona a cargo del computador en la demo. El texto entre comillas aparece en las notas de PowerPoint; no hace falta leerlo palabra por palabra, sirve como guía.

### 1. Portada — 20 s

> “Hola, somos el equipo de RutaSmart. Queremos partir con una situación que cualquier empresa de reparto conoce: una furgoneta se avería a mitad de la ruta. Ya entregó algunos pedidos y todavía lleva otros a bordo. ¿Qué necesita saber despacho para decidir qué hacer? ¿Y cómo se entera el cliente de que su pedido va a llegar más tarde? Esas dos preguntas guiaron nuestro último sprint, y hoy les vamos a mostrar cómo las resolvimos.”

### 2. Resumen — 35 s

> “Antes de entrar en detalle, el resumen en cuatro números. Cerramos el MVP con 16 de los 20 requerimientos completos y dos más a medias. Tenemos 82 pruebas automáticas en el backend y 11 en el frontend, todas pasando, y cubren el 81,61 % del código del servidor. En gestión terminamos con un SPI de 0,95 y un CPI de 1,02: vamos un poco atrasados, pero gastando menos de lo presupuestado. A la derecha está lo que nos quedó pendiente, y las dos cosas dependen de terceros: las credenciales de los proveedores de mapas y SMS, y un servidor para publicar.”

### 3. Continuidad — 25 s

> “Para ubicarnos: en el primer sprint construimos la base, que es decidir qué vehículo lleva cada pedido y en qué orden. En el segundo, el conductor empezó a usar la app: marca su llegada y deja firma y foto como prueba de entrega. En este tercer sprint pasamos a supervisar la operación. Y justamente porque cada parada guarda su estado, ahora podemos distinguir lo que ya pasó, que no se toca, de lo que todavía se puede cambiar.”

### 4. Alcance — 35 s

> “El Sprint 3 fue el más grande del proyecto: diez historias, de las que nueve quedaron completas y una a medias. Las primeras cinco son de operación: seguimiento en vivo, reasignación ante averías, indicadores, simulador y despliegue. Las otras cinco miran al cliente y a la calidad: el aviso con la hora de llegada, la latencia, la privacidad, la app para usar con guantes y la documentación del algoritmo. La única parcial es el despliegue, porque necesita un servidor que no tenemos. A mitad del sprint, con la RFC-004, sacamos el modo sin conexión y sumamos la documentación; eso lo explicamos más adelante.”

### 5. Arquitectura — 30 s

> “Así viaja una ubicación. El teléfono del conductor envía su coordenada a la API. La API revisa que quien la manda sea realmente el conductor asignado a esa ruta; si no lo es, la rechaza. Después guarda la última posición y se la avisa al panel de despacho por WebSocket, que es un canal que queda abierto, así que el mapa se actualiza solo, sin recargar. Una limitación que preferimos decir de frente: ese canal vive en la memoria del servidor, así que hoy funciona con una sola instancia de la API.”

### 6. Seguimiento — 30 s

> “Esta es una captura real del panel, con datos de prueba. Cada tarjeta de la derecha es un conductor: su nombre, el vehículo, la ruta y la hora del último dato. Ese último punto es clave. Imaginen que despacho necesita llamar a Javier: no basta con saber dónde aparece en el mapa, también hay que saber hace cuánto llegó ese dato. Si pasan más de quince segundos sin noticias, la tarjeta se pone gris. Arriba, además, el panel muestra cuánto se demoran en llegar las posiciones.”

### 7. Frecuencia y latencia — 35 s

> “Con el permiso de ubicación y la app abierta, el teléfono manda su posición cada tres segundos. El requerimiento 11 pide que despacho la vea en cinco segundos o menos. Para no quedarnos en la teoría, armamos una prueba: cincuenta conductores simulados enviando posiciones al mismo tiempo, diez veces cada uno. Llegaron las quinientas, y el 95 % tardó menos de 1,15 segundos. Lo que falta es repetirla en un servidor real y con red móvil, donde va a ser más lento.”

### 8. Avería — 35 s

> “Volvamos a la furgoneta averiada. Despacho anota el motivo. El sistema toma los pedidos que quedaron pendientes y busca rutas que todavía no hayan salido. Con el mismo optimizador del primer sprint revisa peso, volumen y ventanas horarias. Aquí hay una regla importante: o caben todos, o no se mueve ninguno. Si caben, actualiza las rutas, avisa a los conductores y le manda al cliente su nueva hora. Si uno solo no cabe, responde con un error y deja todo como estaba, para no repartir a medias.”

### 9. Historial — 25 s

> “Fíjense en esta ruta averiada. El primer pedido ya se entregó y el segundo falló porque el cliente no estaba. Esos dos se quedan en su ruta original, con su firma, su foto y su hora: son historia y no se tocan. Solo se mueven los pendientes. Y hay un caso especial: si el conductor ya marcó que llegó a una dirección, primero tiene que registrar cómo terminó esa visita, y recién ahí se puede reasignar.”

### 10. Indicadores — 30 s

> “Cuando termina el día, despacho quiere responder tres preguntas: ¿cuántos pedidos entregamos?, ¿cuánto nos demoramos en cada parada? y ¿qué porcentaje de los intentos salió bien? Un detalle de la segunda: medimos desde que el conductor marca la llegada hasta que cierra la entrega. El tiempo manejando queda fuera, porque eso ya lo cubre la ruta. Y si en un día no hubo cierres, mostramos un guion en vez de inventar un cero por ciento.”

### 11. Lectura del informe — 25 s

> “Este ejemplo sale de una de nuestras pruebas automáticas. Se cerraron tres paradas: dos entregadas y una fallida. Dos de tres da un 66,7 % de éxito. Las tres atenciones duraron diez, veinte y treinta minutos, así que el promedio es de veinte. Y todo esto se puede descargar en un CSV, con una fila por día, para abrirlo en Excel.”

### 12. Simulador — 35 s

> “¿Cuánto ayuda realmente el optimizador? Para medirlo hicimos un simulador. Tomamos cuarenta pedidos inventados y los repartimos de dos formas: en el orden en que llegaron, que es lo que haría alguien a mano, y con el optimizador. A mano salen unos 882 kilómetros; con el optimizador, 303, un 65,7 % menos. Con cien pedidos la diferencia sube al 81 %, y el cálculo tardó tres segundos, muy por debajo de los treinta que pide el requerimiento 3. Ojo, que son datos simulados: no es un ahorro real de combustible.”

### 13. Calidad — 35 s

> “En calidad tenemos 82 pruebas de backend y 11 de frontend pasando, con un 81,61 % de cobertura. Las pruebas nuevas revisan cosas concretas, por ejemplo que el enlace del cliente no muestre su nombre ni su dirección, o que en los registros del sistema nunca aparezca su teléfono completo. Y les contamos algo que nos pasó: preparando esta demo descubrimos que, en el entorno de desarrollo, el WebSocket no estaba pasando y el mapa se actualizaba recién cada diez segundos. Lo corregimos, y ahora tarda unos veinte milisegundos.”

### 14. Despliegue — 30 s

> “Cada vez que alguien sube código a GitHub, se ejecutan automáticamente todas las pruebas, la revisión de estilo y la compilación. Además dejamos separada la configuración de pruebas de la de producción, y la validamos con Docker. Lo que nos falta es el último paso: un servidor con HTTPS donde publicar y donde probar que podemos volver a la versión anterior si algo falla. Por eso este requerimiento queda a medias.”

### 15. Cinco historias que completan el MVP — 35 s

> “Estas son las cinco historias que completaron el MVP dentro del mismo Sprint 3. El 17 de noviembre, revisando el avance, vimos que no alcanzábamos a hacer todo lo planificado antes de la entrega. Entonces abrimos la RFC-004 y priorizamos por valor y por riesgo. Dejamos fuera el modo sin conexión, que era la historia más grande y la más riesgosa, y sumamos la documentación del algoritmo, que era corta y útil para mantener el sistema. Con eso llegamos a 16 de 20 requerimientos completos.”

### 16. Cliente y conductor — 60 s

> “Ahora les quiero mostrar cómo se ven dos de estas historias en un teléfono. A la izquierda está lo que recibe el cliente. Apenas su pedido queda asignado a una ruta, le llega un SMS con la hora estimada de llegada, en una ventana de media hora, y un enlace. Al abrirlo ve en qué estado va su pedido, cuántas entregas faltan antes de la suya y dónde va el repartidor en el mapa. Algo que cuidamos mucho: esa página no muestra su nombre, ni su teléfono, ni su dirección exacta, porque un enlace se puede reenviar a cualquiera. Y si hay una avería y su pedido cambia de ruta, le llega un mensaje nuevo con la hora actualizada. A la derecha está la app del conductor en modo guantes. Pensamos en alguien que va cargando paquetes o con guantes de trabajo: los botones son grandes y la acción principal, por ejemplo “He llegado”, queda fija abajo, donde alcanza el pulgar. Un detalle que preferimos decir: los SMS hoy funcionan en modo demostración, porque no tenemos una cuenta pagada en el proveedor.”

**Conceptos**

- **ETA (hora estimada de llegada):** la hora a la que el optimizador calcula que el repartidor llegará a cada parada. Al cliente le mostramos una ventana de ± 15 minutos alrededor de esa hora.
- **Enlace de seguimiento:** un link único por pedido, con un código aleatorio de 22 caracteres que no se puede adivinar. No necesita iniciar sesión.
- **Modo demo de SMS:** el sistema arma el mensaje y lo registra, pero no lo envía de verdad porque falta la cuenta de Twilio. Con las credenciales, se envía sin cambiar el código.
- **Anonimización (RF14):** ocultar los datos personales del cliente. En los registros del sistema el teléfono aparece como `*******5678`; la página pública muestra la ubicación redondeada a unos 100 metros.
- **Logs:** los registros que el servidor va escribiendo de lo que pasa (errores, avisos enviados). Es donde suelen filtrarse datos personales si no se cuidan.
- **Modo guantes (RF16):** una vista de la app del conductor con botones de 60 px o más y una barra fija abajo con la acción principal. Viene activado por defecto.
- **PWA:** una página web que se comporta como app en el teléfono (se instala y usa GPS y cámara) sin pasar por la tienda de aplicaciones.

### 17. Cronograma — 45 s

> “Ahora, cómo se vio esto en el calendario. El Sprint 3 fue el último del proyecto y el más largo: duró cuatro semanas, del 3 al 30 de noviembre. Partió con 68 puntos planificados en dos grupos: las historias de operación, como el seguimiento y las averías, y las de cliente y calidad. El 9 de noviembre tuvimos el checkpoint, y el 16 hicimos una revisión de avance. Ahí vimos que no íbamos a alcanzar todo antes de la entrega. Por eso el 17 aprobamos la RFC-004: sacamos el modo sin conexión, que eran 13 puntos, y sumamos la documentación del algoritmo, que eran 3. El sprint quedó en 58 puntos, sin mover la fecha de entrega ni el presupuesto. Mirando el proyecto completo, cumplimos los ocho hitos y evaluamos cuatro solicitudes de cambio formales.”

**Conceptos**

- **Sprint:** un periodo de trabajo con un objetivo y un conjunto de historias comprometidas. El proyecto tuvo 3: Sprint 1 (05–18/10), Sprint 2 (20/10–02/11) y Sprint 3 (03–30/11).
- **Historia de usuario:** un requerimiento escrito desde quien lo usa: “como despachador, quiero…, para…”. Cada una tiene criterios de aceptación.
- **Story points (SP):** una medida del esfuerzo relativo de una historia, no de horas. Por ejemplo, la reasignación valía 13 SP y la privacidad en logs, 3.
- **Hito:** una fecha clave de control. H5 fue el checkpoint del 09/11, H6 la revisión de avance del 16/11, H7 el congelamiento de funciones del 26/11 y H8 la entrega del 30/11.
- **Checkpoint:** la revisión intermedia con el panel para mostrar avance y replanificar si hace falta.
- **RFC (solicitud de cambio):** el documento formal para cambiar el alcance, el plazo o el costo ya aprobados. Incluye el análisis de impacto y la decisión.
- **CCB (comité de control de cambios):** el grupo que revisa y aprueba o rechaza cada RFC. En nuestro caso, el equipo encabezado por el PM.
- **Alcance:** lo que el proyecto se comprometió a entregar. Tras las RFC quedaron 18 requerimientos y 126 SP.
- **Feature freeze:** desde esa fecha (26/11) no se agregan funciones nuevas; solo se corrigen errores.

### 18. Gestión — 70 s

> “Pasemos a la pregunta que siempre aparece: ¿cómo nos fue en plazo y en costo? Para medirlo usamos valor ganado, o EVM. Trabajamos con una dedicación de seis horas por persona a la semana y una tarifa de quince mil pesos la hora. Al 30 de noviembre el plan decía que debíamos haber producido el cien por ciento del valor, es decir, los 5,55 millones del presupuesto. Lo que realmente ganamos fueron 5,27 millones, que es un 94,9 % de avance, y lo que gastamos en horas fueron 5,16 millones. Con eso salen los dos índices. El SPI es 0,95: entregamos el 95 % de lo planificado, un leve atraso. El CPI es 1,02: por cada peso que gastamos obtuvimos un poco más de un peso de valor, o sea, fuimos eficientes. Si mantuviéramos ese ritmo, el proyecto completo costaría unos 5,44 millones, ciento catorce mil pesos menos que el presupuesto. A la derecha, el burnup muestra cómo fuimos sumando puntos sprint a sprint hasta llegar a 118 de 126. Los ocho que faltan no dependen del equipo: son las credenciales de los proveedores y el servidor.”

**Conceptos**

- **EVM (gestión del valor ganado):** un método que compara lo planificado, lo realmente hecho y lo gastado, todo en pesos, para saber si vamos atrasados o pasados de presupuesto.
- **BAC (presupuesto total):** $5.550.000. Son 360 horas × $15.000 más $150.000 de servicios externos.
- **PV (valor planificado):** cuánto valor debíamos haber producido a la fecha según el plan. Al 30/11 es el BAC completo: $5.550.000.
- **EV (valor ganado):** cuánto valor produjimos realmente. Es el BAC × % de avance: $5.550.000 × 94,9 % = $5.268.095.
- **% de avance:** 20 % por la gestión terminada + (SP terminados ÷ SP comprometidos) × 80 % = 20 % + 118/126 × 80 % = 94,9 %.
- **AC (costo real):** lo que se gastó: 344 horas × $15.000 = $5.160.000.
- **SPI (índice de plazo):** EV ÷ PV = 0,95. Mayor que 1 = adelantados; menor que 1 = atrasados.
- **CPI (índice de costo):** EV ÷ AC = 1,02. Mayor que 1 = gastamos menos de lo que vale lo hecho.
- **EAC (costo final estimado):** BAC ÷ CPI = $5.436.120. Lo que costaría el proyecto si sigue la misma eficiencia.
- **VAC (variación al término):** BAC − EAC = +$113.880. Positivo significa ahorro.
- **SV / CV:** las mismas comparaciones en pesos: SV = EV − PV = −$281.905 (atraso) y CV = EV − AC = +$108.095 (ahorro).
- **Burnup:** un gráfico de puntos terminados acumulados frente al compromiso total: 34 → 63 → 118 de 126.
- **Burndown:** un gráfico de puntos pendientes que bajan hacia cero. En el Sprint 3: 68 → 53 → 37 → 27 (tras la RFC-004) → 3.
- **Velocity:** los puntos terminados por sprint: 34, 29 y 55. El Sprint 3 duró el doble, 4 semanas.
- **Dedicación de 6 h por persona a la semana:** la capacidad planificada del equipo de 6 personas. Son 36 horas semanales y 360 en 10 semanas.

### 19. Retrospectiva — 55 s

> “Para cerrar la parte de gestión, la retrospectiva. Si tuviéramos que quedarnos con un solo aprendizaje, sería que medir convierte una promesa en un dato. Por ejemplo, la latencia fue un riesgo durante todo el proyecto hasta que la medimos con cincuenta conductores simulados. Sobre los riesgos al cierre: el de latencia quedó mitigado; el del servidor de staging sigue abierto, porque la configuración está lista, pero falta dónde publicar; y el modo sin conexión es un riesgo que aceptamos conscientemente con la RFC-004: si el conductor pierde señal, tiene que esperar a recuperarla para cerrar la entrega. Y si empezáramos de nuevo, haríamos tres cosas distintas: pedir las credenciales de los proveedores la primera semana, registrar las horas cada semana en vez de estimarlas al final, y agregar desde el inicio una prueba en el navegador, que nos habría avisado antes del problema del WebSocket.”

**Conceptos**

- **Retrospectiva:** la reunión al final de un sprint donde el equipo revisa qué funcionó, qué no y qué va a cambiar.
- **Riesgo mitigado:** un riesgo cuya probabilidad o impacto bajamos con una acción. La latencia se midió y quedó en 1,15 s, lejos del límite de 5 s.
- **Riesgo abierto:** sigue presente y con una acción pendiente. Por ejemplo, conseguir un servidor de staging.
- **Riesgo aceptado:** decidimos convivir con él porque mitigarlo costaba más de lo que aportaba en el tiempo disponible, como RF12 (sin conexión).
- **Matriz de riesgos (P × I):** la tabla que puntúa cada riesgo por probabilidad × impacto (1 a 5 cada uno) para priorizar.
- **Staging:** un entorno igual a producción, pero de prueba, donde se valida una versión antes de publicarla para los usuarios.
- **Rollback (vuelta atrás):** volver a la versión anterior si una publicación falla.
- **Prueba E2E (de punta a punta):** una prueba automática que usa la aplicación como lo haría una persona, en el navegador, de principio a fin.
- **WebSocket:** una conexión que queda abierta entre el servidor y el navegador, para que el servidor envíe datos al instante sin que la página tenga que preguntar.
- **Latencia p95:** el tiempo bajo el cual llega el 95 % de las posiciones. Ignora el 5 % más lento, que suelen ser casos raros.

### 20. Paso a la demo — 30 s + demo

> “Bueno, ya les contamos cómo lo hicimos; ahora queremos mostrarlo funcionando. Volvemos al caso del principio, la furgoneta averiada, pero esta vez en la aplicación. Vamos a tener dos pantallas abiertas: la del conductor y la de despacho. Primero el conductor comparte su ubicación y la vemos aparecer en el mapa. Después despacho registra la avería y el sistema reasigna los pedidos pendientes. Luego abrimos el enlace que recibe el cliente, para ver su nueva hora. Y terminamos con los indicadores del día. Abajo dejamos lo que haríamos si el proyecto siguiera: el modo sin conexión, publicar en un servidor real, conectar Mapbox y Twilio de verdad y escalar a doscientas rutas.”

**Conceptos**

- **MVP (producto mínimo viable):** la versión más simple del producto que ya entrega valor real y permite probarlo con usuarios.
- **Datos sintéticos:** pedidos, clientes y ubicaciones inventados para la demo; no son personas reales.
- **Reasignación todo o nada:** si no caben todos los pedidos pendientes en otras rutas, no se mueve ninguno y el sistema responde con un error 409.
- **Error 409 (conflicto):** el código con que el servidor dice “no puedo hacer esto sin romper una regla”. No es una falla del sistema.
- **KPI (indicador clave):** una medida que resume el desempeño; aquí, entregas por día, tiempo medio por parada y tasa de éxito.
- **CSV:** un archivo de texto con los datos en columnas que se abre directamente en Excel.
- **Mapbox:** el proveedor de mapas y rutas por calles. Hoy usamos OpenStreetMap porque faltan las credenciales.
- **Twilio:** el proveedor que envía los SMS reales.
- **RF13 (200 rutas simultáneas):** el requerimiento de escalabilidad que quedó fuera desde la RFC-003.

## Demo · indicaciones para quien maneja el equipo

**Antes de exponer:**

1. Inicia la app con el [README técnico](RutaSmart/README.md). Si en tu equipo hay otra aplicación usando el puerto 5173, ciérrala o usa la URL que muestre la terminal de Vite (por ejemplo, 5174).
2. Si usas `app.seed --reset`, hazlo solo en la base local de demo: borra los datos existentes.
3. Optimiza el día de la semilla y deja varias rutas asignadas.
4. Usa dos perfiles de navegador (normal y privado), uno por rol.
5. Cierra una parada sintética; si confirmas la entrega, adjunta la foto de prueba y **dibuja** la firma.
6. Deja las demás rutas receptoras sin iniciar.
7. Abre **Seguimiento** en despacho antes de enviar la posición.

| Tiempo | Acción | Qué decir al mostrar el resultado |
|---|---|---|
| 0:00–0:40 | Conductor → **Mis rutas** → **Enviar ubicación de demo**. Cambia al perfil de despacho y señala el último dato y la **latencia p95** en **Seguimiento**. | «Esta ubicación es de prueba. Despacho ve quién la envió, cuándo y cuánto tardó en llegar.» |
| 0:40–1:40 | Despacho → **Rutas**. En la ruta con pedidos pendientes y sin visita en curso, escribe «Pinchazo de demostración» y pulsa **Marcar avería y reasignar pendientes**. Lee el resultado en pantalla. | «Solo se movieron los pendientes. La entrega que ya estaba cerrada conserva su evidencia.» |
| 1:40–2:20 | En **Rutas**, despliega la ruta que recibió los pedidos → **Avisos a clientes** → **Ver como cliente**. | «Este es el enlace que recibe el cliente por SMS: su nueva hora estimada y dónde va el repartidor, sin datos personales.» |
| 2:20–3:00 | Abre **KPIs**, filtra el día de la semilla y pulsa **Exportar CSV**. | «Estos son los cierres de hoy en la demo. La avería cambió quién hará los pedidos pendientes, pero no los contó como entregas.» |

**Si no hay una solución viable (409):** lee el motivo y muestra que no se aplicó una redistribución parcial. Continúa con el aviso al cliente de una ruta asignada y con el informe. **Si falla la conexión:** usa las capturas de las diapositivas 6 y 16, que son reales.

**Cierre después de la demo:** «Ante una avería, despacho sabe qué dato de posición tiene, qué pedidos puede mover y cuáles ya están cerrados, y el cliente recibe su nueva hora. El siguiente paso sería publicar en un servidor real y probar con conductores de verdad. ¿Preguntas?»
