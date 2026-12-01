# 🍏 BIENVENIDO A IA NUTRIBOT

La forma más simple, rápida y segura de llevar el control de tu alimentación.
IA NutriBot funciona 100% dentro de tu chat de Telegram, acompañándote paso a paso para gestionar tus ingestas, actividad física, presión arterial y evolución nutricional sin instalaciones ni contraseñas.

## 🌟 Principales Ventajas

* **Privacidad y Cero Datos Personales:** Se vincula a tu ID de Telegram sin pedir contraseñas, correos electrónicos, DNI ni tarjetas. El alta usa solo tus datos biométricos y podés elegir un apodo.
* **Facilidad Total (Cero instalaciones):** Funciona 100% dentro de Telegram.
* **Carga Inteligente o Manual:** Podés registrar comidas con Inteligencia Artificial (foto, audio o texto) o de forma 100% manual e ilimitada sin gastar IA.
* **Control Integral de Salud y Actividad:** Incluye módulos de actividad física y presión arterial con reportes descargables en PDF.
* **Edad Mínima y Cálculos de Precisión:** Habilitado a partir de los **16 años**. Para mayores de 18 años utiliza fórmulas validadas internacionalmente (método de la Marina de EE.UU. con cuello, cintura y cadera en mujeres). Para jóvenes de 16 y 17 años aplica estándares pediátricos/juveniles de la OMS sin pedir circunferencias.
* **Seguimiento Profesional Integrado:** Podés vincular el ID de Telegram de tu médico o nutricionista al darte de alta (o después desde `/perfil`), o usar el código genérico `123456789` para operar de forma autónoma.

---

# 🍽️ 1. MÉTODOS DE REGISTRO DE INGESTAS

## 📸 A. Ingreso con IA: Foto, Audio o Texto

Cuantos más detalles le des a la IA, más exacto será el cálculo.

* **Por Fotografía:** Enviá una foto directa de tu plato. Te recomendamos acompañarla con una breve descripción en el mismo mensaje (ej: empanadas al horno o fritas, relleno, caseras o compradas, peso si lo conocés).
  * ⚠️ **Nota sobre múltiples fotos:** Si enviás varias fotos juntas en simultáneo (ej: 5 fotos), el bot procesa cada una descontando 5 unidades de tu cupo diario de fotos con IA, pero cada imagen sobrescribe la memoria temporal de confirmación (`pending_items`). **Al tocar Guardar (💾) solo se registrará la última foto analizada.** Si tocás Guardar en carteles anteriores, responderá *"❌ No se encontraron datos para guardar"*. Enviá siempre las fotos de a una y esperá su confirmación.
* **Por Nota de Voz:** Dictá tu comida de forma natural detallando alimentos y porciones. *(Tip: por audio también podés pedirle directamente tu resumen diario, semanal o mensual).*
* **Por Texto Libre:** Escribí lo que comiste de forma coloquial (ej: *"2 huevos revueltos con 1 tostada integral y café con leche"*).

## 🏷️ B. Código de Barras y Empaques

* **Foto al código de barras o comando `/barra`:** Enviá una foto del código de barras (consume 1 foto de IA para leer los números) o ingresá el número manualmente con `/barra [número]` (sin IA, mínimo 4 dígitos, ej: `/barra 7790895000997`). Si figura en la base internacional (Open Food Facts), muestra los valores cada 100 g para que edites el peso exacto consumido.
* **Foto al frente del producto:** Si el código no figura en la base de datos, sacale una foto al frente del envase donde se vea el producto y el peso neto para que la IA lo calcule.

## 🚀 C. Registro Rápido con Comidas Precargadas (`*CODIGO`) — Sin IA

Si repetís comidas con frecuencia, podés guardarlas en tu planilla personal con `/receta` y registrarlas al instante sin gastar IA:
* Enviá un asterisco (`*`) seguido del código de tu comida (ej: `*DESAYUNO`) o con la cantidad de porciones/unidades (ej: `*PIZZA, 1.5` o `*TORTA, 2`).
* El sistema admite hasta **30 comidas precargadas** en tu planilla personal. Si llegás al límite, podés borrar alguna con `/borracomida`.

## ✍️ D. Ingreso Manual de Comidas (`/menu`, `/ingesta` o `/ing`) — Sin IA

Registro 100% manual e ilimitado (ideal cuando alcanzás tu límite diario de IA):
* **Formato:** `/menu Descripción, Peso, Calorías, Proteínas, Grasas, Carbohidratos, Fibras`
* **Datos obligatorios (3):**
  1. **Descripción:** mínimo 10 caracteres.
  2. **Peso en gramos:** entre `1` y `3000 g`.
  3. **Calorías:** entre `0` y `2200 kcal`.
