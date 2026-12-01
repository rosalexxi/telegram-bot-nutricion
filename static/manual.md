# 🍏 BIENVENIDO A IA NUTRIBOT

La forma más simple, rápida y segura de llevar el control de tu alimentación y salud diaria.
IA NutriBot funciona 100% dentro de tu chat de Telegram, acompañándote paso a paso para registrar tus ingestas, actividad física, presión arterial y evolución nutricional sin instalar aplicaciones ni crear contraseñas.

## 🌟 Ventajas y Funcionamiento General

* **Privacidad Total (Sin Datos Personales):** Tu cuenta se vincula únicamente a tu ID de Telegram. No pedimos correo electrónico, documento, contraseñas ni tarjetas. Para darte de alta solo ingresás un nombre o apodo y tus medidas biométricas.
* **Cero Instalaciones:** Todo funciona directamente desde tu chat de Telegram (y una calculadora web puntual para recetas).
* **Doble Modalidad (Con IA o 100% Manual):** Podés cargar comidas enviando una foto, un audio o un texto libre para que la Inteligencia Artificial calcule calorías y macronutrientes, o usar los comandos manuales sin IA de forma ilimitada.
* **Control Integral de Salud:** Además de comidas, registrás actividad física y presión arterial (incluso sacándole foto al tensiómetro digital) con reportes detallados en PDF.
* **Cálculos Científicos Adaptados por Edad:** Habilitado a partir de los **16 años**. Para mayores de 18 años aplica ecuaciones validadas internacionalmente (incluyendo el método de la Marina de EE.UU. con perímetros de cuello, cintura y cadera en mujeres). Para jóvenes de 16 y 17 años utiliza estándares pediátricos/juveniles de la OMS sin pedir medidas corporales.
* **Seguimiento Profesional Opcional:** Podés vincular el ID de Telegram de tu médico o nutricionista al registrarte (o luego desde `/perfil`) para que supervise tus reportes y ajuste tus metas, o ingresar `123456789` para operar de manera autónoma.

---

# 🍽️ 1. MÉTODOS DE REGISTRO DE INGESTAS

## 📸 Ingreso con IA: Foto, Audio o Texto

Cuantos más detalles le des a la Inteligencia Artificial, más exacto será el desglose nutricional:

* **Por Fotografía:** Enviá una foto clara de tu plato. Te recomendamos escribir una breve aclaración en el comentario de la foto (ej: *"empanadas de carne al horno, caseras"* o *"milanesa de pollo de 180g con puré"*).
  * ⚠️ **Importante sobre múltiples fotos:** Enviá las fotos **de a una** y confirmá antes de mandar la siguiente. Si enviás varias fotos juntas en simultáneo (por ejemplo, 5 fotos seguidas), el sistema procesa cada una descontando las 5 unidades de tu cupo diario, pero cada nueva foto sobrescribe la memoria temporal de confirmación. Al tocar **Guardar (💾)** solo se guardará la última foto procesada.
* **Por Nota de Voz (Audio):** Grabá un audio contándole al bot qué comiste y en qué cantidad (ej: *"Almorcé un bife de chorizo mediano con ensalada de tomate y lechuga, y una manzana"*). *(Tip: por audio también podés pedirle directamente tu resumen diario, semanal o mensual).*
* **Por Texto Libre:** Escribí tu comida de forma coloquial en el chat (ej: *"2 huevos revueltos con 1 tostada integral y café con leche descremada"*).

## 🏷️ Código de Barras y Empaques

Tenés dos formas de cargar productos envasados:

* **Con IA (Foto al código de barras):** Sacale una foto nítida al código de barras del envase. El bot lee los números automáticamente (descuenta 1 foto de tu cupo diario) y busca el producto en la base internacional *Open Food Facts*.
* **Sin IA (Comando `/barra`):** Escribí `/barra` seguido de los números impresos debajo del código (mínimo 4 dígitos, ej: `/barra 7790895000997`), o enviá `/barra` solo y escribí el número cuando te lo pida. No consume cupo de IA.
* **Cómo funciona:** Si el producto está en la base de datos, te muestra los valores nutricionales **cada 100 gramos** para que toques editar (📝) e ingreses los gramos reales que consumiste. Si el código no figura en la base, sacale una foto al frente del envase donde se vea el producto y su peso neto para que la IA lo estime.

