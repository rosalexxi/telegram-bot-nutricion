# 🩺 ECOSISTEMA DE SUPERVISIÓN CLÍNICA (PROFESIONALES)

*Documento Confidencial y Exclusivo para Profesionales de la Salud*

**IA NutriBot** convierte el teléfono del paciente en un diario alimentario automatizado dentro de Telegram y te entrega un panel de control consolidado sin instalar software externo, sin mantener planillas manuales y sin exponer jamás tu número de teléfono personal. La Inteligencia Artificial absorbe la carga operativa de calcular comidas, actividades y promedios, para que puedas enfocarte exclusivamente en la evaluación y la toma de decisiones clínicas.

## 🌟 Propuesta de Valor y Beneficios Clave

* **Supremacía Clínica Absoluta:** La IA asiste en el cálculo diario, pero tu criterio rige el sistema. Cualquier meta calórica (GET), tope de macronutrientes (proteínas, carbohidratos o grasas) o peso de etapa que configures para un paciente reemplaza automáticamente a las fórmulas estándar del bot y queda reflejado en sus reportes mensuales.
* **Blindaje Total de tu Teléfono y Descanso:** Para vincular pacientes solo compartís un número de identificación interno (ID) que no tiene ninguna relación con tu línea telefónica. Ningún paciente podrá llamarte, ver tu número, agregarte a WhatsApp ni abrir un chat privado con vos a partir de ese código.
* **Comunicación 100% Unidireccional:** Podés enviar indicaciones médicas particulares a un paciente o comunicados globales a toda tu cartera directamente desde el bot, con la certeza de que el paciente jamás podrá responder esos mensajes. Si el paciente intenta escribir algo en su chat, el bot lo procesará únicamente como un registro nutricional propio.
* **Monitoreo Pasivo y Alertas Tempranas:** Contás con un escáner en vivo de tu cartera para detectar desvíos o inactividad, además de alertas automáticas con copia del PDF cuando un paciente se desvía de su rango calórico en el cierre mensual.
* **Documentación Lista para Obras Sociales y Prepagas:** Generá en segundos un resumen de historia clínica (epicrisis) con evolución de peso, tabla de promedios mensuales y presión arterial en formato editable compatible con Microsoft Word, listo para agregar tu membrete y firmar.

## 🔑 Alta como Profesional, Vinculación y Baja de Pacientes

### A. Cómo habilitar tu cuenta profesional (`/registrar`)
1. **Enviá tu solicitud:** Escribí `/registrar` seguido de tu nombre y apellido completo (mínimo 10 caracteres). Ejemplo: `/registrar Dra. Laura Gómez`.
2. **Validación del Administrador:** El sistema remite tus datos y tu ID interno de Telegram al administrador para habilitar tu perfil y especialidad en el panel de supervisión clínica.
3. **Tu ID de Profesional:** Una vez habilitado, recibirás tu código numérico interno (ID) para compartir con tus pacientes.

### B. Cómo se vincula un paciente a tu cartera
1. **Ingreso del ID en el alta del paciente:** Cuando un paciente inicia su registro con `/alta` (o actualiza su ficha desde `/perfil`), ingresa tu ID de Profesional.
2. **Notificación instantánea con Aceptar o Rechazar:** Recibirás un aviso automático en tu Telegram con el nombre/apodo del paciente, su ID, peso inicial y altura, acompañado de dos botones: **Aceptar Paciente** o **Rechazar**.
3. **Configuración automática al aceptar:** Al tocar **Aceptar Paciente**, el usuario queda vinculado confidencialmente a tu panel, recibe confirmación en su chat y el sistema genera automáticamente sus valores clínicos iniciales para el mes en curso. Si decidís rechazar la solicitud, el paciente continúa operando de forma autónoma sin vinculación.

### C. Cómo desvincular un paciente de tu cartera (`/baja`)
1. **Desplegá tu lista:** Enviá `/baja` y el bot te mostrará un botón por cada paciente activo.
2. **Confirmación de seguridad:** Al seleccionar al paciente, el sistema te pedirá confirmar si estás seguro de desvincularlo.
3. **Baja inmediata:** Al confirmar, el paciente es removido de tu panel, vuelve automáticamente al modo autónomo (ID genérico `123456789`) conservando intacto su historial, y recibe un aviso cordial informándole que finalizó la supervisión clínica.

