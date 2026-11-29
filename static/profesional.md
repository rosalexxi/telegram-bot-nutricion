# IA NutriBot: Ecosistema de Supervisión Clínica y Gestión Automatizada

*Documento Confidencial y Exclusivo para Profesionales de la Salud*

**IA NutriBot** es una plataforma de asistencia nutricional con Inteligencia Artificial que opera de forma nativa dentro de Telegram. Convierte el smartphone del paciente en un diario alimentario automatizado y le entrega al profesional un panel de control clínico directo, eliminando planillas manuales y consultas informales por WhatsApp.

### 1. Propuesta de Valor y Beneficios Clave

* **Supremacía Clínica Absoluta:** La IA asiste en el cálculo, pero el criterio del profesional rige el sistema. Los valores clínicos configurados por el profesional reemplazan automáticamente a las fórmulas estándar del bot en los reportes del paciente.
* **Comunicación Unidireccional:** Permite enviar indicaciones médicas directas (`/nota`) o anuncios masivos (`/anuncio`) al teléfono del paciente sin abrir un canal de respuestas informales.
* **Monitoreo Pasivo y Alertas Tempranas:** El bot audita los balances netos de sus pacientes. Si en el cierre mensual un paciente presenta exceso o déficit respecto a sus rangos, el sistema envía una alerta automática con copia del informe PDF al profesional. Además, puede ejecutar un escáner en vivo en cualquier momento con `/alertas`.
* **Documentación Oficial (Epicrisis):** Genera resúmenes de historia clínica editables en formato Markdown (`.md`, compatible con Microsoft Word) listos para agregar membrete, firmar y presentar ante obras sociales o prepagas.

### 2. Alta de Profesionales y Vinculación de Pacientes

* **Registro como Profesional:** Para solicitar la autorización de su cuenta en el panel clínico, envíe el comando `/registrar [Nombre y Apellido completo]` (mínimo 10 caracteres). La solicitud llega automáticamente al administrador para habilitar su acceso.
* **Vinculación de Pacientes:** Cuando un paciente se da de alta con `/alta` (o actualiza su profesional en `/perfil`), ingresa el **ID de Telegram del profesional**. Usted recibirá una notificación instantánea con sus datos iniciales (peso, altura) y botones para **Aceptar o Rechazar** la supervisión. Al aceptar, el sistema genera los valores clínicos base del mes actual y vincula al paciente de forma confidencial.

---

### 3. Glosario de Comandos Profesionales (Quick Reference)

* **`/registrar [Nombre y Apellido]`**: Envía la solicitud de alta como profesional autorizado al administrador (requiere mínimo 10 caracteres).
* **`/valores`**: Despliega su lista de pacientes para consultar las metas actuales del mes (TMB, GET, Peso de Etapa y rangos de Calorías, Proteínas, Hidratos y Grasas) y modificar manualmente mediante botones: **Calorías/GET**, **Proteínas** y **Peso de Etapa**.
* **`/alertas`**: Ejecuta un escáner en vivo sobre toda su cartera y reporta únicamente a los pacientes con desvíos (exceso calórico, déficit excesivo o inactividad).
* **`/pacientes`**: Muestra el listado de pacientes activos (último peso, presión y promedio calórico) y genera un **PDF consolidado** con el historial de promedios de los últimos 6 meses.
* **`/informe`**: Previsualiza los promedios del mes actual de un paciente y permite reenviarle su reporte mensual en PDF de forma directa o adjuntando una observación médica.
* **`/nota`**: Menú interactivo por paciente para enviar indicaciones o correcciones de dieta de forma unidireccional.
* **`/anuncio [mensaje]`**: Envía un mensaje masivo a todos sus pacientes activos simultáneamente (ej: `/anuncio El consultorio permanecerá cerrado la próxima semana.`).
* **`/epicrisis`** (o **`/obrasocial`**): Genera un resumen de historia clínica editable en formato `.md` (compatible con Word) para presentar ante prepagas y obras sociales.
* **`/manual`** (o **`/documentacion`**): Muestra esta guía de comandos en pantalla y adjunta el manual operativo completo para profesionales en PDF.