## 🚀 Comidas Precargadas (*CODIGO) — Sin IA

Si tenés comidas o desayunos que repetís seguido, guardalos una sola vez en tu planilla personal con `/receta` y registralos en segundos sin gastar IA:

* **Una porción:** Escribí un asterisco (`*`) pegado al código que creaste (ej: `*DESAYUNO`).
* **Varias porciones o fracciones:** Agregá una coma y la cantidad (ej: `*PIZZA, 1.5` para una porción y media, o `*TORTA, 2` para dos porciones).
* **Capacidad:** Podés guardar hasta **30 comidas precargadas**. Si llegás al tope, eliminá las que ya no uses con `/borracomida` y consultá tu lista completa con `/comidas`.

## ✍️ Ingreso Manual (/menu) — Sin IA

Registro 100% manual e ilimitado (ideal si tenés el plan manual sin IA o si ya agotaste tu cupo diario de IA):

* **Comandos válidos:** `/menu`, `/ingesta` o `/ing`.
* **Formato obligatorio (separado por comas):**
  `/menu Descripción, Peso, Calorías, Proteínas, Grasas, Carbohidratos, Fibras`
* **Los 3 primeros datos son obligatorios:**
  1. **Descripción:** mínimo `10` caracteres.
  2. **Peso en gramos:** número entre `1` y `3000`.
  3. **Calorías (kcal):** número entre `0` y `2200`.
* **Los 4 datos siguientes son opcionales** (entre `0` y `300 g` cada uno): Proteínas, Grasas, Carbohidratos y Fibras. Si no los cargás, se guardan en `0`. Si querés cargar uno posterior salteando anteriores (por ejemplo solo Fibras), poné `0` o dejá vacío entre comas.
* **Ejemplos listos para usar:**
  * Solo obligatorios: `/menu 2 Tostadas con mermelada, 100, 250`
  * Agregando proteínas: `/menu Pechuga de pollo a la plancha, 200, 330, 62`
  * Completo con todos los macros: `/menu Pechuga con ensalada mixta, 300, 420, 40, 12, 18, 5`
* **Confirmación:** Se abrirá la pantalla para elegir fecha y momento antes de guardar. En cargas manuales no aparece el botón editar (📝); si te equivocaste en un número, tocá **🗑️** para cancelar y volvé a enviar el comando.

## ✏️ Pantalla de Confirmación y Edición

Antes de guardar cualquier comida o actividad en tu historial, el bot muestra una tarjeta interactiva donde podés ajustar todo:

* **Cambiar el momento:** Tocá los botones horarios (`🌅 08-11` Desayuno, `☀️ 11-16` Almuerzo, `☕ 16-20` Merienda, `🌙 20-00` Cena).
* **Cambiar la fecha:** Tocá **Hoy**, **Ayer** o el botón **📅✏️** para escribir una fecha anterior (ej: `2026-11-15` o `15/11`).
* **Editar un ítem (📝):**
  * *En comidas con IA:* Podés escribir un **nuevo peso en gramos** (ej: `150`) para recalcular proporcionalmente, o escribir una **nueva descripción** (ej: *"150g de merluza al horno"*) para que la IA lo vuelva a analizar.
  * *En códigos de barras:* Solo permite ingresar el **nuevo peso en gramos** consumido.
  * *En comidas precargadas (`*CODIGO`):* Solo permite ingresar la **nueva cantidad de unidades/porciones** (ej: `1.5`).
  * *En actividad física:* Solo permite ingresar el **nuevo valor de calorías quemadas** (entre `100` y `1000`).
* **Eliminar un ítem (❌) o Cancelar todo (🗑️):** Podés quitar un alimento puntual de la lista o descartar toda la carga. Tocá **💾** para confirmar y grabar.

---

# 💻 2. CALCULADORA WEB DE RECETAS (`/receta`)

Al enviar `/receta`, el bot genera un enlace web personal y privado (**válido por 1 hora**) para armar recetas caseras y guardarlas en tu planilla de comidas precargadas:

1. **Código / Nombre:** Escribí una palabra corta y fácil de recordar para invocarla luego con `*` (ej: `TORTA` o `EMPANADA`). Si el código ya existe, el sistema le agrega automáticamente el número correlativo siguiente (ej: `TORTA2`) para no pisar tu receta anterior.
2. **Descripción:** Detallá qué es la preparación (ej: *"Porción de pascualina casera de acelga"*).
3. **Criterio de División:** Elegí si querés dividir el resultado por **cantidad de porciones** (ideal para pizzas, tartas o tortas) o por **fracciones de 100 gramos** (ideal para budines, panes o guisos).
4. **Modo con IA vs. Modo Manual (Sin IA):**
   * **Modo con IA:** Ingresá hasta **15 ingredientes** con sus cantidades (máximo 1.200 caracteres) y tocá **"Calcular Fila con IA"**. Descuenta 1 consulta de texto de tu cupo diario y desglosa ítem por ítem.
   * **Modo Manual (Sin IA):** Si tenés plan sin IA o agotaste tu cupo diario, la calculadora habilita automáticamente el ingreso manual de totales para que cargues peso, calorías y macros a mano y los guardes igual en tu planilla.
5. **Editable y Guardado Directo:** Podés corregir cualquier celda de la tabla antes de tocar **"Guardar Directamente en Planilla"** (o copiar la fila para Excel). Luego consultá todas tus recetas guardadas con `/comidas`.

---

# ✏️ 3. BORRAR REGISTROS Y RECETAS

* **Eliminar Ingestas o Actividades (`/eliminar`):**
  1. Enviá `/eliminar` (o `/del`).
  2. Seleccioná el **Día** mediante los botones (**Hoy**, **Ayer** o **🔄 🗓️** para escribir otra fecha).
  3. Elegí el **Momento** (*Desayuno*, *Almuerzo*, *Merienda*, *Cena* o *Actividad*).
  4. Tocá el botón con el ícono **🗑️** sobre cada registro que quieras eliminar de la base de datos.
* **Eliminar Comidas Precargadas (`/borracomida`):**
  * Enviá `/borracomida` solo para ver la lista de tus códigos guardados, o escribí `/borracomida CODIGO` (ej: `/borracomida PIZZA`) para borrar esa receta de tu planilla personal.

---

# 📊 4. INFORMES, ESTADÍSTICAS Y CONTROL

## 📅 Reportes Nutricionales (Diario, Semanal y Mensual)

1. **Reporte Diario (`/dia` o `/diario`):**
   * Permite consultar **Hoy**, **Ayer** o ingresar cualquier fecha (también podés escribir directamente el día del mes actual, por ejemplo `/dia 15`).
   * Detalla lo consumido por comida, calorías ingresadas, calorías quemadas por ejercicio, balance neto, macronutrientes y ofrece el botón **📄 Descargar PDF**.
2. **Reporte Semanal (`/semana`):**
   * **Envío automático:** Llega todos los **martes por la mañana** si la semana anterior (lunes a domingo) tiene **al menos 6 días válidos** registrados y tenés el peso del mes actualizado.
   * **Consulta manual:** Si lo pedís entre martes y domingo, muestra el progreso acumulado de la semana en curso; si lo pedís un lunes, muestra el cierre completo de la semana anterior.
3. **Reporte Mensual (`/mes` o `/resumen`):**
   * **Envío automático:** Se genera en PDF los **días 20** (avance parcial del 1 al 14 del mes) y los **días 5** del mes siguiente (corte definitivo del mes anterior completo).
   * **Consulta manual:** Muestra botones para elegir el período (también admite el número de mes directo, ej: `/mes 08`).
   * *Condiciones del mes en curso:* Del **día 1 al 7** no se muestra el mes actual porque aún hay pocos datos. A partir del **día 8** podés consultarlo siempre que tengas **al menos 10 días válidos** registrados y tu peso mensual actualizado.

*¿Qué considera el bot como un "día válido"?* Un día con **al menos 2 comidas registradas** (siendo al menos una de ellas *Almuerzo* o *Cena*) y un total superior a **600 kcal**.

## ❤️ Reporte de Presión Arterial (`/presi`)

* Para consultar tus promedios mensuales y descargar el **PDF con el listado día por día**, enviá `/presi` seguido del mes de 2 dígitos del año en curso (ej: `/presi 08` para agosto) o el año y mes completo (ej: `/presi 2026-08`).