## 🎛️ Control Clínico, Metas y Alertas

### A. Personalización de Metas Clínicas (`/valores`)
* **Selección de paciente:** Despliega botones interactivos con todos tus pacientes activos (nombre e ID).
* **Visualización completa del período:** Verás en pantalla sus valores actuales del mes: TMB, GET, Peso de Etapa y los rangos mínimo-máximo de Calorías, Proteínas, Hidratos de Carbono y Grasas.
* **Parámetros editables desde el panel:** Mediante botones táctiles podés modificar directamente **Calorías / GET**, **Proteínas**, **Carbohidratos**, **Grasas** (ingresando un valor máximo o un rango `mín-máx`) y **Peso de Etapa** (en kg). Si ingresás un solo valor, el sistema ajusta el límite mínimo automáticamente.
* **Impacto inmediato en reportes:** Una vez guardado un valor personalizado, los reportes del paciente indican expresamente que las metas fueron revisadas y aprobadas por su profesional a cargo. Si no personalizás ningún valor, el sistema opera con sus fórmulas estándar (Marina de EE.UU. y Katch-McArdle/Mifflin en adultos, u OMS en menores de 18 años).

### B. Escáner en Vivo de Desvíos e Inactividad (`/alertas`)
Enviando `/alertas`, el sistema audita en tiempo real los registros del mes en curso de toda tu cartera y reporta únicamente a los pacientes que requieren atención:
* **Exceso calórico:** Balance neto diario promedio superior al máximo calórico establecido.
* **Déficit excesivo:** Balance neto diario promedio inferior al mínimo calórico establecido.
* **Inactividad o falta de registros:** Pacientes sin cargas pasado el día 5 del mes, o con menos de 3 días registrados pasado el día 10.
* **Alertas automáticas en cierres mensuales:** Además del escáner manual, cada vez que se genera el reporte mensual de un paciente vinculado y su balance neto queda fuera del rango configurado, recibís una alerta automática en tu Telegram con copia de su informe PDF.

## 📋 Gestión de Cartera, Reportes y Comunicación

### A. Historial Consolidado y Detalle en Consulta (`/pacientes`)
* **Vista general (`/pacientes`):** Muestra en pantalla el último peso, la última medición de presión arterial y el promedio calórico actual de cada paciente, y adjunta un **Reporte Clínico Consolidado en PDF** con los promedios diarios mensuales de los últimos 6 meses de toda tu cartera.
* **Detalle en consulta (`/pacientes ID`):** Escribiendo `/pacientes` seguido del ID del paciente (ejemplo: `/pacientes 55123456`), recibís en pantalla el detalle exacto de sus comidas y actividades de los últimos 3 días registrados, junto con el archivo PDF mensual de sus mediciones de presión arterial.

### B. Auditoría y Envío de Informe Individual (`/informe`)
1. **Previsualización clínica:** Al elegir al paciente de la lista, ves en pantalla sus promedios actuales (calorías consumidas, quemadas, balance neto y macronutrientes).
2. **Decisión de envío:** Podés elegir entre **Enviar Directamente**, **Escribir Nota y Enviar** (para adjuntar una observación médica unidireccional junto al PDF) o **Cancelar**.

### C. Envío de Mensajes Unidireccionales (`/nota` y `/anuncio`)
* **Mensaje particular (`/nota`):** Despliega tu lista de pacientes activos. Al elegir uno y escribir tu indicación o ajuste de dieta, el bot se lo entrega identificado con tu especialidad, sin posibilidad de respuesta.
* **Mensaje global (`/anuncio`):** Escribiendo `/anuncio` seguido de tu texto (ejemplo: `/anuncio El consultorio permanecerá cerrado la próxima semana`), el bot envía el aviso simultáneamente a todos tus pacientes activos, también sin posibilidad de respuesta.

## 📄 Documentación Clínica y Manuales

* **Exportación de Historia Clínica / Epicrisis (`/epicrisis` o `/obrasocial`):** Seleccionás un paciente y el sistema genera un documento formal con datos del paciente, evolución de peso, tabla de promedios nutricionales de los últimos 6 meses y control de presión arterial. Se descarga en formato editable (`.html` / compatible con Microsoft Word, Google Docs y LibreOffice Writer) listo para agregar tu membrete y firmar.
* **Guía Rápida y PDF (`/manual`):** Muestra el resumen de comandos exclusivos para profesionales y te adjunta la versión en PDF (`profesional.pdf`).
* **Centro de Ayuda Interactivo (`/h` o `/soporte`):** Abre este manual completo organizado por secciones y subsecciones navegables por botones.