* **Datos opcionales (4):** Proteínas, Grasas, Carbohidratos y Fibras (entre `0` y `300 g` cada uno). Si no los informás, se guardan en `0`. Para saltear uno intermedio, poné `0` o dejá el espacio vacío entre comas.
* **Ejemplos:**
  * Solo obligatorios: `/menu 2 Tostadas con mermelada, 100, 250`
  * Con proteínas: `/menu Pechuga de pollo a la plancha, 200, 330, 62`
  * Completo: `/menu Pechuga con ensalada mixta, 300, 420, 40, 12, 18, 5`
* **Confirmación:** Te permite elegir fecha y momento antes de guardar. En registros manuales no aparece el botón editar (📝); si hay un error, tocá ❌ y volvé a enviar el comando.

## ✏️ E. Edición en la Pantalla de Confirmación

Antes de tocar Guardar (💾), podés cambiar el momento, la fecha (Hoy, Ayer u otra fecha), eliminar un ítem (❌) o editarlo (📝):
* En **comidas con IA:** podés ingresar un nuevo peso en gramos (ej: `150`) o una nueva descripción para que la IA lo recalcule.
* En **códigos de barras:** solo acepta el nuevo peso en gramos.
* En **comidas precargadas (`*CODIGO`):** solo acepta la nueva cantidad de unidades/porciones (ej: `1.5`).
* En **actividad física:** solo acepta un número de calorías entre `100` y `1000`.

---

# 💻 2. LA CALCULADORA NUTRICIONAL WEB (`/receta`)

Enviá el comando `/receta` para recibir un enlace web personal y seguro (**expira en 1 hora**) donde podés calcular y guardar recetas caseras:
* **Código / Nombre:** Clave corta para invocarla luego con `*` (ej: `TORTA`). Si ya existe (ej: `DESAYUNO5`), asigna automáticamente el correlativo siguiente (`DESAYUNO6`) sin sobrescribir la anterior.
* **Descripción:** Usá palabras claras (pollo, carne, integral, etc.) para tus estadísticas.
* **Ingredientes y Cantidades:** Lista detallada con cantidades exactas. **Límite:** máximo **15 ingredientes** (o 1.200 caracteres) por receta.
* **Criterio de División:** Por cantidad de porciones (ej: pizza) o en fracciones de 100 gramos (ej: budín).
* **Opción con IA vs. Manual:** Podés tocar **"Calcular Fila con IA"** (descuenta 1 texto de tu cupo diario) o **"Ingreso Manual de Totales (Sin IA)"** para cargar el peso y los macros a mano sin gastar IA.
* **Consultar tu planilla (`/comidas`):** Muestra todas tus recetas guardadas y permite descargarlas en PDF.

---

# ✏️ 3. CORRECCIONES Y GESTIÓN DE REGISTROS

* **Borrar Ingestas o Actividades (`/eliminar`):** Despliega botones interactivos para elegir primero el **Día** (Hoy, Ayer u otra fecha), luego el **Momento** (Desayuno, Almuerzo, Merienda, Cena o Actividad) y finalmente eliminar los registros uno por uno.
* **Borrar Comidas Precargadas (`/borracomida`):** Muestra tu listado o elimina permanentemente una receta escribiendo `/borracomida [Nombre exacto]`.

---

# 📊 4. INFORMES, ESTADÍSTICAS Y CONTROL

## 📅 A. Reportes Nutricionales

1. **Reporte Diario (`/dia` o `/diario`):**
   * Permite consultar hoy, ayer u otra fecha (también admite el día directo del mes actual, ej: `/dia 5`).
   * Muestra el detalle por comida, balance calórico, macros y permite descargar un **PDF diario**.
2. **Reporte Semanal (`/semana`):**
   * **Automático:** Llega los **martes por la mañana** si la semana anterior (lunes a domingo) cuenta con **al menos 6 días efectivos** de registro y el peso mensual está actualizado.
   * **Manual:** De martes a domingo muestra el avance de la semana en curso; los lunes resume la semana anterior completa.
3. **Reporte Mensual (`/mes` o `/resumen`):**
   * **Automático:** Se emite en PDF los días **20** (corte quincenal parcial del 1 al 14) y los días **5** del mes siguiente (corte final del mes anterior).
   * **Manual:** Despliega botones para elegir el mes (también admite número de mes directo, ej: `/mes 08`).
   * *Restricción de primeros días:* Del **día 1 al 7** no aparece el botón del mes en curso. A partir del día 8 aparece, pero requiere un **mínimo de 10 días efectivos** de registro para generarse (y tener el peso del mes actualizado).

*Nota sobre días válidos:* Para las estadísticas y auditorías, un día se considera válido cuando tiene al menos **2 comidas registradas** (incluyendo al menos 1 principal: Almuerzo o Cena) y supera las **600 kcal**.

## ❤️ B. Reporte de Presión Arterial (`/presi`)

