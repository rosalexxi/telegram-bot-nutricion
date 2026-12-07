import os
import re
import io
import logging
import requests
import asyncio
import shutil
import subprocess
from gtts import gTTS
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from bot8a import (
    obtener_idioma_usuario, 
    obtener_traducciones_db, 
    _asegurar_tabla_y_conectar,
    obtener_datos_usuario,
    obtener_ahora_arg,
    _CONTADOR_DIARIO_IA,
    API_KEY_GROQ,
    API_KEY_ROUTER,
    GROQ_MODELO_1,
    GROQ_MODELO_2,
    GROQ_MODELO_WHISPER,
    ROUTER_AYUDA,
    ROUTER_RESPALDO,
    requiere_registro,
    notificar_fallo_modelo_admin
)
logger = logging.getLogger(__name__)
_MANUAL_COL_VERIFICADA = False


def leer_manual_md(es_profesional: bool = False):
    """Si es profesional lee profesional_ayuda.md; si es usuario lee manual.md."""
    if es_profesional:
        rutas = [os.path.join("static", "profesional_ayuda.md"), "profesional_ayuda.md"]
    else:
        rutas = [os.path.join("static", "manual.md"), "manual.md"]

    ruta_ok = next((r for r in rutas if os.path.exists(r)), None)
    if ruta_ok:
        try:
            with open(ruta_ok, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            logger.error(f"Error al leer {ruta_ok}: {e}")

    return "El manual no se encuentra disponible en este momento."


def _es_usuario_profesional(user_id) -> bool:
    if not user_id:
        return False
    uid_str = str(user_id).split('.')[0].strip()
    conn_p, cur_p = None, None
    try:
        conn_p, cur_p = _asegurar_tabla_y_conectar("Profesionales", tipo_tabla="profesionales")
        cur_p.execute('SELECT "User ID" FROM "Profesionales"')
        for fila in cur_p.fetchall():
            if str(fila[0] or "").split('.')[0].strip() == uid_str:
                return True
    except Exception as e:
        logger.error(f"Error verificando profesional en menu ayuda: {e}")
    finally:
        if cur_p:
            try: cur_p.close()
            except Exception: pass
        if conn_p:
            try: conn_p.close()
            except Exception: pass
    return False


def _parsear_secciones_manual(es_profesional: bool = False) -> list[dict]:
    texto = leer_manual_md(es_profesional=es_profesional)
    secciones = []
    sec_actual = None
    sub_actual = None

    for linea in texto.splitlines():
        l_strip = linea.strip()
        if l_strip == "---":
            continue

        if l_strip.startswith("# ") and not l_strip.startswith("## "):
            titulo = l_strip[2:].strip()
            if "BIENVENIDO A IA NUTRIBOT" in titulo.upper():
                sec_actual = {"titulo": "🌟 Ventajas y Funcionamiento General", "intro": [], "subs": []}
                secciones.append(sec_actual)
                sub_actual = None
                continue
            sec_actual = {"titulo": titulo, "intro": [], "subs": []}
            secciones.append(sec_actual)
            sub_actual = None

        elif l_strip.startswith("## ") or l_strip.startswith("### "):
            titulo_sub = re.sub(r'^#{2,3}\s+', '', l_strip).strip()
            if sec_actual is None:
                sec_actual = {"titulo": "🩺 Guía Clínica", "intro": [], "subs": []}
                secciones.append(sec_actual)
            sub_actual = {"titulo": titulo_sub, "lineas": []}
            sec_actual["subs"].append(sub_actual)

        else:
            if sub_actual is not None:
                sub_actual["lineas"].append(linea)
            elif sec_actual is not None:
                sec_actual["intro"].append(linea)

    return [s for s in secciones if s["intro"] or s["subs"]]


def _limpiar_texto_telegram(texto: str, max_len: int = 3800) -> str:
    out = re.sub(r'^#{1,4}\s+(.+)$', r'*\1*', texto, flags=re.MULTILINE)
    out = out.replace("**", "*")
    out = re.sub(r'\n{3,}', '\n\n', out).strip()
    if len(out) > max_len:
        out = out[:max_len].rsplit('\n', 1)[0] + "\n\n_... (continúa en el manual PDF de /ayuda)_"
    return out


async def mostrar_menu_ayuda_sin_ia(target_msg_or_query, user_id, aviso_previo: str = ""):
    es_prof = await asyncio.to_thread(_es_usuario_profesional, user_id)
    secciones = _parsear_secciones_manual(es_profesional=es_prof)

    keyboard = []
    for idx, sec in enumerate(secciones):
        btn_txt = sec["titulo"][:42]
        keyboard.append([InlineKeyboardButton(btn_txt, callback_data=f"ayuda_sec_{idx}")])
    keyboard.append([InlineKeyboardButton("❌ Cerrar", callback_data="ayuda_cerrar")])

    encabezado = (
        f"{aviso_previo}\n\n" if aviso_previo else ""
    ) + "📚 *Centro de Ayuda Interactivo (Sin IA)*\nSeleccioná el tema que querés consultar:"

    markup = InlineKeyboardMarkup(keyboard)
    if hasattr(target_msg_or_query, "edit_message_text"):
        await target_msg_or_query.edit_message_text(encabezado, reply_markup=markup, parse_mode="Markdown")
    else:
        await target_msg_or_query.reply_text(encabezado, reply_markup=markup, parse_mode="Markdown")


async def callback_menu_ayuda_sin_ia(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    user_id = query.from_user.id

    if data == "ayuda_cerrar":
        await query.edit_message_text("✅ Consulta de ayuda finalizada.")
        return

    if data == "ayuda_inicio":
        await mostrar_menu_ayuda_sin_ia(query, user_id)
        return

    es_prof = await asyncio.to_thread(_es_usuario_profesional, user_id)
    secciones = _parsear_secciones_manual(es_profesional=es_prof)

    if data.startswith("ayuda_sec_"):
        idx = int(data.replace("ayuda_sec_", ""))
        if not (0 <= idx < len(secciones)):
            await mostrar_menu_ayuda_sin_ia(query, user_id)
            return

        sec = secciones[idx]
        if sec["subs"]:
            keyboard = [
                [InlineKeyboardButton(sub["titulo"][:42], callback_data=f"ayuda_sub_{idx}_{s_idx}")]
                for s_idx, sub in enumerate(sec["subs"])
            ]
            keyboard.append([
                InlineKeyboardButton("🔙 Temas", callback_data="ayuda_inicio"),
                InlineKeyboardButton("❌ Cerrar", callback_data="ayuda_cerrar")
            ])
            intro_txt = "\n".join(sec["intro"]).strip()
            cuerpo = f"*{sec['titulo']}*\n\n"
            if intro_txt:
                cuerpo += _limpiar_texto_telegram(intro_txt, 1500) + "\n\n"
            cuerpo += "Elegí una subsección:"
            try:
                await query.edit_message_text(cuerpo, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
            except Exception:
                await query.edit_message_text(cuerpo.replace("*", ""), reply_markup=InlineKeyboardMarkup(keyboard))
        else:
            contenido = f"*{sec['titulo']}*\n\n" + _limpiar_texto_telegram("\n".join(sec["intro"]))
            keyboard = [[
                InlineKeyboardButton("🔙 Temas", callback_data="ayuda_inicio"),
                InlineKeyboardButton("❌ Cerrar", callback_data="ayuda_cerrar")
            ]]
            try:
                await query.edit_message_text(contenido, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
            except Exception:
                await query.edit_message_text(contenido.replace("*", ""), reply_markup=InlineKeyboardMarkup(keyboard))
        return

    if data.startswith("ayuda_sub_"):
        partes = data.replace("ayuda_sub_", "").split("_")
        idx, s_idx = int(partes[0]), int(partes[1])
        if not (0 <= idx < len(secciones)) or not (0 <= s_idx < len(secciones[idx]["subs"])):
            await mostrar_menu_ayuda_sin_ia(query, user_id)
            return

        sec = secciones[idx]
        sub = sec["subs"][s_idx]
        contenido = f"*{sub['titulo']}*\n\n" + _limpiar_texto_telegram("\n".join(sub["lineas"]))
        keyboard = [
            [InlineKeyboardButton(f"🔙 {sec['titulo'][:30]}", callback_data=f"ayuda_sec_{idx}")],
            [
                InlineKeyboardButton("🏠 Todos los temas", callback_data="ayuda_inicio"),
                InlineKeyboardButton("❌ Cerrar", callback_data="ayuda_cerrar")
            ]
        ]
        try:
            await query.edit_message_text(contenido, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
        except Exception:
            await query.edit_message_text(contenido.replace("*", ""), reply_markup=InlineKeyboardMarkup(keyboard))


def generar_audio_memoria(texto: str, lang: str = 'es'):
    """
    Toma el texto limpio, lo convierte a voz usando gTTS y lo devuelve como un buffer de bytes.
    """
    # Limpiamos asteriscos, guiones, numerales, etc.
    texto_limpio = re.sub(r'[*_`#]+', '', texto)
    # Limpiamos emojis y símbolos raros para que la voz no falle
    texto_limpio = re.sub(r'[^\w\s,.:;?!\-áéíóúÁÉÍÓÚñÑüÜ]', ' ', texto_limpio)
    # Colapsamos los espacios múltiples
    texto_limpio = re.sub(r'\s+', ' ', texto_limpio).strip()
    
    # gTTS utiliza códigos de 2 letras (es, en, pt, etc)
    lang_code = lang[:2].lower()
    if lang_code not in ['es', 'en', 'pt', 'fr', 'it', 'de']:
        lang_code = 'es'
        
    tld_val = 'com.ar' if lang_code == 'es' else 'com'
    tts = gTTS(text=texto_limpio, lang=lang_code, tld=tld_val, slow=False)
    mp3_buf = io.BytesIO()
    tts.write_to_fp(mp3_buf)
    mp3_bytes = mp3_buf.getvalue()

    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        try:
            import imageio_ffmpeg
            ffmpeg_bin = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            ffmpeg_bin = None
    if ffmpeg_bin:
        try:
            proc = subprocess.run(
                [ffmpeg_bin, "-y", "-i", "pipe:0", "-filter:a", "atempo=0.70", "-c:a", "libopus", "-b:a", "32k", "-f", "ogg", "pipe:1"],
                input=mp3_bytes, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20
            )
            if proc.returncode == 0 and proc.stdout:
                out_buf = io.BytesIO(proc.stdout)
                out_buf.name = "respuesta.ogg"
                out_buf.seek(0)
                return out_buf
        except Exception as e_ff:
            logger.warning(f"No se pudo ajustar velocidad con ffmpeg: {e_ff}")

    mp3_buf.seek(0)
    return mp3_buf


def transcribir_audio_groq(audio_bytes: bytes) -> str:
    """
    Transcribe el audio de Telegram usando Whisper en Groq (aislado del motor de comidas).
    """
    if not API_KEY_GROQ:
        raise Exception("GROQ_API_KEY no configurada para transcribir audio de ayuda.")

    url = "https://api.groq.com/openai/v1/audio/transcriptions"
    headers = {"Authorization": f"Bearer {API_KEY_GROQ}"}
    files = {
        "file": ("consulta.ogg", bytes(audio_bytes), "audio/ogg")
    }
    data = {
        "model": GROQ_MODELO_WHISPER,
        "response_format": "json"
    }
    response = requests.post(url, headers=headers, files=files, data=data, timeout=15)
    if response.status_code == 200:
        return response.json().get("text", "").strip()
    else:
        logger.warning(f"Error transcribiendo audio en Groq Ayuda: {response.text}")
        raise Exception("Fallo en transcripción de audio de ayuda")

# ==========================================
# NUEVA FUNCIÓN: RECOPILADOR DE CONTEXTO DE USUARIO
# ==========================================
def obtener_contexto_para_ia(user_id):
    """
    Recopila de forma invisible el estado técnico, biométrico, plan activo y límites diarios
    reales desde Supabase para inyectarlos al prompt de la IA de soporte.
    """
    uid = str(user_id).strip()
    ahora = obtener_ahora_arg()
    mes_actual = ahora.strftime("%Y-%m")
    hoy_str = ahora.strftime("%Y-%m-%d")
    
    contexto = {
        "user_id": uid,
        "nombre": "Usuario",
        "estado": "Activo",
        "plan_activo": "basico",
        "limite_textos": 20,
        "limite_fotos": 10,
        "consultas_texto_hoy": 0,
        "fotos_hoy": 0,
        "calorias_hoy": 0.0,
        "peso_mes_actual_cargado": False,
        "dias_registrados_mes": 0,
        "fecha_alta": "",
        "vencimiento_suscripcion": "Gratuito / Sin fecha"
    }
    
    conn, cur = None, None
    try:
        # 1. Datos básicos y plan activo desde la tabla Usuarios
        conn, cur = _asegurar_tabla_y_conectar("Usuarios", tipo_tabla="usuarios")
        cur.execute('SELECT "Nombre", "Estado", "Ultimo Mes Peso", "Fecha Alta", "vencimiento_suscripcion", "plan_activo" FROM "Usuarios" WHERE TRIM(SPLIT_PART("User ID", \'.\', 1)) = %s OR "User ID" = %s LIMIT 1', (uid, f"{uid}.0"))
        fila = cur.fetchone()
        if fila:
            contexto["nombre"] = str(fila[0] or "Usuario").strip()
            estado_val = str(fila[1] if fila[1] is not None else "0").strip().lower()
            if estado_val == '3':
                contexto["estado"] = "Suspendido / Fin de prueba (Estado 3)"
            elif estado_val in ['baja', 'suspendido']:
                contexto["estado"] = "Suspendido / Inactivo"
            else:
                contexto["estado"] = "Activo"
                
            ultimo_mes_peso = str(fila[2] or "").strip()
            if mes_actual in ultimo_mes_peso or ahora.strftime("%m/%Y") in ultimo_mes_peso:
                contexto["peso_mes_actual_cargado"] = True
                
            contexto["fecha_alta"] = str(fila[3] or "").strip()
            contexto["vencimiento_suscripcion"] = str(fila[4] or "Gratuito").strip()
            
            plan_db = str(fila[5]).strip().lower() if fila[5] else "basico_1m"
            contexto["plan_activo"] = plan_db
            if plan_db == "sinia_6m" or any(k in plan_db for k in ["sinia", "sin_ia", "manual", "free"]):
                contexto["limite_fotos"], contexto["limite_textos"] = 0, 0
            else:
                try:
                    cur.execute('SELECT "fotos_diarias", "textos_diarios" FROM "Planes" WHERE LOWER("plan_id") = %s LIMIT 1', (plan_db,))
                    fila_lim = cur.fetchone()
                    if fila_lim and fila_lim[0] is not None and fila_lim[1] is not None:
                        contexto["limite_fotos"], contexto["limite_textos"] = int(fila_lim[0]), int(fila_lim[1])
                    elif "premium" in plan_db:
                        contexto["limite_fotos"], contexto["limite_textos"] = 40, 80
                    elif "intermedio" in plan_db:
                        contexto["limite_fotos"], contexto["limite_textos"] = 20, 40
                    else:
                        contexto["limite_fotos"], contexto["limite_textos"] = 10, 20
                except Exception:
                    contexto["limite_fotos"], contexto["limite_textos"] = 10, 20
    except Exception as e:
        logger.error(f"Error recopilando contexto de usuario {uid} en ayuda.py: {e}")
    finally:
        if cur:
            try: cur.close()
            except Exception: pass
        if conn:
            try: conn.close()
            except Exception: pass

    # 2. Límites diarios de IA reales desde la tabla Uso_IA_Diario en Supabase
    conn_ia, cur_ia = None, None
    try:
        conn_ia, cur_ia = _asegurar_tabla_y_conectar("Uso_IA_Diario", tipo_tabla="uso_ia")
        cur_ia.execute('SELECT "fotos", "textos" FROM "Uso_IA_Diario" WHERE "user_id" = %s AND "fecha" = %s', (uid, hoy_str))
        consumo = cur_ia.fetchone()
        if consumo:
            contexto["fotos_hoy"] = int(consumo[0] or 0)
            contexto["consultas_texto_hoy"] = int(consumo[1] or 0)
    except Exception as e_ia:
        logger.error(f"Error leyendo Uso_IA_Diario para {uid} en ayuda.py: {e_ia}")
    finally:
        if cur_ia:
            try: cur_ia.close()
            except Exception: pass
        if conn_ia:
            try: conn_ia.close()
            except Exception: pass

    # 3. Calorías acumuladas hoy y días registrados en el mes actual
    try:
        df_u = obtener_datos_usuario(uid)
        if not df_u.empty and 'Fecha' in df_u.columns:
            df_hoy = df_u[(df_u['Fecha'].astype(str).str.strip() == hoy_str) & (df_u['Calorias'] > 0)]
            contexto["calorias_hoy"] = float(df_hoy['Calorias'].sum())
            
            df_mes = df_u[df_u['Fecha'].astype(str).str.startswith(mes_actual)]
            if not df_mes.empty and 'Fecha' in df_mes.columns:
                contexto["dias_registrados_mes"] = int(df_mes['Fecha'].nunique())
    except Exception:
        pass

    # Formatear el bloque que lee la IA
    texto_resumen = (
        f"- Nombre/Apodo: {contexto['nombre']}\n"
        f"- Estado de cuenta: {contexto['estado']}\n"
        f"- Plan activo: {contexto['plan_activo'].upper()}\n"
        f"- Consultas de texto hoy: {contexto['consultas_texto_hoy']}/{contexto['limite_textos']} (Límite diario)\n"
        f"- Fotos enviadas hoy: {contexto['fotos_hoy']}/{contexto['limite_fotos']} (Límite diario)\n"
        f"- Calorías registradas hoy: {contexto['calorias_hoy']:.0f} kcal (Tope antispam 6000 kcal)\n"
        f"- Peso del mes actual cargado: {'Sí' if contexto['peso_mes_actual_cargado'] else 'No (Pendiente)'}\n"
        f"- Días con registros en el mes actual: {contexto['dias_registrados_mes']} días (Mínimo 10 para manual, 20 para automático)\n"
        f"- Fecha de alta: {contexto['fecha_alta']}\n"
        f"- Vencimiento de suscripción: {contexto['vencimiento_suscripcion']}"
    )
    return texto_resumen
    
# ==========================================
# ACTUALIZACIÓN DE SOLICITUD A IA CON CONTEXTO
# ==========================================

def solicitar_ai_rest(consulta, lang='es', contexto_usuario="", user_id=None):
    """
    Responde siguiendo estrictamente el orden GROQ -> OPENROUTER -> GROQ -> OPENROUTER.
    """
    es_prof = False
    especialidad_prof = ""

    if user_id:
        uid_str = str(user_id).split('.')[0].strip()
        if not contexto_usuario:
            contexto_usuario = obtener_contexto_para_ia(uid_str)

        conn_p = None
        cur_p = None
        try:
            conn_p, cur_p = _asegurar_tabla_y_conectar("Profesionales", tipo_tabla="profesionales")
            cur_p.execute('SELECT "User ID", "Especialidad" FROM "Profesionales"')
            for fila in cur_p.fetchall():
                if str(fila[0] or "").split('.')[0].strip() == uid_str:
                    es_prof = True
                    especialidad_prof = str(fila[1] or "General").strip()
                    break
        except Exception as e_p:
            logger.error(f"Error verificando si {uid_str} es profesional en ayuda.py: {e_p}")
        finally:
            if cur_p:
                try: cur_p.close()
                except Exception: pass
            if conn_p:
                try: conn_p.close()
                except Exception: pass

    manual_texto = leer_manual_md(es_profesional=es_prof)

    if es_prof:
        bloque_tono_y_rol = (
            f"**ROL DEL USUARIO:** Estás hablando con un PROFESIONAL DE LA SALUD registrado (Especialidad: {especialidad_prof}).\n"
            "**TONO:** Adoptá un tono profesional, técnico, preciso, ejecutivo y respetuoso (tratándolo de 'usted' o con un 'vos' profesional y cordial, sin exceso de informalidad). "
            "Tenés habilitado el Manual Exclusivo para Profesionales además del Manual de Usuario para responderle dudas sobre "
            "gestión de pacientes, alertas, valores clínicos, informes, notas, anuncios y epicrisis.\n\n"
        )
    else:
        bloque_tono_y_rol = (
            "**ROL DEL USUARIO:** Estás hablando con un paciente/usuario final.\n"
            "**TONO:** Adoptá un tono empático, cálido, resolutivo y usá el 'vos' argentino (cercano y amigable).\n\n"
        )

    system_instruction = (
        "Sos el asistente de soporte técnico oficial de IA NutriBot. "
        f"REGLA DE IDIOMA ESTRICTA: El usuario habla el idioma con código ISO '{lang}'. "
        f"DEBES responder y traducir toda tu explicación ÚNICAMENTE al idioma '{lang}'.\n\n"
        f"{bloque_tono_y_rol}"
        "**DATOS Y ESTADO TÉCNICO ACTUAL DEL USUARIO:**\n"
        f"{contexto_usuario}\n\n"
        "**REGLAS ESTRICTAS DE PRECISIÓN (OBLIGATORIAS):**\n"

        "1. CERO INVENCIÓN: Respondé EXCLUSIVAMENTE con comandos, menús, límites, precios y pasos que figuren de forma explícita en la BASE DE CONOCIMIENTO. Si un precio o plan no figura en el manual, NO lo inventes ni lo estimes: indicá que los precios y planes vigentes se consultan en `/planes`. Si una función no está en el manual, decí que no existe o no está disponible. Nunca mezcles pasos de un comando con los de otro.\n"

        "2. OPCIONES COMPLETAS: Cuando el usuario pregunte cómo registrar o hacer algo que tiene vía con IA y vía manual (ej: comidas, actividades, presión, recetas), SIEMPRE explicá brevemente AMBAS opciones bien diferenciadas (Opción con IA vs. Opción Manual sin IA).\n"
        "3. FOCO Y CONCISIÓN: Respondé específicamente lo que preguntó el usuario, con pasos claros y cortos. No agregues información de otros módulos que no pidió.\n"
        "4. PERSONALIZACIÓN Y PROACTIVIDAD: Saludá al usuario por su nombre. Si su problema o bloqueo se explica directamente por sus datos actuales (ej: límite diario alcanzado, falta de peso mensual, Estado 3 o tope de 6000 kcal), indicalo diciendo 'Estuve revisando tu ficha y noté que...'. No menciones datos internos si no tienen relación directa con la consulta.\n"
        "5. CIERRE DIRECTO: Terminá con la información técnica, sin despedidas genéricas.\n\n"
        f"BASE DE CONOCIMIENTO OFICIAL:\n{manual_texto}"
    )

    secuencia_ayuda = [
        ("Groq", "https://api.groq.com/openai/v1/chat/completions", API_KEY_GROQ, GROQ_MODELO_1),
        ("OpenRouter", "https://openrouter.ai/api/v1/chat/completions", API_KEY_ROUTER, ROUTER_AYUDA),
        ("Groq", "https://api.groq.com/openai/v1/chat/completions", API_KEY_GROQ, GROQ_MODELO_2),
        ("OpenRouter", "https://openrouter.ai/api/v1/chat/completions", API_KEY_ROUTER, ROUTER_RESPALDO),
    ]

    for proveedor, url, api_key, modelo in secuencia_ayuda:
        if not api_key or not modelo:
            continue
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }
        payload = {
            "model": modelo,
            "messages": [
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": consulta}
            ],
            "temperature": 0.1
        }
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=15)
            if response.status_code == 200:
                data = response.json()
                texto_resp = data['choices'][0]['message']['content'].strip()
                return re.sub(r'<think>.*?</think>', '', texto_resp, flags=re.DOTALL).strip()
            else:
                logger.warning(f"Fallo en API {proveedor} Ayuda con modelo {modelo}: {response.text}")
                notificar_fallo_modelo_admin(proveedor, modelo, "Ayuda (/h)", f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            logger.warning(f"Error de conexión con {proveedor} ({modelo}): {e}")
            notificar_fallo_modelo_admin(proveedor, modelo, "Ayuda (/h)", str(e))

    raise Exception("No se pudo responder con ningún servidor en la cadena GROQ -> OPENROUTER -> GROQ -> OPENROUTER.")


# ==========================================
# ACTUALIZACIÓN DE PROCESAR AUDIO/MENSAJE AYUDA
# ==========================================

async def procesar_audio_ayuda(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Recibe el audio (o texto) de ayuda, recopila el contexto del usuario y responde con voz y texto.
    """
    user_id = update.effective_user.id
    
    # --- AGREGAR ESTE CONTROL ---
    from bot8a import verificar_limite_diario_ia
    permitido, msg_limite = verificar_limite_diario_ia(user_id, tipo="texto")
    if not permitido:
        await update.message.reply_text(msg_limite, parse_mode="Markdown")
        return
    # ----------------------------

    lang = obtener_idioma_usuario(user_id) or 'es'

    traducciones = obtener_traducciones_db(lang) or {}

    msg_espera_txt = traducciones.get("09_ayuda_escuchando", "🎧 Escuchando tu consulta y revisando tu ficha...")
    msg_espera = await update.message.reply_text(msg_espera_txt, parse_mode="Markdown")

    try:
        es_nota_voz = bool(update.message and update.message.voice)
        if es_nota_voz:
            file = await context.bot.get_file(update.message.voice.file_id)
            audio_bytes = await file.download_as_bytearray()
            consulta_texto = await asyncio.to_thread(transcribir_audio_groq, audio_bytes)
        else:
            consulta_texto = update.message.text.strip()

        if not consulta_texto:
            msg_error_audio = traducciones.get("09_ayuda_error_audio", "⚠️ No pude procesar la consulta. Intentá de nuevo.")
            await msg_espera.edit_text(msg_error_audio)
            return

        # 1. Recopilamos todo el contexto técnico e histórico del usuario en segundo plano
        contexto_usuario = await asyncio.to_thread(obtener_contexto_para_ia, user_id)

        # 2. Consultamos la IA pasándole tanto la consulta como el contexto del usuario
        
        respuesta_ia = await asyncio.to_thread(solicitar_ai_rest, consulta_texto, lang, contexto_usuario, user_id)
        
        etiqueta_consulta = traducciones.get("09_ayuda_etiqueta_consulta", "Tu consulta")
        txt_cierre = traducciones.get("09_ayuda_cierre_h", "\n\n💡 *Para realizar otra consulta, volvé a enviar el comando /h o /soporte.*").replace("\\n", "\n")
        
        respuesta_limpia = f"🗣️ *{etiqueta_consulta}:* _{consulta_texto}_\n\n" + respuesta_ia.replace("**", "*") + txt_cierre

        try:
            await msg_espera.edit_text(respuesta_limpia, parse_mode="Markdown")
        except Exception:
            await msg_espera.edit_text(respuesta_limpia.replace("*", "").replace("_", ""))

        if es_nota_voz:
            try:
                audio_buffer = await asyncio.to_thread(generar_audio_memoria, respuesta_ia, lang)
                await context.bot.send_voice(chat_id=user_id, voice=audio_buffer)
            except Exception as e_audio:
                logger.error(f"Error generando o enviando el audio de la IA: {e_audio}")

    except Exception as e:
        logger.error(f"Error procesando consulta en /ayuda: {e}")
        msg_error_procesar = traducciones.get("09_ayuda_error_procesar_audio", "❌ Ocurrió un error al procesar tu consulta de ayuda.")
        await msg_espera.edit_text(msg_error_procesar)
        
@requiere_registro
async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Muestra la guía estática y el botón de descarga del manual en PDF, diferenciando Usuario vs Profesional."""
    user = update.effective_user
    user_id = user.id

    lang = obtener_idioma_usuario(user_id) or 'es'
    traducciones = obtener_traducciones_db(lang) or {}
    es_prof = await asyncio.to_thread(_es_usuario_profesional, user_id)

    if es_prof:
        texto_ayuda = traducciones.get('09_ayuda_mensaje_guia_prof',
            "🩺 *Panel de Control — Guía de Comandos Profesionales*\n\n"
            "• `/pacientes`: Reporte clínico consolidado en PDF (últimos 6 meses) o `/pacientes ID` para ver últimos 3 días y PDF de presión.\n"
            "• `/alertas`: Escáner en vivo solo con pacientes que presentan desvíos o inactividad.\n"
            "• `/informe`: Previsualiza y reenvía el informe mensual en PDF (con o sin nota).\n"
            "• `/valores`: Consulta metas actuales y modifica Calorías/GET, Proteínas, Carbohidratos, Grasas y Peso de Etapa.\n"
            "• `/nota`: Envía indicaciones médicas directas y unidireccionales a un paciente.\n"
            "• `/anuncio`: Envía un mensaje masivo a todos tus pacientes activos.\n"
            "• `/epicrisis` (o `/obrasocial`): Genera el resumen de historia clínica editable compatible con Word.\n"
            "• `/baja`: Desvincula un paciente de tu cartera mediante menú interactivo.\n"
            "• `/manual` o `/ayuda`: Muestra esta guía y descarga el manual operativo profesional en PDF.\n"
            "• `/h` o `/soporte`: Abre el Centro de Ayuda Interactivo por menú (profesional + guía del paciente).\n\n"
            "📄 Descargá el manual operativo profesional en PDF acá abajo:"
        ).replace('\\n', '\n')

        btn_manual_txt = traducciones.get('09_btn_descargar_manual_prof', "📄 Descargar Manual Profesional en PDF")
        callback_pdf = "descargar_manual_user_profesional"
    else:
        texto_ayuda = traducciones.get('09_ayuda_mensaje_guia',
            "👋 *¡Guía rápida de comandos e ingresos disponibles!*\n\n"
            "📌 *Comandos Principales:*\n"
            "• `/actividad`: Registro manual sin IA, resumen mensual y PDF.\n"
            "• `/alta`: Apertura de cuenta ingresando tus datos.\n"
            "• `/ayuda`: Resumen de comandos y manual en PDF.\n"
            "• `/barra`: Ingresa un comestible por código de barras numérico (sin IA).\n"
            "• `/borracomida`: Borra una comida de tu planilla precargada.\n"
            "• `/comidas`: Planilla de comidas precargadas y PDF.\n"
            "• `/dia`: Consulta de ingestas por día y PDF.\n"
            "• `/eliminar`: Borra ingestas y actividades registradas.\n"
            "• `/menu`: Ingreso manual de comidas sin IA.\n"
            "• `/mes`: Reporte mensual de calorías y PDF.\n"
            "• `/perfil`: Actualización de peso mensual, biometría, ritmo e idioma.\n"
            "• `/planes`: Elegir el plan o promoción de pago vigente.\n"
            "• `/presi`: Registro y consulta de presión arterial (manual y PDF).\n"
            "• `/receta`: Calculadora Web para armar y guardar recetas.\n"
            "• `/semana`: Estadística semanal (calorías, macros, actividad).\n"
            "• `/h`: Centro de ayuda (con IA o menú interactivo según tu plan).\n"
            "• `/x`: Cancelar comando en curso.\n\n"
            "📄 También podés descargar el manual completo en PDF acá abajo:"
        ).replace('\\n', '\n')

        btn_manual_txt = traducciones.get('09_btn_descargar_manual', "📄 Descargar Manual Completo en PDF")
        callback_pdf = f"descargar_manual_user_{lang}"

    texto_final = re.sub(r'\n{2,}', '\n\n', texto_ayuda)

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(btn_manual_txt, callback_data=callback_pdf)]
    ])

    await update.message.reply_text(texto_final, reply_markup=keyboard, parse_mode="Markdown")


async def callback_descargar_manual_usuario(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    uid_str = str(user_id).split('.')[0].strip()
    lang = obtener_idioma_usuario(user_id) or 'es'
    traducciones = obtener_traducciones_db(lang) or {}
    mes_actual = obtener_ahora_arg().strftime("%Y-%m")

    data_cb = query.data.replace("descargar_manual_user_", "").strip().lower()
    es_manual_prof = (data_cb == "profesional")

    global _MANUAL_COL_VERIFICADA
    if not es_manual_prof:
        conn_m, cur_m = None, None
        try:
            conn_m, cur_m = _asegurar_tabla_y_conectar("Usuarios", tipo_tabla="usuarios")
            if not _MANUAL_COL_VERIFICADA:
                cur_m.execute('ALTER TABLE "Usuarios" ADD COLUMN IF NOT EXISTS "manualdescargado" TEXT;')
                conn_m.commit()
                _MANUAL_COL_VERIFICADA = True
            cur_m.execute('SELECT "manualdescargado" FROM "Usuarios" WHERE TRIM(SPLIT_PART("User ID", \'.\', 1)) = %s OR "User ID" = %s LIMIT 1', (uid_str, f"{uid_str}.0"))
            fila_m = cur_m.fetchone()
            if fila_m and str(fila_m[0] or "").strip() == mes_actual:
                msg_ya = traducciones.get(
                    "09_manual_ya_descargado_mes",
                    "📄 **Ya descargaste el manual este mes.**\n\nEl manual no sufrió cambios desde tu última descarga. Podés consultarlo en este mismo chat o en la carpeta de **Descargas** de tu dispositivo, y volver a descargarlo nuevamente a partir del próximo mes."
                ).replace('\\n', '\n')
                await query.message.reply_text(msg_ya, parse_mode="Markdown")
                return
        except Exception as e_chk:
            logger.error(f"Error verificando manualdescargado: {e_chk}")
        finally:
            if cur_m:
                try: cur_m.close()
                except Exception: pass
            if conn_m:
                try: conn_m.close()
                except Exception: pass

    if es_manual_prof:
        pdf_filename = "profesional.pdf"
        rutas_posibles = [os.path.join("static", "profesional.pdf"), "profesional.pdf"]
        nombre_descarga = "Manual_Profesional_IA_NutriBot.pdf"
        txt_caption = "📄 **Manual Operativo Oficial para Profesionales**"
    else:
        pdf_filename = f"{data_cb}.pdf"
        rutas_posibles = [
            os.path.join("static", pdf_filename),
            pdf_filename,
            os.path.join("static", "es.pdf"),
            "es.pdf",
            os.path.join("static", "manual.pdf")
        ]
        nombre_descarga = f"{data_cb}.pdf"
        txt_caption = traducciones.get("09_manual_usuario_caption", "📄 **Manual de Usuario**")
    
    ruta_encontrada = next((r for r in rutas_posibles if os.path.exists(r)), None)
        
    try:
        if ruta_encontrada:
            with open(ruta_encontrada, 'rb') as f_pdf:
                await context.bot.send_document(
                    chat_id=query.message.chat_id,
                    document=f_pdf,
                    filename=nombre_descarga,
                    caption=txt_caption,
                    parse_mode="Markdown"
                )
            if not es_manual_prof:
                conn_m2, cur_m2 = None, None
                try:
                    conn_m2, cur_m2 = _asegurar_tabla_y_conectar("Usuarios", tipo_tabla="usuarios")
                    cur_m2.execute('UPDATE "Usuarios" SET "manualdescargado" = %s WHERE TRIM(SPLIT_PART("User ID", \'.\', 1)) = %s OR "User ID" = %s', (mes_actual, uid_str, f"{uid_str}.0"))
                    conn_m2.commit()
                except Exception as e_upd:
                    logger.error(f"Error guardando manualdescargado: {e_upd}")
                finally:
                    if cur_m2:
                        try: cur_m2.close()
                        except Exception: pass
                    if conn_m2:
                        try: conn_m2.close()
                        except Exception: pass
        else:
            txt_err = traducciones.get("09_manual_err_no_encontrado", "⚠️ El archivo `{pdf_filename}` no se encuentra en el servidor.").format(pdf_filename=pdf_filename)
            await query.message.reply_text(txt_err, parse_mode="Markdown")
    except Exception as e:
        logger.error(f"Error enviando el manual en PDF: {e}")
        txt_envio = traducciones.get("09_manual_err_envio", "❌ Ocurrió un error al intentar enviar el manual.")
        await query.message.reply_text(txt_envio)


@requiere_registro
async def cmd_soporte(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Flujo de soporte:
    - Profesional -> Siempre menú interactivo directo (profesional_ayuda.md) sin IA.
    - Usuario sin IA -> Menú interactivo directo (manual.md) sin IA.
    - Usuario con IA -> Soporte directo con IA (texto o audio).
    """
    user_id = update.effective_user.id
    lang = obtener_idioma_usuario(user_id) or "es"
    traducciones = obtener_traducciones_db(lang) or {}

    # 1. Si es PROFESIONAL: va directo al menú interactivo de profesional_ayuda.md
    es_prof = await asyncio.to_thread(_es_usuario_profesional, user_id)
    if es_prof:
        await mostrar_menu_ayuda_sin_ia(
            update.message,
            user_id,
            aviso_previo="🩺 *Panel de Soporte Profesional (Manual Operativo + Guía del Paciente)*"
        )
        return

    # 2. Si es USUARIO SIN IA (o agotó su cupo diario): va directo al menú interactivo de manual.md
    from bot8a import consultar_disponibilidad_ia_texto
    if not await asyncio.to_thread(consultar_disponibilidad_ia_texto, user_id):
        aviso = traducciones.get(
            "09_ayuda_menu_sin_ia_aviso",
            "ℹ️ *Tu plan actual es Manual (o alcanzaste tu límite diario de IA).* Podés navegar toda la guía desde este menú sin costo:"
        ).replace("\\n", "\n")
        await mostrar_menu_ayuda_sin_ia(update.message, user_id, aviso_previo=aviso)
        return

    # 3. Si es USUARIO CON IA: soporte directo con IA (pregunta directa o modo escucha)
    consulta_directa = " ".join(context.args).strip() if context.args else ""
    if consulta_directa:
        from bot8a import verificar_limite_diario_ia
        permitido, msg_limite = verificar_limite_diario_ia(user_id, tipo="texto")
        if not permitido:
            await update.message.reply_text(msg_limite, parse_mode="Markdown")
            return
        txt_buscando = traducciones.get("09_ayuda_buscando_manual", "🤖 Buscando en el manual...")
        msg_esp = await update.message.reply_text(txt_buscando)
        try:
            resp = await asyncio.to_thread(solicitar_ai_rest, consulta_directa, lang, "", user_id)
            txt_cierre = traducciones.get("09_ayuda_cierre_h", "\n\n💡 *Para realizar otra consulta, volvé a enviar el comando /h o /soporte.*").replace("\\n", "\n")
            txt_out = resp.replace("**", "*") + txt_cierre
            try:
                await msg_esp.edit_text(txt_out, parse_mode="Markdown")
            except Exception:
                await msg_esp.edit_text(txt_out.replace("*", "").replace("_", ""))
        except Exception:
            await msg_esp.edit_text(traducciones.get("09_ayuda_error_manual", "❌ Error al consultar el manual."))
        return

    context.user_data["esperando_consulta_ayuda"] = True

    msg_bienvenida = traducciones.get("09_soporte_bienvenida",
        "🤖 **Asistente de Soporte Técnico IA NutriBot**\n\n"
        "🎙️ **Grabá un mensaje de audio** contándome tu duda o **escribila acá abajo**.\n"
        "Te responderé al instante con texto y voz basándome en el manual oficial.\n\n"
        "*(Si querés salir de este modo sin consultar nada, escribí `/x`)*"
    ).replace("\\n", "\n")

    await update.message.reply_text(msg_bienvenida, parse_mode="Markdown")