## 📌 Glosario Rápido de Comandos Profesionales

* `/registrar [Nombre y Apellido]`: Solicita el alta como profesional autorizado (mínimo 10 caracteres).
* `/valores`: Consulta metas del mes y edita Calorías/GET, Proteínas, Carbohidratos, Grasas y Peso de Etapa.
* `/alertas`: Escáner en vivo de la cartera: reporta solo pacientes con desvíos calóricos o inactividad.
* `/pacientes`: Resumen y PDF consolidado de 6 meses. Con ID (`/pacientes ID`): últimos 3 días + PDF de presión.
* `/informe`: Previsualiza el mes actual de un paciente y envía su PDF (directo o con nota médica).
* `/nota`: Envía una indicación particular unidireccional a un paciente (no puede responderla).
* `/anuncio [texto]`: Envía un mensaje global unidireccional a todos los pacientes activos.
* `/epicrisis` (o `/obrasocial`): Genera historia clínica editable compatible con Word con evolución de peso, macros y presión.
* `/baja`: Menú interactivo con confirmación para desvincular a un paciente de tu cartera.
* `/manual`: Muestra la guía rápida en pantalla y envía el manual operativo profesional en PDF.
* `/h` (o `/soporte`): Abre este centro de ayuda interactivo por menú.

---

# 🍏 GUÍA INTEGRAL DE USUARIO (FUNCIONAMIENTO DEL PACIENTE)

*Referencia completa sobre cómo operan los pacientes en IA NutriBot dentro de Telegram.*

## 🌟 Principales Ventajas y Advertencia Legal

* **Naturaleza de la herramienta:** IA NutriBot es un asistente de registro y cálculo cuantitativo automatizado. No posee valor médico ni prescribe dietas; todo seguimiento clínico corresponde al profesional matriculado.
* **Privacidad y Cero Datos Personales:** Se vincula al ID de Telegram sin pedir contraseñas, correos electrónicos, DNI ni tarjetas. El alta usa solo datos biométricos y admite apodo.
* **Facilidad Total (Cero instalaciones):** Funciona 100% dentro de Telegram (celular, Web o Desktop).
* **Carga Inteligente o Manual:** Permite registrar comidas con IA (foto, audio o texto) o de forma 100% manual e ilimitada sin gastar IA.
* **Cálculos de Precisión:** Para mayores de 18 años utiliza fórmulas validadas internacionalmente (método de la Marina de los Estados Unidos con cuello, cintura y cadera en mujeres + Katch-McArdle/Mifflin). Para menores de 18 años aplica estándares pediátricos/juveniles de la OMS sin pedir circunferencias.

## 🚀 1. Proceso de Alta del Paciente (`/alta`)

1. **Términos y Condiciones:** Se abren en pantalla para leer y aceptar.
2. **Validación de Profesional:** Ingresá el ID de Telegram del profesional asignado, o **`123456789`** para operar de forma autónoma.
3. **Datos Básicos:** Nombre o apodo (mínimo 2 caracteres), sexo biológico y fecha de nacimiento (`AAAA-MM-DD`).
4. **Medidas Biométricas:** Para mayores de 18 años solicita cintura, cuello y (en mujeres) cadera en cm. Para menores de 18 años activa modalidad pediátrica OMS sin medidas.
5. **Ritmo del Plan:** Elegís entre **Tranquilo / Lento**, **Moderado** o **Intenso / Rápido**.
6. **Idioma, Nivel de Movimiento Diario, Peso y Altura:** Al elegir el movimiento diario (Ligero, Moderado o Intenso), **no se incluye el deporte/gimnasio**, ya que eso se carga aparte en Actividad Física. Al finalizar recibe su informe inicial en PDF con su Peso de Etapa.

## 🍽️ 2. Métodos de Registro de Ingestas