---

# 🏃‍♂️ 5. SALUD, ACTIVIDAD FÍSICA Y PESO

## ❤️ Registro de Presión Arterial

* **Con IA (Foto al tensiómetro):** Sacale una foto a la pantalla de tu tensiómetro digital. La IA detecta automáticamente presión alta (`70–250`), presión baja (`40–150`) y pulsaciones (`30–220`), y te permite elegir entre **Guardar sin Nota**, **Agregar Nota** o **Cancelar**.
* **Manual sin IA (`/presi`):** Escribí `/presi alta, baja, pulso, nota` (ej: `/presi 120, 80, 72, después de caminar`). El pulso y la nota son opcionales, por lo que también podés escribir simplemente `/presi 120, 80`.

## 🚴 Actividad Física

* **Con IA (Texto o Voz):** Contale al bot qué actividad hiciste indicando **duración en minutos, tipo de ejercicio e intensidad** (ej: *"caminé 50 minutos a paso rápido en el parque"* o *"45 minutos de bicicleta fija"*). La IA calcula el gasto calórico según tu perfil biométrico y te deja editar las calorías antes de guardar.
* **Manual sin IA e Historial (`/actividad`):** Al escribir `/actividad` se abre un menú con dos opciones:
  1. **➕ Registrar Actividad Manual:** Asistente paso a paso sin IA donde ingresás **minutos** (`15` a `600`), **calorías quemadas** (`100` a `1000`) y **descripción**.
  2. **📊 Resumen Mensual y PDF:** Calcula el promedio diario de minutos y calorías quemadas del mes y permite descargar el **PDF detallado**. También podés entrar directo con `/actividad mes` o `/actividad 08`.

## ⚖️ Peso Mensual y Perfil Biométrico (`/perfil`)

* Desde `/perfil` visualizás tu TMB (Metabolismo Basal), GET (Gasto Energético Total), **Meta / Peso de Etapa** y todos tus datos registrados.
* **Actualización de Peso y Medidas (Ventana del día 25 al día 5):** Actualizar tu peso una vez al mes es indispensable para mantener activos los informes semanales y mensuales. Para evitar distorsiones estadísticas, la modificación de **Peso, Altura, Cintura, Cuello y Cadera** está habilitada únicamente entre el **día 25 de un mes y el día 5 del mes siguiente** (del día 6 al 24 permanece bloqueada si ya fue calibrada). Si cargás tu peso entre el 25 y fin de mes, ya queda validado automáticamente para el mes siguiente.
* **Cambios libres (en cualquier día del mes):** Desde `/perfil` podés modificar cuando quieras tu **Ritmo** (*Tranquilo*, *Moderado* o *Intenso*), **Idioma**, **Nombre/Apodo** y **Profesional** (si ingresás `123456789`, volvés a operar de forma autónoma y se notifica al profesional).

---

# 🔔 6. MONITOREO PROACTIVO Y RECORDATORIOS

* **Control de comidas pendientes:** Dos veces al día el bot revisa tus últimas 48 horas:
  * **9:00 hs:** Revisa si te faltó registrar alguna de las 4 comidas principales de anteayer o ayer.
  * **18:00 hs:** Revisa ayer completo y el desayuno/almuerzo de hoy.
  * Si detecta faltantes, te envía un recordatorio amigable para que completes tu historial.
* **Control semanal de presión arterial:** Todos los **lunes a las 9:00 hs**, si no registraste ninguna toma de presión en los últimos 7 días, te envía un aviso preventivo.

---

# 🚀 7. ALTA, REGLAS DE SEGURIDAD Y GLOSARIO DE COMANDOS

## 📝 Proceso de Alta (`/alta`)