---

# 🍏 GUÍA DE USUARIO — IA NUTRIBOT (Referencia para Pacientes)

Asistente nutricional con Inteligencia Artificial que funciona 100% dentro de Telegram, sin instalaciones, contraseñas, correos, DNI ni tarjetas.

## 🌟 Principales Ventajas
* **Privacidad:** Registro anónimo vinculado solo al ID de Telegram y datos biométricos (puede usarse un apodo).
* **Carga Inteligente o Manual:** Calcula calorías, proteínas, hidratos, grasas y fibras desde foto, audio o texto, o permite carga manual ilimitada sin IA.
* **Salud y Actividad:** Registro de actividad física y presión arterial con reportes en PDF.
* **Cálculos de Precisión:** Método Marina de EE.UU. para mayores de 18 años (cuello, cintura y cadera en mujeres) y estándares OMS pediátricos para menores de 18 años (sin circunferencias).

# 🍽️ 1. MÉTODOS DE REGISTRO DE INGESTAS

* **Con IA (Foto, Audio o Texto):** Enviar foto del plato (ideal con breve descripción), nota de voz o texto libre.
  * ⚠️ *Múltiples fotos:* Enviar siempre de a una. Si se envían varias juntas, cada una descuenta del cupo diario pero sobrescribe la memoria temporal (`pending_items`), guardándose solo la última al tocar 💾.
* **Código de Barras y Empaques:** Foto al código (con IA) o `/barra [número]` (sin IA, mín. 4 dígitos). Si no figura en la base internacional, enviar foto del frente del envase con peso neto para análisis por IA.
* **Comidas Precargadas (`*CODIGO`) — Sin IA:** Enviar `*CODIGO` o `*CODIGO, CANTIDAD` (ej: `*PIZZA, 1.5`). Máximo **30 comidas precargadas** por usuario.
* **Ingreso Manual (`/menu`, `/ingesta` o `/ing`) — Sin IA:** De 3 a 7 datos separados por coma: `/menu Descripción, Peso, Calorías, Proteínas, Grasas, Carbohidratos, Fibras`.
  * Obligatorios: Descripción (mín. 10 caracteres), Peso (`1–3000 g`) y Calorías (`0–2200 kcal`). Opcionales: macros (`0–300 g`, por defecto `0`). Sin botón editar (📝): si hay error, tocar ❌ y reenviar.
* **Edición en confirmación (📝):** En comidas con IA acepta peso o nueva descripción; en código de barras solo peso en gramos; en precargadas solo unidades; en actividad solo calorías (`100–1000`).

# 💻 2. CALCULADORA NUTRICIONAL WEB (`/receta`)

* Enlace web personal válido por **1 hora**.
* Máximo **15 ingredientes** (o 1.200 caracteres) por receta y máximo **30 recetas guardadas** en la planilla personal.
* División por porciones o por 100 g. Si el código ya existe (ej: `DESAYUNO5`), asigna correlativo automático (`DESAYUNO6`).
* Incluye botón **"Ingreso Manual de Totales (Sin IA)"** para cargar valores sin gastar cupo de IA.
* `/comidas` muestra la planilla guardada y descarga el PDF.

# ✏️ 3. CORRECCIONES Y GESTIÓN
* `/eliminar`: Borra ingestas o actividades por Día y Momento uno por uno.
* `/borracomida`: Elimina permanentemente una comida precargada (`/borracomida [Nombre]`).

# 📊 4. INFORMES Y ESTADÍSTICAS
* **Diario (`/dia` o `/diario`):** Detalle por comida + PDF (acepta día directo del mes actual, ej: `/dia 5`).
* **Semanal (`/semana`):**
  * *Automático:* Martes por la mañana si la semana previa tiene **al menos 6 días efectivos** y peso mensual actualizado.
  * *Manual:* Martes a domingo muestra semana en curso; lunes resume semana anterior completa.