* Para consultar tu promedio mensual y descargar el **PDF detallado día por día**, escribí `/presi [MM]` (ej: `/presi 08` para agosto del año actual) o `/presi [AAAA-MM]` (ej: `/presi 2026-08`).

---

# 🏃‍♂️ 5. SALUD, ACTIVIDAD FÍSICA Y PESO

## ❤️ A. Registro de Presión Arterial

* **Con IA (Foto al tensiómetro):** Enviá una foto de la pantalla de tu tensiómetro digital. La IA lee presión alta (`70–250`), baja (`40–150`) y pulso (`30–220`), y te ofrece botones para **Guardar sin Nota**, **Agregar Nota** o **Cancelar**.
* **Manual sin IA (`/presi`):** Escribí `/presi alta, baja, pulso, nota` (ej: `/presi 120, 80, 70, después de caminar`). El pulso y la nota son opcionales (ej: `/presi 120, 80`).

## 🚴 B. Actividad Física

* **Con IA (Texto o Voz):** Contale al bot qué hiciste indicando **minutos, tipo de ejercicio e intensidad** (ej: *"caminé 50 minutos rápido en el parque"*). La IA estima las calorías y te deja editar el valor antes de guardar.
* **Manual sin IA e Historial (`/actividad`):** Al enviar `/actividad` se abre un menú interactivo con dos opciones:
  1. **Registrar Actividad Manual:** Menú guiado paso a paso que pide **minutos** (`15` a `600`), **calorías quemadas** (`100` a `1000`) y **descripción**.
  2. **Resumen Mensual y PDF:** Muestra el promedio de minutos y calorías diarias del mes (dividido por los días transcurridos o totales del mes) y permite descargar el **PDF** con el detalle día por día. También podés acceder directo con `/actividad mes` o `/actividad 08`.

## ⚖️ C. Actualización Mensual del Peso y Perfil (`/perfil`)

* Desde `/perfil` podés ver tus métricas (TMB, GET, Meta / Peso de Etapa) y editar tus datos mediante botones.
* **Ventana Biométrica (Peso, Altura, Cintura, Cuello, Cadera):** La actualización del peso es requisito mensual para mantener activos los reportes. Por precisión estadística, la edición de datos biométricos está habilitada únicamente entre el **día 25 y el día 5** del mes siguiente (del día 6 al 24 queda bloqueada si ya fue calibrada ese mes). Si actualizás tu peso después del día 24, se toma automáticamente como válido para el mes siguiente.
* **Otros ajustes (sin bloqueo de fecha):** Desde `/perfil` podés cambiar en cualquier momento tu **Ritmo**, **Idioma**, **Nombre/Apodo** y **Profesional** (si volvés a `123456789`, pasás a operar de forma autónoma y se notifica al profesional).

---

# 🔔 6. MONITOREO PROACTIVO Y AVISOS AUTOMÁTICOS

* **Ingestas faltantes:** El bot revisa tus registros dos veces al día: por la mañana (9:00 hs, revisa anteayer y ayer) y por la tarde (18:00 hs, revisa ayer y desayuno/almuerzo de hoy). Si falta alguna comida principal, te envía un recordatorio.
* **Presión semanal:** Todos los lunes por la mañana, si no registraste ninguna toma de presión en los últimos 7 días, te envía un recordatorio preventivo.

---

# 🚀 7. ALTA, REGLAS DE SEGURIDAD Y GLOSARIO DE COMANDOS

## A. Proceso de Alta (`/alta`)

Configuración inicial única y guiada (**edad mínima requerida: 16 años**):
1. **Términos y Condiciones:** Se abren en pantalla para leer y aceptar.
2. **Validación de Profesional:** Ingresá el ID de Telegram de tu médico/nutricionista, o **`123456789`** si usás el bot de forma autónoma.
3. **Datos Básicos:** Nombre o apodo (mínimo 2 caracteres), sexo biológico y fecha de nacimiento (`AAAA-MM-DD`). Si tenés menos de 16 años, el sistema cancela el alta automáticamente.
4. **Medidas Biométricas:** Para mayores de 18 años solicita cintura, cuello y (en mujeres) cadera. Para jóvenes de 16 y 17 años aplica modalidad pediátrica/juvenil OMS sin pedir medidas.
5. **Ritmo del Plan:** Elegís entre **Tranquilo / Lento**, **Moderado** o **Intenso / Rápido**.
6. **Idioma, Nivel de Movimiento Diario, Peso y Altura:** Al elegir el movimiento diario (Ligero, Moderado o Intenso), **no incluyas el deporte/gimnasio**, ya que eso se carga aparte en Actividad Física. Al finalizar recibís tu informe inicial en PDF con tu Peso de Etapa.

## B. Reglas de Seguridad, Topes y Tiempos de Espera