### A. Ingreso con IA: Foto, Audio o Texto
* **Por Fotografía:** Foto directa del plato (recomendado acompañarla con breve descripción en el mismo mensaje, ej: al horno o fritas, relleno, peso).
  * ⚠️ **Múltiples fotos:** Deben enviarse de a una y tocar Guardar (💾) antes de mandar la siguiente. Si se envían varias juntas, cada una descuenta del cupo diario pero sobrescribe la memoria temporal (`pending_items`), guardándose solo la última.
* **Por Nota de Voz:** Dictado natural detallando alimentos y porciones. *(Por audio también se pueden pedir directamente los resúmenes diario, semanal o mensual).*
* **Por Texto Libre:** Descripción coloquial (ej: *"2 huevos revueltos con 1 tostada integral y café con leche"*).

### B. Código de Barras y Empaques
* **Foto al código o comando `/barra`:** Foto al código de barras (consume 1 foto IA) o ingreso manual con `/barra [número]` (sin IA, mínimo 4 dígitos, ej: `/barra 7790895000997`). Si figura en Open Food Facts, muestra los valores cada 100 g para editar el peso consumido.
* **Foto al frente del envase:** Si el código no figura en la base internacional, foto al frente del paquete donde se vea producto y peso neto para cálculo por IA.

### C. Registro Rápido con Comidas Precargadas (`*CODIGO`) — Sin IA
* Enviá `*CODIGO` o `*CODIGO, CANTIDAD` (ej: `*DESAYUNO` o `*PIZZA, 1.5`).
* Admite hasta **30 comidas precargadas** por usuario.

### D. Ingreso Manual de Comidas (`/menu`, `/ingesta` o `/ing`) — Sin IA
* **Formato:** `/menu Descripción, Peso, Calorías, Proteínas, Grasas, Carbohidratos, Fibras`
* **Obligatorios (3):** Descripción (mín. 10 caracteres), Peso (`1` a `3000 g`) y Calorías (`0` a `2200 kcal`).
* **Opcionales (4):** Proteínas, Grasas, Carbohidratos y Fibras (`0` a `300 g` cada uno, por defecto `0`; para saltear uno intermedio poner `0` o dejar vacío entre comas).
* **Ejemplos:** `/menu 2 Tostadas con mermelada, 100, 250` | `/menu Pechuga de pollo a la plancha, 200, 330, 62`
* No tiene botón editar (📝); si hay error, se cancela (❌) y se vuelve a enviar.

### E. Edición en la Pantalla de Confirmación (📝)
* **Comidas con IA:** permite cambiar peso en gramos o ingresar una nueva descripción para recalcular.
* **Códigos de barras:** solo acepta el nuevo peso en gramos.
* **Comidas precargadas (`*CODIGO`):** solo acepta la nueva cantidad de unidades/porciones.
* **Actividad física:** solo acepta calorías entre `100` y `1000`.

## 💻 3. La Calculadora Nutricional Web (`/receta`)

* Enlace web personal y seguro (**expira en 1 hora**).
* **Código / Nombre:** Clave corta para invocarla con `*`. Si ya existe (ej: `DESAYUNO5`), asigna automáticamente el correlativo siguiente (`DESAYUNO6`) sin sobrescribir la anterior.
* **Ingredientes y Cantidades:** Máximo **15 ingredientes** (o 1.200 caracteres) por receta.
* **Criterio de División:** Por cantidad de porciones o por fracciones de 100 gramos.
* **Modo IA vs. Manual:** Permite calcular con IA o usar **"Ingreso Manual de Totales (Sin IA)"** sin gastar cupo diario.
* **Gestión (`/comidas` y `/borracomida`):** `/comidas` muestra el listado y descarga el PDF; `/borracomida [Nombre]` elimina una receta.

## ✏️ 4. Correcciones y Gestión de Registros

* **Borrar Ingestas o Actividades (`/eliminar`):** Menú interactivo por **Día** (Hoy, Ayer u otra fecha) y **Momento** (Desayuno, Almuerzo, Merienda, Cena o Actividad) para borrar registros uno por uno.
* **Borrar Comidas Precargadas (`/borracomida`):** Lista o elimina recetas guardadas.

## 📊 5. Informes, Estadísticas y Reglas de Días Válidos