* **Mensual (`/mes` o `/resumen`):**
  * *Automático:* Días 20 (parcial del 1 al 14) y 5 del mes siguiente (cierre del mes anterior).
  * *Manual:* Del día 1 al 7 no aparece el botón del mes actual. Desde el día 8 aparece, pero exige **mínimo 10 días efectivos** (acepta mes directo, ej: `/mes 08`).
* **Presión Arterial (`/presi`):** Carga manual (`/presi 120, 80, 70, nota`) o consulta mensual (`/presi 08` o `/presi 2026-08`) con PDF.
* *(También se pueden pedir resúmenes diario, semanal y mensual por nota de voz).*

# 🏃‍♂️ 5. SALUD, ACTIVIDAD FÍSICA Y PESO
* **Presión por foto:** Foto al tensiómetro digital (alta `70–250`, baja `40–150`, pulso `30–220`) con opción de Guardar, Agregar Nota o Cancelar.
* **Actividad Física:**
  * *Con IA:* Texto o audio indicando minutos, ejercicio e intensidad (máx. `1000 kcal` por registro).
  * *Manual e Historial (`/actividad`):* Abre menú con **Registrar Actividad Manual** (minutos `15–600`, calorías `100–1000`, descripción) y **Resumen Mensual y PDF** (también `/actividad mes` o `/actividad 08`).
* **Actualización Mensual del Peso (`/perfil`):** Habilitada para datos biométricos únicamente entre el **día 25 y el día 5** del mes siguiente (del 6 al 24 queda bloqueada si ya fue calibrada ese mes). Ritmo, Idioma, Nombre y Profesional se editan en cualquier momento.

# 🔔 6. MONITOREO PROACTIVO
* **Ingestas faltantes:** Revisa dos veces al día (9:00 hs y 18:00 hs) y avisa si falta alguna comida principal en las últimas 48 horas.
* **Presión semanal:** Lunes por la mañana si no hubo mediciones en los últimos 7 días.

# 🚀 7. ALTA, TOPES Y COMANDOS PRINCIPALES
* **Alta (`/alta`):** Aceptar términos, ingresar ID de profesional (o `123456789`), apodo, sexo, fecha de nacimiento (`AAAA-MM-DD`), medidas (mayores de 18), ritmo (**Tranquilo / Lento**, **Moderado** o **Intenso / Rápido**), idioma, actividad laboral diaria (sin deporte), peso y altura.
* **Seguridad y Tiempos:** Cooldown de **10 segundos** entre mensajes/fotos; timeout de **3 minutos** en menús pendientes; timeout de **1 minuto** en análisis de fotos; topes de **2.200 kcal/ingesta**, **1.000 kcal/actividad** y **6.000 kcal/día**; descarga del manual PDF limitada a **1 vez por mes**.
* **Ayuda vs. Soporte:** `/ayuda` (o `/start`, `/inicio`) muestra la guía estática y el botón del manual PDF. `/h` (o `/soporte`) activa el **asistente virtual con IA** (texto o voz; descuenta del cupo diario de textos).

# ⭐ 8. PLANES, LÍMITES DIARIOS DE IA Y ESTADO 3
* **Plan Free (Sin IA):** 0 fotos / 0 textos IA por día. Registros manuales ilimitados.
* **Plan Básico:** 10 fotos y 20 textos/audios por día.
* **Plan Intermedio:** 20 fotos y 40 textos/audios por día.
* **Plan Premium:** 40 fotos y 80 textos/audios por día.
* Los precios vigentes se consultan en `/planes` (o `/pagar`). Facturación automática el día 1 de cada mes.
* **Estado 3 (fin de prueba gratuita):** Auditoría el día 20 exige mínimo 20 días válidos (≥2 comidas con 1 principal y ≥600 kcal/día) y promedio entre 1.000 y 4.000 kcal (perdón por días en primeros 30 días de alta). Reactivación Plan Básico: días 1–10 (`149 ⭐`), días 11–20 (`99 ⭐`), días 21 a fin de mes (`149 ⭐` mes siguiente + días restantes bonificados).