Registro inicial único y guiado (**edad mínima requerida: 16 años**):
1. **Términos y Condiciones:** Se despliegan en pantalla para leer y aceptar.
2. **Validación de Profesional:** Ingresá el ID de Telegram de tu médico/nutricionista, o **`123456789`** si usás el bot de forma independiente.
3. **Datos Personales Básicos:** Nombre o apodo (mínimo 2 caracteres), sexo biológico y fecha de nacimiento (`AAAA-MM-DD`). Si tenés menos de 16 años, el sistema cancela el alta automáticamente.
4. **Medidas Biométricas:** Para mayores de 18 años pide perímetro de cintura, cuello y (en mujeres) cadera. Para jóvenes de 16 y 17 años aplica modalidad pediátrica/juvenil de la OMS sin pedir medidas.
5. **Ritmo del Plan:** Elegís entre **Tranquilo / Lento**, **Moderado** o **Intenso / Rápido**.
6. **Idioma, Movimiento Diario, Peso y Altura:** Al elegir tu nivel de movimiento diario (*Ligero*, *Moderado* o *Intenso*), **no incluyas el ejercicio deportivo**, ya que eso se registra aparte en Actividad Física. Al terminar recibís tu informe inicial en PDF con tu Peso de Etapa.

## 🛡️ Reglas de Seguridad, Topes y Tiempos de Espera

* **Pausa anti-spam entre envíos:** Debés aguardar **10 segundos** entre un mensaje o imagen y el siguiente.
* **Vencimiento de menús (Timeout):** Si dejás un menú de confirmación o edición abierto sin responder durante más de **3 minutos**, se cancela automáticamente por seguridad.
* **Tiempo máximo de análisis de fotos:** Si la IA demora más de **1 minuto** en procesar una imagen, la operación se cancela para que puedas reintentar o cargarla por texto/voz.
* **Topes calóricos de seguridad:** Máximo **2.200 kcal** por ingesta individual, máximo **1.000 kcal** por sesión de actividad física y un límite acumulado de **6.000 kcal diarias**.
* **Descarga del manual PDF:** Podés descargarlo desde `/ayuda` hasta **1 vez por mes**.

## 📖 Glosario Rápido de Comandos

* `/alta`: Registro inicial y configuración biométrica (a partir de 16 años).
* `/perfil`: Ver métricas y actualizar peso, medidas, ritmo, idioma, nombre y profesional.
* `/menu` (o `/ingesta`, `/ing`): Carga manual de comidas sin IA.
* `/barra`: Carga manual por código de barras numérico (sin IA).
* `/actividad`: Menú interactivo para carga manual de ejercicio o resumen mensual con PDF.
* `/presi`: Carga manual de presión arterial o consulta mensual con PDF.
* `/dia` (o `/diario`): Resumen diario de ingestas y descarga en PDF.
* `/semana`: Estadística semanal de calorías, macronutrientes y actividad.
* `/mes` (o `/resumen`): Reporte mensual, tendencia de peso y PDF.
* `/receta`: Enlace web (válido por 1 hora) a la Calculadora Nutricional.
* `/comidas`: Planilla de comidas precargadas y PDF.
* `/eliminar`: Borra ingestas o actividades registradas por día y momento.
* `/borracomida`: Elimina una comida precargada de tu planilla personal.
* `/planes` (o `/pagar`): Muestra los planes vigentes, precios en Estrellas de Telegram y opciones de cambio de plan.
* `/x` (o `/cancelar`): Cancela cualquier comando u operación en curso.
* `/ayuda` (o `/start`, `/inicio`): Muestra el listado rápido de comandos y el botón para descargar este manual en PDF.
* `/h` (o `/soporte`): **Centro de Ayuda**. Si tenés cupo de IA disponible, responde tus preguntas por texto y audio; si tenés el plan manual sin IA o agotaste tu cupo diario, abre automáticamente un menú interactivo por temas para navegar toda esta guía sin gastar IA.

---

# ⭐ 8. PLANES, CICLO DEL 10 AL 10 Y CUENTA SIN CARGO

## 💳 Planes Vigentes y Límites Diarios de IA

El cupo diario de IA regula fotos (platos, tensiómetros y lectura de códigos de barras), audios, textos libres, calculadora web con IA y consultas con IA en `/h`. Todos los registros manuales (`/menu`, `/actividad`, `/barra`, `/presi`, `*CODIGO` y calculadora manual) son **ilimitados en todos los planes**:

* **Plan Manual Sin IA — 6 meses (`sinia_6m`):** `0` fotos y `0` textos con IA por día (`499 ⭐` por 6 meses). Ideal si preferís cargar tus comidas manualmente, con código de barras o recetas precargadas con un costo mínimo.
* **Plan Básico — 1 mes (`basico_1m`) / 8 meses (`basico_8m`):** Hasta **10 fotos** y **20 textos/audios** con IA por día (`149 ⭐` por 1 mes — sin cargo durante el lanzamiento cumpliendo metas — o `999 ⭐` por 8 meses).
* **Plan Intermedio — 1 mes (`intermedio_1m`) / 7 meses (`intermedio_7m`):** Hasta **20 fotos** y **40 textos/audios** con IA por día (`249 ⭐` por 1 mes o `1499 ⭐` por 7 meses).
* **Plan Premium — 2 meses (`premium_2m`) / 8 meses (`premium_8m`):** Hasta **40 fotos** y **80 textos/audios** con IA por día (`749 ⭐` por 2 meses o `2499 ⭐` por 8 meses).

*Nota:* Si superás tu límite diario de fotos o textos, tu cuenta **no se suspende**: podés seguir cargando comidas y actividades con los comandos manuales y tu cupo de IA se renueva automáticamente al día siguiente.

## 📅 Ciclo de Facturación (Del Día 10 al Día 10)

* **Emisión de factura (Día 5) y vencimiento (Día 10):** El ciclo operativo de suscripción corre del **día 10 de un mes al día 10 del mes siguiente**. Las facturas de renovación o cambio de plan se emiten el **día 5** de cada mes y tenés **5 días de plazo (hasta el día 10)** para abonarlas sin interrupción del servicio.
* **Subir de plan desde el Plan Básico sin cargo:** Si estás usando el Plan Básico sin cargo y querés más capacidad diaria o pasar al plan sin IA, seleccioná el plan deseado en `/planes`. El **día 5** recibirás la factura correspondiente y tendrás hasta el **día 10** para pagarla. Si llega el día 10 y decidís no abonarla, tu cuenta **no se bloquea**: simplemente se cancela el cambio y seguís en tu Plan Básico sin cargo (siempre que cumplas las condiciones de constancia). Si ya tenías el Plan Básico sin cargo y tocás `basico_1m` en `/planes`, el sistema te avisa que ya lo tenés activo sin costo y no te factura.
* **Falta de pago en planes pagos (Día 10):** Si tenés una suscripción paga vencida y llega el **día 10** sin registrar el pago de la factura emitida el día 5, la cuenta pasa a **Estado 3** (pausada) hasta que regularices el abono.

## 🎁 Condiciones del Plan Básico Sin Cargo y Reactivación (Estado 3)

* **Regla de constancia:** Mientras estés en el Plan Básico sin cargo, el sistema audita el **día 5** (evaluando el mes calendario anterior) que hayas registrado **al menos 12 días válidos en la 1.ª quincena (días 1 al 15)** y **al menos 12 días válidos en la 2.ª quincena (días 16 a fin de mes)**, con un promedio calórico realista (entre `1.000` y `4.000 kcal/día`).
* **Avisos preventivos:** El bot te avisa el **día 20** (si te faltan días de la 1.ª quincena) y el **día 2** (antes del cierre del día 5) para que puedas completar registros pendientes a tiempo. Los usuarios nuevos (primeros 30 días desde el alta) tienen perdón automático por falta de días, aunque no por registros fuera de rango calórico.
* **Pérdida del beneficio gratuito y reactivación en 3 tramos (Ciclo 10 al 10):** Si el día 5 no se cumple la constancia requerida, la cuenta pasa a **Estado 3** y se emite la factura de reactivación del Plan Básico alineada al próximo **día 10** según la fecha del mes:
  * **Días 10 al 19 (inicio de ciclo):** `149 ⭐` — habilita el Plan Básico hasta el **día 10 del mes siguiente**.
  * **Días 20 al 29 (mitad de ciclo):** `99 ⭐` — abono prorrateado hasta el **próximo día 10**.
  * **Días 30 al 9 (cierre de ciclo):** `149 ⭐` — abonás el ciclo siguiente por adelantado (hasta el **día 10 del mes subsiguiente**) y **te bonificamos gratis los días que faltan hasta este día 10**.
* Una vez reactivada la cuenta, en el siguiente ciclo podés elegir cualquier otro plan desde `/planes`.