* **Qué es un día válido:** Jornada que tiene al menos **2 comidas registradas** (incluyendo obligatoriamente Almuerzo o Cena) y supera las **600 kcal**. Los días vacíos se omiten para no distorsionar promedios.
* **Reporte Diario (`/dia` o `/diario`):** Consulta hoy, ayer u otra fecha (admite día directo, ej: `/dia 5`), detalle por comida, macros y descarga en **PDF**.
* **Reporte Semanal (`/semana`):**
  * *Automático:* Llega los **martes por la mañana** si la semana previa (lunes a domingo) tiene **al menos 6 días efectivos** y el peso mensual actualizado.
  * *Manual:* De martes a domingo muestra la semana en curso; los lunes resume la semana anterior completa.
* **Reporte Mensual (`/mes` o `/resumen`):**
  * *Automático:* Se emite en PDF los días **20** (corte parcial del 1 al 14) y los días **5** del mes siguiente (cierre final del mes anterior).
  * *Manual:* Del **día 1 al 7** no aparece el botón del mes en curso. Desde el día 8 aparece, pero exige un **mínimo de 10 días efectivos** (admite mes directo, ej: `/mes 08`).

## 🏃‍♂️ 6. Salud, Actividad Física y Peso

* **Presión Arterial (`/presi` y Foto):**
  * *Con IA:* Foto a la pantalla del tensiómetro digital (alta `70–250`, baja `40–150`, pulso `30–220`) con opciones Guardar sin Nota, Agregar Nota o Cancelar.
  * *Manual:* `/presi alta, baja, pulso, nota` (ej: `/presi 120, 80, 70, después de caminar`).
  * *Reporte mensual:* `/presi 08` o `/presi 2026-08` muestra promedios y descarga el PDF.
* **Actividad Física (`/actividad` y Texto/Voz):**
  * *Con IA:* Texto o audio indicando minutos, ejercicio e intensidad (máx. `1000 kcal`).
  * *Manual e Historial (`/actividad`):* Menú con **Registrar Actividad Manual** (minutos `15–600`, calorías `100–1000`, descripción) y **Resumen Mensual y PDF** (también `/actividad mes` o `/actividad 08`).
* **Actualización Mensual del Peso y Perfil (`/perfil`):**
  * Requisito mensual para mantener activos los reportes.
  * **Ventana Biométrica (Peso, Altura, Cintura, Cuello, Cadera):** Habilitada únicamente entre el **día 25 y el día 5** del mes siguiente (del día 6 al 24 queda bloqueada si ya fue calibrada ese mes). Si se carga después del día 24, vale para el ciclo siguiente.
  * **Ajustes libres (sin bloqueo de fecha):** Ritmo, Idioma, Nombre/Apodo y Profesional.

## 🔔 7. Monitoreo Proactivo y Seguridad

* **Avisos de ingestas faltantes:** Revisión automática dos veces al día (9:00 hs sobre anteayer/ayer y 18:00 hs sobre ayer y desayuno/almuerzo de hoy).
* **Recordatorio de presión:** Lunes por la mañana si no hubo registros en los últimos 7 días.
* **Topes y tiempos de espera:** Cooldown de **10 segundos** entre mensajes/fotos; timeout de **3 minutos** en menús abiertos; timeout de **1 minuto** en análisis de fotos; topes de **2.200 kcal/ingesta**, **1.000 kcal/actividad** y **6.000 kcal/día**; descarga del manual PDF limitada a **1 vez por mes**.

## ⭐ 8. Planes, Límites Diarios de IA y Estado 3

* **Plan Básico Sin IA:** `0` fotos y `0` textos IA por día. Registros manuales ilimitados.
* **Plan Básico:** Hasta **10 fotos** y **20 textos/audios** con IA por día.
* **Plan Intermedio:** Hasta **20 fotos** y **40 textos/audios** con IA por día.
* **Plan Premium:** Hasta **40 fotos** y **80 textos/audios** con IA por día.
* Los precios vigentes se consultan en `/planes` (o `/pagar`). Facturación automática el **día 1 de cada mes**.
* **Estado 3 (fin de prueba gratuita):** Auditoría el día 20 exige mínimo 20 días válidos en los últimos 30 días y promedio calórico entre `1.000` y `4.000 kcal/día` (los usuarios nuevos tienen perdón por días en los primeros 30 días desde el alta, pero no por registros irreales). Reactivación Plan Básico: días 1–10 (`149 ⭐`), días 11–20 (`99 ⭐`), días 21 a fin de mes (`149 ⭐` mes siguiente + días restantes bonificados)[cite: 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27].