* **Espera entre mensajes (Cooldown):** Debés aguardar **10 segundos** entre un mensaje/foto y el siguiente.
* **Tiempo de espera en menús (Timeout):** Si dejás un menú de confirmación o edición abierto sin responder por más de **3 minutos**, se cancela automáticamente por seguridad.
* **Tiempo de análisis de fotos:** Si la IA demora más de **1 minuto** en analizar una imagen, se cancela automáticamente para que puedas reintentar o cargar por texto/voz.
* **Topes calóricos de seguridad:** Máximo **2.200 kcal** por ingesta individual, máximo **1.000 kcal** por sesión de actividad física y tope anti-spam de **6.000 kcal diarias** acumuladas.
* **Descarga del manual PDF:** Disponible desde `/ayuda` hasta **1 vez por mes**.

## C. Glosario Rápido de Comandos

* `/alta`: Registro inicial y configuración biométrica (a partir de 16 años).
* `/perfil`: Ver y actualizar peso, medidas, ritmo, idioma, nombre y profesional.
* `/menu` (o `/ingesta`, `/ing`): Carga manual de comidas sin IA.
* `/barra`: Carga manual por código de barras numérico (sin IA).
* `/actividad`: Menú para carga manual de ejercicio o resumen mensual con PDF.
* `/presi`: Carga manual de presión arterial o consulta mensual con PDF.
* `/dia` (o `/diario`): Resumen del día y descarga en PDF.
* `/semana`: Resumen semanal de calorías, macros y actividad.
* `/mes` (o `/resumen`): Resumen mensual, variación estimada de peso y PDF.
* `/receta`: Enlace web (1 hora) a la Calculadora Nutricional.
* `/comidas`: Listado de tus comidas precargadas y PDF.
* `/eliminar`: Borra ingestas o actividades registradas por día y momento.
* `/borracomida`: Elimina una comida precargada de tu planilla personal.
* `/planes` (o `/pagar`): Muestra los planes vigentes, precios en Estrellas de Telegram y opciones de renovación.
* `/x` (o `/cancelar`): Cancela cualquier operación o comando en curso.
* `/ayuda` (o `/start`, `/inicio`): Muestra la guía rápida de comandos y el botón para descargar el manual en PDF.
* `/h` (o `/soporte`): **Asistente de soporte técnico con IA** (responde en texto, y también en voz si consultás por audio). Podés escribir `/h tu pregunta` directo o enviar `/h` solo para consultar por audio.

---

# ⭐ 8. PLANES, LÍMITES DIARIOS DE IA Y CUENTA GRATUITA (ESTADO 3)

## A. Límites Diarios de Inteligencia Artificial

El cupo diario regula fotos (platos, tensiómetros, fotos de códigos de barras), audios, textos libres, calculadora web con IA y consultas al soporte `/h`:
* **Plan Básico Sin IA:** `0` fotos y `0` textos con IA por día. Todos los registros manuales (`/menu`, `/actividad`, `/barra`, `/presi`, `*CODIGO` y calculadora manual) son ilimitados.
* **Plan Básico:** Hasta **10 fotos** y **20 textos/audios** con IA por día.
* **Plan Intermedio:** Hasta **20 fotos** y **40 textos/audios** con IA por día.
* **Plan Premium:** Hasta **40 fotos** y **80 textos/audios** con IA por día.

*Nota:* Las consultas a `/h` o `/soporte` descuentan del cupo diario de textos. Los precios vigentes y promociones se consultan en `/planes`. La facturación automática mensual se emite el **día 5 de cada mes** según el plan preferido elegido.

## B. Constancia en Prueba Gratuita y Reactivación (Estado 3)

* Para mantener el beneficio gratuito con IA, el sistema audita el **día 5** (sobre el mes anterior) que tengas al menos **12 días válidos en la 1.ª quincena (días 1 al 15)** y **12 días válidos en la 2.ª quincena (días 16 a fin de mes)**, además de un promedio calórico realista (entre `1.000` y `4.000 kcal/día`). El sistema envía preavisos preventivos el **día 20** (si te faltan días de la 1.ª quincena) y el **día 2** (antes del cierre del día 5). Los usuarios nuevos (primeros 30 días desde el alta) tienen perdón automático por falta de días, pero no por registros irreales.
* Si la cuenta pasa a **Estado 3** (período de prueba finalizado), podés reactivar el **Plan Básico** con IA en 3 tramos según el día del mes:
  * **Días 1 al 10:** `149 ⭐` (mes completo en curso).
  * **Días 11 al 20:** `99 ⭐` (prorrateo hasta fin de mes).
  * **Días 21 a fin de mes:** `149 ⭐` (abonás el mes siguiente por adelantado y se te bonifican gratis los días restantes del mes actual).
* El proximo mes podes seleccionar el plan que mejor se adapte a tu forma de registro.
