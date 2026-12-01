import asyncio

import io
import html
import re
import logging
from datetime import timedelta
import pandas as pd

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

# Importamos todas las herramientas de base de datos y cálculos desde el motor central (bot8a.py)
from bot8a import (
    _asegurar_tabla_y_conectar,
    obtener_ahora_arg,
    obtener_perfil_usuario,
    calcular_peso_ideal,
    calcular_peso_etapa,
    calcular_tmb_y_get,
    obtener_ultimo_peso,
    obtener_datos_usuario,
    obtener_datos_presion_db,
    obtener_valores_clinicos_profesional,
    calcular_metricas_mensuales,
    procesar_y_enviar_informe_mensual,
    requiere_registro,
    ADMIN_USER_ID as ADMIN_TELEGRAM_ID
)

logger = logging.getLogger(__name__)

def _dividir_texto_telegram(texto: str, max_len: int = 3800) -> list:
    partes, actual = [], ""
    for linea in texto.splitlines(keepends=True):
        if len(actual) + len(linea) > max_len:
            if actual:
                partes.append(actual)
            actual = linea
        else:
            actual += linea
    if actual:
        partes.append(actual)
    return partes or [texto]

def obtener_datos_profesional(prof_id):
    conn, cur = None, None
    try:
        conn, cur = _asegurar_tabla_y_conectar("Profesionales", tipo_tabla="profesionales")
        cur.execute('SELECT "User ID", "Nombre", "Especialidad" FROM "Profesionales"')
        for fila in cur.fetchall():
            if str(fila[0] or "").split('.')[0].strip() == str(prof_id).strip():
                return (str(fila[1] or "Profesional").strip(), str(fila[2] or "General").strip())
    except Exception as e:
        logger.error(f"Error en obtener_datos_profesional para {prof_id}: {e}")
    finally:
        if cur:
            try: cur.close()
            except: pass
        if conn:
            try: conn.close()
            except: pass
    return (None, None)

# =======================================================================================================================================
#               INICIO                 NUEVAS FUNCIONES INDEPENDIENTES (ANUNCIO, ALERTAS, EPICRISIS)             INICIO
# =======================================================================================================================================

async def cmd_anuncio_general(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Comando /anuncio: Envía un mensaje masivo a todos los pacientes activos del profesional.
    Uso: /anuncio [mensaje]
    """
    prof_id = str(update.effective_user.id).strip()
    especialidad_prof = obtener_especialidad_profesional(prof_id)
    
    if not especialidad_prof:
        await update.message.reply_text("⛔ **Acceso denegado:** Este comando es exclusivo para profesionales registrados.", parse_mode="Markdown")
        return

    # Extraemos el texto después del comando
    import re
    texto_anuncio = re.sub(r'^/(anuncio|notageneral)\s*', '', update.message.text, flags=re.IGNORECASE).strip()
    
    if not texto_anuncio:
        await update.message.reply_text("⚠️ **Uso incorrecto.**\nPara enviar un mensaje a todos tus pacientes, escribí el comando seguido de tu texto.\nEjemplo: `/anuncio El consultorio permanecerá cerrado la próxima semana.`", parse_mode="Markdown")
        return

    pacientes = obtener_pacientes_por_medico(prof_id)
    if not pacientes:
        await update.message.reply_text("📋 No tenés pacientes activos para enviar este anuncio.", parse_mode="Markdown")
        return

    enviados = 0
    msg_espera = await update.message.reply_text(f"⏳ **Enviando anuncio masivo a {len(pacientes)} paciente(s)...**", parse_mode="Markdown")

    for pac in pacientes:
        try:
            mensaje = f"📢 <b>Anuncio de tu profesional a cargo ({html.escape(str(especialidad_prof))}):</b>\n\n\"{html.escape(texto_anuncio)}\""
            await context.bot.send_message(chat_id=int(pac['user_id']), text=mensaje, parse_mode="HTML")
            enviados += 1
        except Exception as e:
            logger.error(f"Error enviando anuncio a {pac['user_id']}: {e}")

    await msg_espera.edit_text(f"✅ **¡Anuncio enviado correctamente!**\nEntregado a `{enviados}` paciente(s).", parse_mode="Markdown")

async def cmd_alertas_clinicas(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Comando /alertas: Analiza en vivo a todos los pacientes y devuelve un panel de texto 
    con aquellos que presenten desvíos o inactividad.
    """
    prof_id = str(update.effective_user.id).strip()
    especialidad_prof = obtener_especialidad_profesional(prof_id)
    
    if not especialidad_prof:
        await update.message.reply_text("⛔ **Acceso denegado.**", parse_mode="Markdown")
        return

    msg_espera = await update.message.reply_text("⏳ **Analizando registros clínicos de toda tu cartera de pacientes...**", parse_mode="Markdown")
    
    pacientes = obtener_pacientes_por_medico(prof_id)
    if not pacientes:
        await msg_espera.edit_text("📋 No tenés pacientes activos asignados en este momento.", parse_mode="Markdown")
        return

    ahora = obtener_ahora_arg()
    mes_actual = ahora.strftime("%Y-%m")
    lista_alertas = []

    for pac in pacientes:
        uid = pac['user_id']
        nombre = pac['nombre']
        alertas_pac = []

        # Analizar mes actual
        df_u = await asyncio.to_thread(obtener_datos_usuario, uid)
        perfil = obtener_perfil_usuario(uid, mes_target=mes_actual) or {}
        
        if not df_u.empty and 'Fecha' in df_u.columns:
            df_m = df_u[df_u['Fecha'].str.slice(0, 7) == mes_actual]
            if not df_m.empty:
                m = calcular_metricas_mensuales(df_m, perfil, user_id=uid, mes_str=mes_actual)
                bal_neto = m.get('prom_bal_neto', 0)
                c_min = m.get('cal_min', 0)
                c_max = m.get('cal_max', 0)
                dias_reg = m.get('dias_registrados', 0)
                
                # Reglas de alertas:
                if bal_neto > c_max:
                    alertas_pac.append(f"Exceso calórico ({bal_neto} vs máx {c_max} kcal)")
                elif bal_neto < c_min:
                    alertas_pac.append(f"Déficit excesivo ({bal_neto} vs mín {c_min} kcal)")
                
                if dias_reg < 3 and ahora.day > 10:
                    alertas_pac.append("Alta inactividad (Faltan registros)")
            else:
                if ahora.day > 5:
                    alertas_pac.append("Inactivo este mes.")
        else:
            if ahora.day > 5:
                alertas_pac.append("Sin registros alimenticios.")

        if alertas_pac:
            bloque_texto = f"👤 <b>{html.escape(str(nombre))}</b> (ID: <code>{uid}</code>)\n" + "\n".join([f"  ⚠️ {html.escape(str(a))}" for a in alertas_pac])
            lista_alertas.append(bloque_texto)

    if lista_alertas:
        texto_final = "🚨 <b>Panel Rápido de Alertas Clínicas</b>\n\n" + "\n\n".join(lista_alertas)
    else:
        texto_final = "✅ <b>Panel de Alertas:</b> ¡Todo en orden! Todos tus pacientes están dentro de los parámetros o no presentan anomalías graves."

    partes = _dividir_texto_telegram(texto_final)
    await msg_espera.edit_text(partes[0], parse_mode="HTML")
    for p_extra in partes[1:]:
        await update.message.reply_text(p_extra, parse_mode="HTML")

async def cmd_epicrisis_inicio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Despliega menú para exportar la epicrisis/informe de obra social en formato editable."""
    prof_id = str(update.effective_user.id).strip()
    if not obtener_especialidad_profesional(prof_id):
        await update.message.reply_text("⛔ **Acceso denegado.**", parse_mode="Markdown")
        return

    pacientes = obtener_pacientes_por_medico(prof_id)
    if not pacientes:
        await update.message.reply_text("📋 No tenés pacientes activos asignados.", parse_mode="Markdown")
        return

    keyboard = []
    for pac in pacientes:
        btn_text = f"📄 {pac['nombre']} (ID: {pac['user_id']})"
        keyboard.append([InlineKeyboardButton(btn_text, callback_data=f"epicsel_{pac['user_id']}")])

    await update.message.reply_text(
        "🏥 **Exportación de Epicrisis / Obra Social**\n\nSeleccioná el paciente para generar su resumen de historia clínica editable (`.html` compatible con Word):",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )
    
async def callback_generar_epicrisis(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Genera el documento formal de evolución en formato HTML (editable directamente en Word)."""
    query = update.callback_query
    await query.answer()

    if not query.data.startswith("epicsel_"):
        return

    uid = query.data.replace("epicsel_", "").strip()
    prof_id = str(query.from_user.id).strip()
    nombre_prof, especialidad = obtener_datos_profesional(prof_id)
    nombre_prof = nombre_prof or f"Profesional (ID: {prof_id})"
    especialidad = especialidad or "General"

    await query.edit_message_text(f"⏳ **Generando documento oficial (Epicrisis) para el paciente `{uid}`...**", parse_mode="Markdown")

    try:
        ahora = obtener_ahora_arg()
        perfil = obtener_ultimo_perfil_dict(uid)
        nombre_pac = perfil.get('Nombre', f'Paciente {uid}')
        edad_pac = perfil.get('Edad', 'S/D')
        peso_pac = perfil.get('Peso', 'S/D')

        peso_ini_str = "S/D"
        var_peso_str = "S/D"
        try:
            conn_p, cur_p = _asegurar_tabla_y_conectar(f"Perfil_{uid}", tipo_tabla="perfil")
            cur_p.execute(f'SELECT "PESO", "MES" FROM "Perfil_{uid}" WHERE "PESO" > 0 ORDER BY id ASC LIMIT 1')
            f_ini = cur_p.fetchone()
            cur_p.close(); conn_p.close()
            if f_ini and f_ini[0]:
                p_ini = float(f_ini[0])
                if p_ini > 1000: p_ini /= 1000.0
                peso_ini_str = f"{p_ini:.1f} kg ({f_ini[1] or 'Inicio'})"
                if isinstance(peso_pac, (int, float)) or str(peso_pac).replace('.', '', 1).isdigit():
                    diff = float(peso_pac) - p_ini
                    var_peso_str = f"{diff:+.1f} kg"
        except Exception:
            pass

        tabla_ev = ""
        df_u = await asyncio.to_thread(obtener_datos_usuario, uid)
        if not df_u.empty and 'Fecha' in df_u.columns:
            df_u['Mes_Filtro'] = df_u['Fecha'].astype(str).str.slice(0, 7)
            meses_con_datos = sorted(df_u['Mes_Filtro'].dropna().unique())[-6:]
            if meses_con_datos:
                filas_html = []
                for m_s in meses_con_datos:
                    df_m = df_u[df_u['Mes_Filtro'] == m_s]
                    mt = calcular_metricas_mensuales(df_m, perfil, user_id=uid, mes_str=m_s)
                    filas_html.append(
                        f"<tr><td>{html.escape(str(m_s))}</td><td>{mt.get('prom_cal',0)}</td><td>{mt.get('prom_quem',0)}</td>"
                        f"<td>{mt.get('prom_bal_neto',0)}</td><td>{mt.get('prom_prot',0)}</td><td>{mt.get('prom_carb',0)}</td>"
                        f"<td>{mt.get('prom_gras',0)}</td><td>{mt.get('prom_fibr',0)}</td></tr>"
                    )
                tabla_ev = (
                    "<h2>Evolución Nutricional (Promedios Diarios)</h2>"
                    "<table><thead><tr><th>Mes</th><th>Cons. (kcal)</th><th>Quem. (kcal)</th><th>Neto (kcal)</th>"
                    "<th>Prot (g)</th><th>Carb (g)</th><th>Gras (g)</th><th>Fibr (g)</th></tr></thead>"
                    "<tbody>" + "".join(filas_html) + "</tbody></table>"
                )

        bloque_pres = ""
        df_pres = await asyncio.to_thread(obtener_datos_presion_db, uid)
        if not df_pres.empty and 'Fecha_Dia' in df_pres.columns:
            df_pres['Mes_P'] = df_pres['Fecha_Dia'].astype(str).str.slice(0, 7)
            ult_mes_p = sorted(df_pres['Mes_P'].dropna().unique())[-1]
            df_pm = df_pres[df_pres['Mes_P'] == ult_mes_p]
            if not df_pm.empty:
                bloque_pres = (
                    f"<h2>Control de Presión Arterial ({html.escape(str(ult_mes_p))})</h2>"
                    f"<ul><li><b>Mediciones registradas:</b> {len(df_pm)}</li>"
                    f"<li><b>Promedio Sistólica / Diastólica:</b> {df_pm['Alta'].mean():.0f}/{df_pm['Baja'].mean():.0f} mmHg</li></ul>"
                )

        contenido_html = f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="UTF-8"><title>Epicrisis - {html.escape(str(nombre_pac))}</title>
<style>
body {{ font-family: Arial, sans-serif; color: #1e293b; margin: 36px; line-height: 1.5; }}
h1 {{ color: #1e3a8a; border-bottom: 2px solid #2563eb; padding-bottom: 6px; font-size: 20px; }}
h2 {{ color: #2563eb; font-size: 15px; margin-top: 22px; }}
table {{ border-collapse: collapse; width: 100%; margin-top: 8px; font-size: 13px; }}
th, td {{ border: 1px solid #cbd5e1; padding: 6px 8px; text-align: center; }}
th {{ background-color: #2563eb; color: #ffffff; }}
.firma {{ margin-top: 60px; border-top: 1px solid #334155; width: 280px; padding-top: 6px; font-weight: bold; }}
</style></head><body>
<h1>RESUMEN DE HISTORIA CLÍNICA / EVOLUCIÓN NUTRICIONAL</h1>
<p><b>Fecha de emisión:</b> {ahora.strftime('%d/%m/%Y')}<br>
<b>Profesional a cargo:</b> {html.escape(nombre_prof)} — {html.escape(especialidad)}</p>
<h2>Datos del Paciente</h2>
<ul>
<li><b>Nombre:</b> {html.escape(str(nombre_pac))}</li>
<li><b>Edad:</b> {html.escape(str(edad_pac))} años</li>
<li><b>Peso Inicial:</b> {html.escape(str(peso_ini_str))}</li>
<li><b>Peso Actual Registrado:</b> {html.escape(str(peso_pac))} kg (Variación: {html.escape(str(var_peso_str))})</li>
<li><b>ID Sistema:</b> {html.escape(str(uid))}</li>
</ul>
{tabla_ev}
{bloque_pres}
<p style="margin-top:20px;">Constancia de seguimiento nutricional emitida mediante el sistema IA NutriBot.</p>
<div class="firma">Firma y Sello del Profesional</div>
</body></html>"""

        buffer = io.BytesIO(contenido_html.encode('utf-8'))
        buffer.seek(0)

        await query.message.reply_document(
            document=buffer,
            filename=f"Epicrisis_{uid}_{ahora.strftime('%Y%m%d')}.html",
            caption=f"📄 **Resumen de Historia Clínica (Epicrisis)** generado para el paciente `{uid}`.\n\n_Tip: Abrí este archivo `.html` directamente con Microsoft Word (clic derecho → Abrir con Word) para agregar tu membrete, editar y firmar._",
            parse_mode="Markdown"
        )
        await query.delete_message()
    except Exception as e:
        logger.error(f"Error generando epicrisis en HTML: {e}")
        await query.edit_message_text(f"❌ Error al generar el documento: {e}")

#======================================================================================================================================
#                    INICIO                      FUNCIONES PROFESIONALES                     
# =======================================================================================================================================

def obtener_ultimo_perfil_dict(u_id):
    try:
        perfil = obtener_perfil_usuario(u_id)
        if perfil:
            return perfil
    except Exception as e:
        logger.error(f"Error en obtener_ultimo_perfil_dict para {u_id}: {e}")
    return {}


def obtener_promedio_calorias_mes_actual(u_id, ahora):
    calorias_str = "S/D"
    try:
        df_u = obtener_datos_usuario(u_id)
        if not df_u.empty and 'Fecha' in df_u.columns:
            mes_actual_str = ahora.strftime("%Y-%m")
            df_u['Mes_Filtro'] = df_u['Fecha'].astype(str).str.slice(0, 7)
            df_mes = df_u[df_u['Mes_Filtro'] == mes_actual_str]
            if not df_mes.empty and 'Calorias' in df_mes.columns:
                df_pos = df_mes[df_mes['Calorias'].astype(float) > 0]
                dias_unicos = df_pos['Fecha'].astype(str).str.strip().nunique()
                if dias_unicos > 0:
                    prom_cal = float(df_pos['Calorias'].astype(float).sum()) / dias_unicos
                    calorias_str = f"{round(prom_cal)} kcal/día"
    except Exception as e:
        logger.error(f"Error en obtener_promedio_calorias_mes_actual para {u_id}: {e}")
    return calorias_str

def obtener_registros_presion(u_id):
    try:
        df_presion = obtener_datos_presion_db(u_id)
        if not df_presion.empty:
            return df_presion.to_dict(orient="records")
    except Exception as e:
        logger.error(f"Error al obtener registros de presión en Supabase para {u_id}: {e}")
    return []

def obtener_ultima_presion(recs_presion_all):
    presion_str = "S/D"
    try:
        if recs_presion_all:
            ult_pres = recs_presion_all[-1]
            sys = ult_pres.get("Alta", ult_pres.get("Sistolica", ult_pres.get("sistólica", ult_pres.get("sistolica", ""))))
            dia = ult_pres.get("Baja", ult_pres.get("Diastolica", ult_pres.get("diastólica", ult_pres.get("diastolica", ""))))
            if sys and dia:
                presion_str = f"{sys}/{dia} mmHg"
    except Exception as e:
        logger.error(f"Error al formatear última presión: {e}")
    return presion_str
        
async def _verificar_y_obtener_profesional(update: Update):
    prof_id = str(update.effective_user.id).strip()
    conn = None
    cur = None
    try:
        conn, cur = _asegurar_tabla_y_conectar("Profesionales", tipo_tabla="profesionales")
        query = """
            SELECT "User ID"
            FROM "Profesionales"
        """
        cur.execute(query)
        filas = cur.fetchall()

        for fila in filas:
            id_p = str(fila[0] or "").split('.')[0].strip()
            if id_p == prof_id:
                return prof_id
    except Exception as e:
        logger.error(f"Error en _verificar_y_obtener_profesional: {e}")
    finally:
        if cur:
            try: cur.close()
            except: pass
        if conn:
            try: conn.close()
            except: pass
    return None

def obtener_especialidad_profesional(prof_id):
    conn = None
    cur = None
    try:
        conn, cur = _asegurar_tabla_y_conectar("Profesionales", tipo_tabla="profesionales")
        query = """
            SELECT "User ID", "Especialidad"
            FROM "Profesionales"
        """
        cur.execute(query)
        filas = cur.fetchall()

        for fila in filas:
            id_p = str(fila[0] or "").split('.')[0].strip()
            if id_p == str(prof_id).strip():
                return str(fila[1] or "General").strip()
    except Exception as e:
        logger.error(f"Error en obtener_especialidad_profesional para {prof_id}: {e}")
    finally:
        if cur:
            try: cur.close()
            except: pass
        if conn:
            try: conn.close()
            except: pass
    return None

def obtener_pacientes_por_medico(prof_id):
    pacientes = []
    conn, cur = None, None
    try:
        prof_clean = str(prof_id).split('.')[0].strip()
        conn, cur = _asegurar_tabla_y_conectar("Usuarios", tipo_tabla="usuarios")
        query = """
            SELECT "User ID", "Nombre", "Estado"
            FROM "Usuarios"
            WHERE TRIM(SPLIT_PART("profesional", '.', 1)) = %s OR "profesional" = %s
        """
        cur.execute(query, (prof_clean, f"{prof_clean}.0"))
        filas = cur.fetchall()

        for fila in filas:
            u_id = str(fila[0] or "").split('.')[0].strip()
            nombre = fila[1] or "Sin Nombre"
            estado_str = str(fila[2] if fila[2] is not None else "0").strip().lower()
            if estado_str not in ['3', 'baja', 'suspendido']:
                pacientes.append({"user_id": u_id, "nombre": nombre})
    except Exception as e:
        logger.error(f"Error en obtener_pacientes_por_medico para {prof_id}: {e}")
    finally:
        if cur:
            try: cur.close()
            except: pass
        if conn:
            try: conn.close()
            except: pass
    return pacientes

# =======================================================================================================================================
#                    FINAL                      FUNCIONES PROFESIONALES                            FINAL
# =======================================================================================================================================

# =======================================================================================================================================
#                    INICIO                      COMANDO REGISTRAR                              INICIO
# =======================================================================================================================================

async def cmd_registrar_profesional(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Comando para que un profesional se dé de alta automáticamente en el sistema.
    Uso en Telegram: /registrar Juan Carlos Perez
    """
    user = update.effective_user
    user_id = user.id
    
    # Unimos todo el texto que mandó después del comando /registrar
    texto_ingresado = " ".join(context.args).strip() if context.args else ""
    
    # Validación estricta: Mínimo 10 caracteres para asegurar nombre y apellido
    if len(texto_ingresado) < 10:
        await update.message.reply_text(
            "⚠️ **Formato incorrecto.**\n\n"
            "Por favor, ingresá tu nombre y apellido completo junto al comando.\n"
            "Ejemplo: `/registrar Juan Carlos Perez`",
            parse_mode="Markdown"
        )
        return

    nombre_telegram = f"{user.first_name} {user.last_name or ''}".strip()
    
    # 1. Le respondemos al profesional confirmando la recepción
    mensaje_usuario = (
        f"✅ ¡Solicitud recibida, *{texto_ingresado}*!\n\n"
        "Hemos enviado tus datos al administrador para autorizar tu cuenta en el panel de supervisión clínica. "
        "A la brevedad quedará habilitado tu acceso."
    )
    await update.message.reply_text(mensaje_usuario, parse_mode="Markdown")
    
    # 2. Te reenviamos la alerta a VOS (el administrador) de forma automática
    mensaje_admin = (
        "🔔 **NUEVA SOLICITUD DE PROFESIONAL**\n\n"
        f"• Profesional: *{texto_ingresado}*\n"
        f"• Perfil de Telegram: {nombre_telegram}\n"
        f"• ID de Telegram: `{user_id}`\n\n"
        "*(Copia este ID para vincularlo a tu base de datos de profesionales).* "
    )
    
    try:
        await context.bot.send_message(
            chat_id=int(ADMIN_TELEGRAM_ID),
            text=mensaje_admin,
            parse_mode="Markdown"
        )
    except Exception as e:
        logger.error(f"Error al notificar al administrador sobre la solicitud de profesional: {e}")

  
# =======================================================================================================================================
#                    FINAL                      COMANDO REGISTRAR                            FINAL
# =======================================================================================================================================

# =============================================================================================================================================
#                   INICIO                      COMANDOS PROFESIONALES                             INICIO 
# =============================================================================================================================================

async def callback_editar_valor_clinico_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Maneja los botones del menú de edición clínica y le pide el nuevo valor al profesional."""
    query = update.callback_query
    await query.answer()

    data = query.data
    if data == "edit_val_volver":
        context.user_data.pop('campo_clinico_a_editar', None)
        await query.edit_message_text("🔙 Operación finalizada.", parse_mode="Markdown")
        return

    mapa_campos = {
        "edit_val_calorias": ("calorias_max", "Calorías / GET (kcal)", "2100", "1800-2100", "800 a 5000 kcal"),
        "edit_val_proteinas": ("proteinas_max", "Proteínas (g)", "120", "90-120", "20 a 350 g"),
        "edit_val_hidratos": ("hidratos_max", "Carbohidratos (g)", "220", "150-220", "20 a 600 g"),
        "edit_val_grasas": ("grasas_max", "Grasas (g)", "65", "45-65", "15 a 200 g"),
        "edit_val_peso": ("peso_etapa", "Peso de Etapa (kg)", "80.5", None, "30 a 250 kg")
    }

    if data in mapa_campos:
        campo_db, etiqueta, ej_uno, ej_rango, limites = mapa_campos[data]
        context.user_data['campo_clinico_a_editar'] = campo_db

        if ej_rango:
            instruccion = (
                f"✍️ **Modificar {etiqueta}**\n\n"
                f"• **Un solo valor** (ej: `{ej_uno}`): se guarda como máximo y el bot calcula el mínimo automáticamente.\n"
                f"• **Rango completo** (ej: `{ej_rango}`): se graban exactamente ambos valores.\n"
                f"• **Límites permitidos:** `{limites}`\n\n"
                "Escribí el valor a continuación (o `/x` para cancelar):"
            )
        else:
            instruccion = (
                f"✍️ **Modificar {etiqueta}**\n\n"
                f"• Ingresá un único valor numérico (ej: `{ej_uno}`).\n"
                f"• **Límites permitidos:** `{limites}`\n\n"
                "Escribí el valor a continuación (o `/x` para cancelar):"
            )

        await query.edit_message_text(instruccion, parse_mode="Markdown")

async def procesar_cambio_valor_clinico(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Captura el número o rango (min-max) escrito por el profesional, valida límites y actualiza Supabase."""
    campo_db = context.user_data.get('campo_clinico_a_editar')
    target_user_id = context.user_data.get('edit_medico_target_user')
    mes_actual = context.user_data.get('edit_medico_mes')

    if not campo_db or not target_user_id or not mes_actual:
        return False

    texto_ingresado = update.message.text.strip().replace(',', '.').replace(' ', '')

    limites_campo = {
        "calorias_max": (800.0, 5000.0, "kcal"),
        "proteinas_max": (20.0, 350.0, "g"),
        "hidratos_max": (20.0, 600.0, "g"),
        "grasas_max": (15.0, 200.0, "g"),
        "peso_etapa": (30.0, 250.0, "kg")
    }
    lim_min, lim_max, unidad = limites_campo.get(campo_db, (1.0, 9999.0, ""))

    try:
        es_rango = ('-' in texto_ingresado and not texto_ingresado.startswith('-'))
        if campo_db == "peso_etapa" and es_rango:
            await update.message.reply_text(
                f"⚠️ Para **Peso de Etapa** ingresá un único valor entre `{lim_min:.0f}` y `{lim_max:.0f} kg` (ej: `80.5`).",
                parse_mode="Markdown"
            )
            return True

        if es_rango:
            partes = texto_ingresado.split('-')
            if len(partes) != 2:
                raise ValueError()
            val_min = float(partes[0])
            val_max = float(partes[1])
            if val_min >= val_max:
                await update.message.reply_text(
                    "⚠️ En un rango, el **valor mínimo debe ser menor que el máximo** (ej: `1800-2100`). Volvé a intentarlo:",
                    parse_mode="Markdown"
                )
                return True
            if not (lim_min <= val_min <= lim_max) or not (lim_min <= val_max <= lim_max):
                await update.message.reply_text(
                    f"⚠️ **Valores fuera de rango clínico.** Ambos números deben estar entre `{lim_min:.0f}` y `{lim_max:.0f} {unidad}`. Volvé a intentarlo:",
                    parse_mode="Markdown"
                )
                return True
        else:
            val_max = float(texto_ingresado)
            if not (lim_min <= val_max <= lim_max):
                await update.message.reply_text(
                    f"⚠️ **Valor fuera de rango clínico.** Ingresá un número entre `{lim_min:.0f}` y `{lim_max:.0f} {unidad}`. Volvé a intentarlo:",
                    parse_mode="Markdown"
                )
                return True
            if campo_db == "calorias_max":
                val_min = max(lim_min, round(val_max - 300.0, 1))
            elif campo_db in ("proteinas_max", "hidratos_max", "grasas_max"):
                val_min = max(lim_min, round(val_max * 0.80, 1))
            else:
                val_min = val_max

        # Validación exitosa: limpiamos estado de espera
        context.user_data.pop('campo_clinico_a_editar', None)

        conn, cur = _asegurar_tabla_y_conectar("Valores_Clinicos_Profesional", tipo_tabla="valores_clinicos")
        cur.execute(
            'SELECT id FROM "Valores_Clinicos_Profesional" WHERE "user_id" = %s AND "mes" = %s LIMIT 1',
            (str(target_user_id), str(mes_actual))
        )
        if not cur.fetchone():
            perfil_u = obtener_perfil_usuario(target_user_id, mes_target=mes_actual) or {}
            peso_u = float(perfil_u.get('PESO', perfil_u.get('Peso', 70)) or 70)
            altura_u = float(perfil_u.get('ALTURA', perfil_u.get('Altura', 170)) or 170)
            edad_u = int(float(perfil_u.get('EDAD', perfil_u.get('Edad', 40)) or 40))
            sexo_u = str(perfil_u.get('GENERO', perfil_u.get('Sexo', 'M')) or 'M')
            peso_ideal = calcular_peso_ideal(sexo_u, altura_u, edad=edad_u)
            peso_etapa = calcular_peso_etapa(peso_u, peso_ideal, perfil_u.get('Ritmo', 'moderado'))
            tmb_u, get_u = calcular_tmb_y_get(peso_u, altura_u, edad_u, sexo_u, actividad=1.375)
            prof_actual_id = str(update.effective_user.id).strip()
            cur.execute("""
                INSERT INTO "Valores_Clinicos_Profesional"
                ("user_id", "prof_id", "mes", "tmb", "get", "peso_etapa", "calorias_min", "calorias_max", "proteinas_min", "proteinas_max", "hidratos_min", "hidratos_max", "grasas_min", "grasas_max", "fibras_min")
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                str(target_user_id), prof_actual_id, str(mes_actual), tmb_u, get_u, peso_etapa,
                max(800.0, get_u - 300.0), get_u, 80, 110, 150, 220, 45, 65, (25 if str(sexo_u).strip().lower() in ["femenino", "f", "mujer", "female"] else 30)
            ))
            conn.commit()

        if campo_db == "calorias_max":
            cur.execute("""
                UPDATE "Valores_Clinicos_Profesional"
                SET "calorias_min" = %s, "calorias_max" = %s, "get" = %s
                WHERE "user_id" = %s AND "mes" = %s
            """, (val_min, val_max, val_max, str(target_user_id), str(mes_actual)))
            resumen_val = f"`{val_min:.0f} - {val_max:.0f} kcal`"
        elif campo_db in ("proteinas_max", "hidratos_max", "grasas_max"):
            col_min = campo_db.replace("_max", "_min")
            query_upd = f'UPDATE "Valores_Clinicos_Profesional" SET "{col_min}" = %s, "{campo_db}" = %s WHERE "user_id" = %s AND "mes" = %s'
            cur.execute(query_upd, (val_min, val_max, str(target_user_id), str(mes_actual)))
            resumen_val = f"`{val_min:.0f} - {val_max:.0f} g`"
        else:
            query_upd = f'UPDATE "Valores_Clinicos_Profesional" SET "{campo_db}" = %s WHERE "user_id" = %s AND "mes" = %s'
            cur.execute(query_upd, (val_max, str(target_user_id), str(mes_actual)))
            resumen_val = f"`{val_max:.1f} kg`"

        conn.commit()
        cur.close()
        conn.close()

        kb_seg = InlineKeyboardMarkup([
            [InlineKeyboardButton("✏️ Modificar otro valor de este paciente", callback_data=f"edit_clinico_sel_{target_user_id}")],
            [InlineKeyboardButton("🔙 Finalizar", callback_data="edit_val_volver")]
        ])
        await update.message.reply_text(
            f"✅ **¡Valor clínico actualizado con éxito!**\n\n"
            f"• Paciente ID: `{target_user_id}`\n"
            f"• Período: `{mes_actual}`\n"
            f"• Nuevo registro (`{campo_db}`): {resumen_val}",
            reply_markup=kb_seg,
            parse_mode="Markdown"
        )
        return True

    except ValueError:
        await update.message.reply_text(
            "⚠️ Formato inválido. Ingresá un número (ej: `2100`) o un rango separado por guion (ej: `1800-2100`):",
            parse_mode="Markdown"
        )
        return True
    except Exception as e:
        context.user_data.pop('campo_clinico_a_editar', None)
        logger.error(f"Error al actualizar valor clínico en Supabase: {e}")
        await update.message.reply_text(f"❌ Ocurrió un error al actualizar la base de datos: {e}")
        return True

async def callback_gestion_solicitud_medico(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Maneja la respuesta del médico al aceptar o rechazar la solicitud de un nuevo paciente."""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    prof_id = str(query.from_user.id).strip()

    if not data.startswith("medico_aceptar_") and not data.startswith("medico_rechazar_"):
        return

    es_aceptacion = data.startswith("medico_aceptar_")
    target_user_id = data.replace("medico_aceptar_", "").replace("medico_rechazar_", "").strip()

    try:
        conn, cur = _asegurar_tabla_y_conectar("Usuarios", tipo_tabla="usuarios")
        
        if es_aceptacion:
            # 1. Pasar el profesional pendiente a la columna oficial "profesional" y limpiar el pendiente
            cur.execute("""
                UPDATE "Usuarios" 
                SET "profesional" = %s, "profesional_pendiente" = NULL 
                WHERE "User ID" = %s
            """, (prof_id, str(target_user_id)))
            conn.commit()

            # 2. Generar automáticamente los valores clínicos iniciales para el mes actual en la tabla de Supabase
            ahora = obtener_ahora_arg()
            mes_actual = ahora.strftime("%Y-%m")
            
            # Consultar biometría del usuario para calcular valores base
            cur.execute('SELECT "Sexo", "cintura_cm", "cuello_cm", "cadera_cm" FROM "Usuarios" WHERE "User ID" = %s', (str(target_user_id),))
            fila_u = cur.fetchone()
            
            perfil_u = obtener_perfil_usuario(target_user_id, mes_target=mes_actual) or {}
            peso_u = float(perfil_u.get('PESO', perfil_u.get('Peso', 70)))
            altura_u = float(perfil_u.get('ALTURA', perfil_u.get('Altura', 170)))
            edad_u = int(perfil_u.get('EDAD', perfil_u.get('Edad', 40)))
            sexo_u = str(fila_u[0] if fila_u and fila_u[0] else perfil_u.get('GENERO', 'M'))
            
            # Calcular metas y macros iniciales
            peso_ideal = calcular_peso_ideal(sexo_u, altura_u, edad=edad_u)
            peso_etapa = calcular_peso_etapa(peso_u, peso_ideal, perfil_u.get('Ritmo', 'moderado'))
            tmb, get_val = calcular_tmb_y_get(peso_u, altura_u, edad_u, sexo_u, actividad=1.375)
            
            # Insertar en la tabla Valores_Clinicos_Profesional
            try:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS "Valores_Clinicos_Profesional" (
                        id SERIAL PRIMARY KEY,
                        "user_id" TEXT,
                        "prof_id" TEXT,
                        "mes" TEXT,
                        "tmb" DOUBLE PRECISION,
                        "get" DOUBLE PRECISION,
                        "peso_etapa" DOUBLE PRECISION,
                        "calorias_min" DOUBLE PRECISION,
                        "calorias_max" DOUBLE PRECISION,
                        "proteinas_min" DOUBLE PRECISION,
                        "proteinas_max" DOUBLE PRECISION,
                        "hidratos_min" DOUBLE PRECISION,
                        "hidratos_max" DOUBLE PRECISION,
                        "grasas_min" DOUBLE PRECISION,
                        "grasas_max" DOUBLE PRECISION,
                        "fibras_min" DOUBLE PRECISION
                    );
                """)
                cur.execute("""
                    INSERT INTO "Valores_Clinicos_Profesional" 
                    ("user_id", "prof_id", "mes", "tmb", "get", "peso_etapa", "calorias_min", "calorias_max", "proteinas_min", "proteinas_max", "hidratos_min", "hidratos_max", "grasas_min", "grasas_max", "fibras_min")
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    str(target_user_id), prof_id, mes_actual, tmb, get_val, peso_etapa,
                    get_val - 300, get_val, 80, 110, 150, 220, 45, 65, (25 if str(sexo_u).strip().lower() in ["femenino", "f", "mujer", "female"] else 30)
                ))
                conn.commit()
            except Exception as e_vc:
                logger.error(f"Error al insertar valores clínicos iniciales: {e_vc}")

            cur.close()
            conn.close()

            # 3. Informar al médico y al paciente
            await query.edit_message_text(
                f"✅ **Paciente aceptado con éxito.**\n\n"
                f"El usuario con ID `{target_user_id}` ha sido vinculado oficialmente a su cuenta. "
                f"Se han generado sus valores clínicos iniciales para el período `{mes_actual}`. "
                f"Ya puede revisarlos o modificarlos desde el comando `/valores`.",
                parse_mode="Markdown"
            )
            
            try:
                msg_paciente = "🩺 **¡Buenas noticias!** Tu profesional a cargo ha aceptado la supervisión de tu cuenta. Tu seguimiento clínico ya se encuentra activo."
                await context.bot.send_message(chat_id=int(target_user_id), text=msg_paciente, parse_mode="Markdown")
            except Exception as e_notif_pac:
                logger.error(f"No se pudo notificar la aceptación al paciente {target_user_id}: {e_notif_pac}")

        else:
            # Si el médico rechaza, limpiamos el campo pendiente pero dejamos el genérico activo en el usuario
            cur.execute("""
                UPDATE "Usuarios" 
                SET "profesional_pendiente" = NULL 
                WHERE "User ID" = %s
            """, (str(target_user_id),))
            conn.commit()
            cur.close()
            conn.close()

            await query.edit_message_text(
                f"❌ **Solicitud rechazada.**\nEl usuario con ID `{target_user_id}` continuará operando de forma autónoma con el sistema genérico.",
                parse_mode="Markdown"
            )
            
            try:
                msg_paciente = "ℹ️ Te informamos que tu solicitud de vinculación con el profesional ingresado no pudo ser procesada en este momento. Tu cuenta continúa operando de forma autónoma."
                await context.bot.send_message(chat_id=int(target_user_id), text=msg_paciente, parse_mode="Markdown")
            except Exception as e_notif_pac_rec:
                logger.error(f"No se pudo notificar el rechazo al paciente {target_user_id}: {e_notif_pac_rec}")

    except Exception as e:
        logger.error(f"Error crítico en gestión de solicitud médica para usuario {target_user_id}: {e}")
        await query.edit_message_text(f"❌ Ocurrió un error al procesar la respuesta: {e}")
        
async def cmd_editar_valores_clinicos(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Comando para que el médico despliegue el menú de pacientes y seleccione 
    a cuál desea revisarle o modificarle los valores clínicos.
    Uso: /valores
    """
    prof_id = str(update.effective_user.id).strip()
    
    # Validar si es profesional autorizado
    especialidad_prof = obtener_especialidad_profesional(prof_id)
    if not especialidad_prof:
        await update.message.reply_text("⛔ **Acceso denegado:** Este comando es exclusivo para profesionales registrados.", parse_mode="Markdown")
        return

    pacientes = obtener_pacientes_por_medico(prof_id)
    if not pacientes:
        await update.message.reply_text("📋 No tenés pacientes activos asignados en este momento.", parse_mode="Markdown")
        return

    # Armar teclado interactivo con el nombre y el ID del paciente
    keyboard = []
    for pac in pacientes:
        u_id = str(pac["user_id"])
        nombre = pac["nombre"]
        # Texto del botón claro: Nombre e ID
        btn_text = f"👤 {nombre} (ID: {u_id})"
        callback_data = f"edit_clinico_sel_{u_id}"
        keyboard.append([InlineKeyboardButton(btn_text, callback_data=callback_data)])

    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "🎛️ **Panel de Modificación Clínica**\n\n"
        "Seleccioná el paciente cuyos valores de referencia deseas consultar o corregir:",
        reply_markup=reply_markup,
        parse_mode="Markdown"
    )
    
async def callback_seleccionar_paciente_clinico(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Maneja la selección del paciente y muestra sus valores clínicos actuales del mes."""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    if not data.startswith("edit_clinico_sel_"):
        return

    target_user_id = data.replace("edit_clinico_sel_", "").strip()
    ahora = obtener_ahora_arg()
    mes_actual = ahora.strftime("%Y-%m")

    # Guardar en contexto para los siguientes pasos de edición
    context.user_data['edit_medico_target_user'] = target_user_id
    context.user_data['edit_medico_mes'] = mes_actual

    # Obtener valores actuales (si los hay en la tabla del profesional o los calculados)
    valores = obtener_valores_clinicos_profesional(target_user_id, mes_actual)

    if not valores:
        texto_valores = (
            f"⚠️ No se encontraron valores personalizados para el usuario `{target_user_id}` en el período `{mes_actual}`.\n"
            "Se están utilizando los valores estándar calculados por las fórmulas del sistema."
        )
    else:
        texto_valores = (
            f"📋 **Valores Clínicos Actuales ({mes_actual})**\n"
            f"👤 Paciente ID: `{target_user_id}`\n\n"
            f"• **TMB:** `{valores.get('tmb', 0)} kcal`\n"
            f"• **GET:** `{valores.get('get', 0)} kcal`\n"
            f"• **Peso Etapa:** `{valores.get('peso_etapa', 0)} kg`\n"
            f"• **Calorías Mín-Máx:** `{valores.get('calorias_min', 0)} - {valores.get('calorias_max', 0)} kcal`\n"
            f"• **Proteínas Mín-Máx:** `{valores.get('proteinas_min', 0)} - {valores.get('proteinas_max', 0)} g`\n"
            f"• **Hidratos Mín-Máx:** `{valores.get('hidratos_min', 0)} - {valores.get('hidratos_max', 0)} g`\n"
            f"• **Grasas Mín-Máx:** `{valores.get('grasas_min', 0)} - {valores.get('grasas_max', 0)} g`\n"
        )

    # Botones para que el médico elija qué modificar
    keyboard = [
        [InlineKeyboardButton("🔥 Modificar Calorías/GET", callback_data="edit_val_calorias")],
        [InlineKeyboardButton("🥩 Modificar Proteínas", callback_data="edit_val_proteinas")],
        [InlineKeyboardButton("🍞 Modificar Carbohidratos", callback_data="edit_val_hidratos")],
        [InlineKeyboardButton("🥑 Modificar Grasas", callback_data="edit_val_grasas")],
        [InlineKeyboardButton("⚖️ Modificar Peso de Etapa", callback_data="edit_val_peso")],
        [InlineKeyboardButton("🔙 Volver al Listado", callback_data="edit_val_volver")]
    ]
    
    await query.edit_message_text(texto_valores, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
    
async def cmd_pacientes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Comando para que el profesional vea el listado de sus pacientes y genere un reporte PDF avanzado (hasta 6 meses con promedios mensuales)."""
    prof_id = str(update.effective_user.id).strip()
    
    msg_espera = await update.message.reply_text("⏳ **Buscando pacientes y procesando historial clínico (últimos 6 meses)...**", parse_mode="Markdown")

    try:
        especialidad_prof = obtener_especialidad_profesional(prof_id)

        if not especialidad_prof:
            await msg_espera.edit_text("⛔ **Acceso denegado:** Este comando es exclusivo para profesionales registrados.", parse_mode="Markdown")
            return

        pacientes_del_medico = obtener_pacientes_por_medico(prof_id)

        if not pacientes_del_medico:
            await msg_espera.edit_text("ℹ️ No tenés pacientes activos asignados en este momento.", parse_mode="Markdown")
            return

        # Si se pasa /pacientes <ID>, muestra últimos 3 días + PDF de presión
        if context.args:
            target_uid = context.args[0].strip().split('.')[0]
            pac_obj = next((p for p in pacientes_del_medico if str(p["user_id"]) == target_uid), None)
            if not pac_obj:
                await msg_espera.edit_text(f"⚠️ El paciente `{target_uid}` no figura en tu cartera activa.", parse_mode="Markdown")
                return

            ahora = obtener_ahora_arg()
            df_u = await asyncio.to_thread(obtener_datos_usuario, target_uid)
            txt_det = f"🩺 <b>Detalle en Consulta — {html.escape(str(pac_obj['nombre']))}</b> (ID: <code>{target_uid}</code>)\n\n"
            if df_u.empty or 'Fecha' not in df_u.columns:
                txt_det += "⚠️ Sin ingestas registradas."
            else:
                fechas_ult = sorted(df_u['Fecha'].astype(str).str.strip().unique())[-3:]
                for f_d in reversed(fechas_ult):
                    df_d = df_u[df_u['Fecha'].astype(str).str.strip() == f_d]
                    c_in = df_d[df_d['Calorias'] > 0]['Calorias'].sum()
                    c_out = abs(df_d[df_d['Calorias'] < 0]['Calorias'].sum())
                    txt_det += f"📅 <b>{html.escape(str(f_d))}</b> (In: <code>{c_in:.0f}</code> | Quem: <code>{c_out:.0f}</code> kcal)\n"
                    for _, r in df_d.iterrows():
                        txt_det += f"  • <i>{html.escape(str(r.get('Momento','')))}</i>: {html.escape(str(r.get('Alimento',''))[:45])} (<code>{float(r.get('Calorias',0)):.0f}</code> kcal)\n"
                    txt_det += "\n"

            await msg_espera.edit_text(txt_det[:4000], parse_mode="HTML")

            df_pres = await asyncio.to_thread(obtener_datos_presion_db, target_uid)
            if not df_pres.empty and 'Fecha_Dia' in df_pres.columns:
                df_pres['Mes_P'] = df_pres['Fecha_Dia'].astype(str).str.slice(0, 7)
                mes_p = ahora.strftime("%Y-%m")
                if mes_p not in df_pres['Mes_P'].values:
                    mes_p = sorted(df_pres['Mes_P'].dropna().unique())[-1]
                df_pm = df_pres[df_pres['Mes_P'] == mes_p]
                if not df_pm.empty:
                    buf_p = io.BytesIO()
                    doc_p = SimpleDocTemplate(buf_p, pagesize=letter, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
                    st_p = getSampleStyleSheet()
                    hs = ParagraphStyle('HS', parent=st_p['Normal'], fontSize=9, textColor=colors.white, fontName='Helvetica-Bold', alignment=1)
                    bs = ParagraphStyle('BS', parent=st_p['Normal'], fontSize=9, textColor=colors.HexColor('#1E293B'))
                    el_p = [
                        Paragraph(f"<b>Reporte de Presión Arterial — {pac_obj['nombre']} ({mes_p})</b>", st_p['Heading1']),
                        HRFlowable(width="100%", thickness=1, color=colors.HexColor('#2563EB'), spaceAfter=10)
                    ]
                    td = [[Paragraph("Fecha", hs), Paragraph("Alta", hs), Paragraph("Baja", hs), Paragraph("Pulso", hs), Paragraph("Nota", hs)]]
                    for _, rp in df_pm.iterrows():
                        td.append([
                            Paragraph(str(rp.get('Fecha_Hora', rp.get('Fecha_Dia', ''))), bs),
                            Paragraph(f"{float(rp.get('Alta',0)):.0f}", bs),
                            Paragraph(f"{float(rp.get('Baja',0)):.0f}", bs),
                            Paragraph(f"{float(rp.get('Pulsaciones',0)):.0f}" if float(rp.get('Pulsaciones',0)) > 0 else "-", bs),
                            Paragraph(str(rp.get('Nota', '')), bs)
                        ])
                    tp = Table(td, colWidths=[110, 65, 65, 65, 225])
                    tp.setStyle(TableStyle([
                        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#2563EB')),
                        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E1'))
                    ]))
                    el_p.append(tp)
                    doc_p.build(el_p)
                    buf_p.seek(0)
                    await update.message.reply_document(
                        document=buf_p,
                        filename=f"Presion_{target_uid}_{mes_p}.pdf",
                        caption=f"🩸 **Presión Arterial — {pac_obj['nombre']} ({mes_p})**",
                        parse_mode="Markdown"
                    )
            return

        ahora = obtener_ahora_arg()
        meses_a_evaluar = []
        for i in range(6):
            mes_calculado = ahora - timedelta(days=i * 30)
            m_str = mes_calculado.strftime("%Y-%m")
            if m_str not in meses_a_evaluar:
                meses_a_evaluar.append(m_str)
        meses_a_evaluar = sorted(list(set(meses_a_evaluar)))[-6:]

        texto_reporte = f"📋 <b>Listado de Pacientes Asignados</b>\n🩺 <i>Especialidad:</i> <code>{html.escape(str(especialidad_prof))}</code>\n\n"
        datos_para_pdf = []

        for pac in pacientes_del_medico:
            u_id = pac["user_id"]
            nombre = pac["nombre"]
            
            perfil_dict = obtener_ultimo_perfil_dict(u_id)
            peso_val = (perfil_dict.get("Peso") or perfil_dict.get("peso_actual")) if perfil_dict else None
            peso_str = f"{float(peso_val):.1f} kg" if peso_val and float(peso_val) > 0 else "S/D"

            recs_presion_all = obtener_registros_presion(u_id)
            presion_str = obtener_ultima_presion(recs_presion_all)
            calorias_str = obtener_promedio_calorias_mes_actual(u_id, ahora)

            texto_reporte += (
                f"👤 <b>{html.escape(str(nombre))}</b> (ID: <code>{u_id}</code>)\n"
                f"• ⚖️ Peso: <code>{html.escape(str(peso_str))}</code>\n"
                f"• 🩸 Presión: <code>{html.escape(str(presion_str))}</code>\n"
                f"• 🔥 Prom. Calorías: <code>{html.escape(str(calorias_str))}</code>\n"
                "--------------------------------------------------\n"
            )

            historial_6m = []
            
            df_u = await asyncio.to_thread(obtener_datos_usuario, u_id) 
            if not df_u.empty and 'Fecha' in df_u.columns:
                df_u['Mes_Filtro'] = df_u['Fecha'].str.slice(0, 7)

            for m_str in meses_a_evaluar:
                prom_cons_m = 0
                prom_quem_m = 0
                prom_neto_m = 0
                prom_prot_m = 0
                prom_gras_m = 0
                prom_carb_m = 0
                prom_fibr_m = 0

                if not df_u.empty and 'Mes_Filtro' in df_u.columns:
                    df_m = df_u[df_u['Mes_Filtro'] == m_str]
                    if not df_m.empty:
                        metricas_m = calcular_metricas_mensuales(df_m, perfil_dict, user_id=u_id, mes_str=m_str)
                        prom_cons_m = metricas_m.get("prom_cal", 0)
                        prom_quem_m = metricas_m.get("prom_quem", 0)
                        prom_neto_m = metricas_m.get("prom_bal_neto", 0)
                        prom_prot_m = metricas_m.get("prom_prot", 0)
                        prom_gras_m = metricas_m.get("prom_gras", 0)
                        prom_carb_m = metricas_m.get("prom_carb", 0)
                        prom_fibr_m = metricas_m.get("prom_fibr", 0)

                historial_6m.append({
                    "mes": m_str,
                    "cal_cons": prom_cons_m,
                    "cal_quem": prom_quem_m,
                    "bal_neto": prom_neto_m,
                    "proteinas": prom_prot_m,
                    "grasas": prom_gras_m,
                    "carbohidratos": prom_carb_m,
                    "fibras": prom_fibr_m
                })

            datos_para_pdf.append({
                "nombre": nombre,
                "user_id": u_id,
                "historial": historial_6m
            })

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=20, leftMargin=20, topMargin=30, bottomMargin=30)
        styles = getSampleStyleSheet()
        elements = []

        elements.append(Paragraph(f"<b>Reporte Clínico Consolidado Promedio ({especialidad_prof})</b>", styles['Heading1']))
        elements.append(Paragraph(f"Generado el: {ahora.strftime('%Y-%m-%d')} | Historial de Promedios de los Últimos 6 Meses", styles['Normal']))
        elements.append(Spacer(1, 15))

        header_style = ParagraphStyle('HeaderStyle', parent=styles['Normal'], fontSize=8, leading=10, textColor=colors.white, fontName='Helvetica-Bold', alignment=1)
        body_style = ParagraphStyle('BodyStyle', parent=styles['Normal'], fontSize=8, leading=10, textColor=colors.HexColor('#1E293B'), alignment=1)

        for d in datos_para_pdf:
            elements.append(Paragraph(f"<b>Paciente: {d['nombre']} (ID: {d['user_id']})</b>", styles['Heading2']))
            elements.append(Spacer(1, 4))
            
            hist_data = [[
                Paragraph("Mes", header_style),
                Paragraph("Cal. Consumid.", header_style),
                Paragraph("Cal. Quemad.", header_style),
                Paragraph("Bal. Neto", header_style),
                Paragraph("Proteínas (g)", header_style),
                Paragraph("Grasas (g)", header_style),
                Paragraph("Carbohidr. (g)", header_style),
                Paragraph("Fibras (g)", header_style)
            ]]

            for h in d["historial"]:
                hist_data.append([
                    Paragraph(h["mes"], body_style),
                    Paragraph(f"{h['cal_cons']} kcal", body_style),
                    Paragraph(f"{h['cal_quem']} kcal", body_style),
                    Paragraph(f"{h['bal_neto']} kcal", body_style),
                    Paragraph(f"{h['proteinas']} g", body_style),
                    Paragraph(f"{h['grasas']} g", body_style),
                    Paragraph(f"{h['carbohidratos']} g", body_style),
                    Paragraph(f"{h['fibras']} g", body_style)
                ])
            
            # Ancho total ajustado para la hoja tamaño carta (Letter = 612 pt de ancho - 40 pt de márgenes = 572 pt disponibles)
            t_hist = Table(hist_data, colWidths=[65, 75, 75, 70, 70, 70, 77, 70])
            t_hist.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#2563EB")),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ]))
            elements.append(t_hist)
            elements.append(Spacer(1, 15))

        doc.build(elements)
        buffer.seek(0)

        esp_limpia = re.sub(r'[^\w\s]', '', especialidad_prof).replace(' ', '_')

        await msg_espera.delete()
        for _bloque in _dividir_texto_telegram(texto_reporte):
            await update.message.reply_text(_bloque, parse_mode="HTML")
        await update.message.reply_document(
            document=buffer,
            filename=f"Reporte_Promedios_Clinicos_{esp_limpia}_{ahora.strftime('%Y-%m')}.pdf",
            caption="📄 **Reporte clínico mensual consolidado generado con éxito.**",
            parse_mode="Markdown"
        )

    except Exception as e:
        logger.error(f"Error al generar listado de pacientes para el profesional {prof_id}: {e}")
        await msg_espera.edit_text(f"❌ Ocurrió un error al procesar el listado clínico: {e}")

async def cmd_enviar_informe_actual(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Comando para que el profesional seleccione un paciente de su lista y envíe el informe PDF.
    Uso: /informe
    """
    try:
        prof_id = await _verificar_y_obtener_profesional(update)
        if not prof_id:
            await update.message.reply_text("⛔ No tenés permisos para ejecutar este comando o no estás registrado como profesional.")
            return

        pacientes = obtener_pacientes_por_medico(prof_id)
        
        if not pacientes:
            await update.message.reply_text("📋 No tenés pacientes activos asignados en este momento.")
            return

        keyboard = []
        for pac in pacientes:
            callback_data = f"enviar_inf_{pac['user_id']}"
            keyboard.append([InlineKeyboardButton(f"👤 {pac['nombre']}", callback_data=callback_data)])

        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            "📊 **Generación de Informe Médico**\nSeleccioná el paciente al que deseas enviarle el informe del período:",
            parse_mode="Markdown",
            reply_markup=reply_markup
        )

    except Exception as e:
        logger.error(f"Error en cmd_enviar_informe_actual: {e}", exc_info=True)
        await update.message.reply_text("⚠️ Ocurrió un error al procesar la solicitud del informe.")

async def callback_enviar_informe_paciente(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Paso 1: Muestra los promedios del paciente en pantalla y le da opciones al médico antes de enviar."""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    if not data.startswith("enviar_inf_"):
        return

    target_user_id = data.replace("enviar_inf_", "").strip()
    ahora = obtener_ahora_arg()
    mes_actual = ahora.strftime("%Y-%m")

    # Guardar en contexto el paciente seleccionado
    context.user_data['informe_medico_target'] = target_user_id
    context.user_data['informe_medico_mes'] = mes_actual

    try:
        # Obtener datos y calcular métricas del mes actual para la previsualización
        df_u = await asyncio.to_thread(obtener_datos_usuario, target_user_id) 
        perfil = obtener_perfil_usuario(target_user_id, mes_target=mes_actual) or {}
        
        if not df_u.empty and 'Fecha' in df_u.columns:
            df_u['Mes_Filtro'] = df_u['Fecha'].str.slice(0, 7)
            df_mes = df_u[df_u['Mes_Filtro'] == mes_actual]
        else:
            df_mes = pd.DataFrame()

        if df_mes.empty:
            resumen_txt = f"⚠️ El paciente con ID `{target_user_id}` no tiene registros cargados en el período actual (`{mes_actual}`).\n¿Desea enviarle el informe de todas formas?"
        else:
            m = calcular_metricas_mensuales(df_mes, perfil, user_id=target_user_id, mes_str=mes_actual)
            resumen_txt = (
                f"📋 **Previsualización de Informe Mensual ({mes_actual})**\n"
                f"👤 Paciente ID: `{target_user_id}`\n\n"
                f"• 🔥 Cal. Consumidas: `{m.get('prom_cal', 0)} kcal/día`\n"
                f"• ⚡ Cal. Quemadas: `{m.get('prom_quem', 0)} kcal/día`\n"
                f"• ⚖️ Balance Neto: `{m.get('prom_bal_neto', 0)} kcal/día`\n"
                f"• 🥩 Proteínas: `{m.get('prom_prot', 0)} g/día`\n"
                f"• 🥑 Grasas: `{m.get('prom_gras', 0)} g/día`\n"
                f"• 🍞 Carbohidratos: `{m.get('prom_carb', 0)} g/día`\n"
                f"• 🌾 Fibras: `{m.get('prom_fibr', 0)} g/día`\n\n"
                f"¿Cómo desea proceder con el envío?"
            )

        # Botones de decisión para el médico
        keyboard = [
            [InlineKeyboardButton("🚀 Enviar Directamente", callback_data=f"inf_dir_{target_user_id}")],
            [InlineKeyboardButton("✏️ Escribir Nota y Enviar", callback_data=f"inf_nota_{target_user_id}")],
            [InlineKeyboardButton("❌ Cancelar", callback_data="inf_cancelar")]
        ]
        
        await query.edit_message_text(resumen_txt, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

    except Exception as e:
        logger.error(f"Error al previsualizar informe para el paciente {target_user_id}: {e}")
        await query.edit_message_text(f"❌ Ocurrió un error al procesar la previsualización: {e}")


async def callback_acciones_informe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Maneja las acciones de envío directo o solicitud de nota para el informe."""
    query = update.callback_query
    await query.answer()
    data = query.data
    prof_id = str(query.from_user.id).strip()

    if data.startswith("inf_dir_"):
        target_user_id = data.replace("inf_dir_", "").strip()
        mes_target = context.user_data.get('informe_medico_mes', obtener_ahora_arg().strftime("%Y-%m"))
        
        await query.edit_message_text(f"⏳ Generando y enviando informe al paciente `{target_user_id}`...", parse_mode="Markdown")
        
        try:
            exito = await procesar_y_enviar_informe_mensual(context, user_id=int(target_user_id), chat_destino=int(target_user_id), mes_target=mes_target, forzar_envio=True)
            
            if exito:
                # Notificar al paciente que su médico le envió una actualización
                await context.bot.send_message(chat_id=int(target_user_id), text="🩺 **Tu profesional a cargo te ha enviado una actualización de tu informe clínico mensual.**", parse_mode="Markdown")
                await query.edit_message_text(f"✅ **Informe enviado con éxito** al paciente con ID `{target_user_id}`.", parse_mode="Markdown")
            else:
                await query.edit_message_text(f"⚠️ No se pudo generar o enviar el informe al paciente `{target_user_id}` (quizás falten registros).", parse_mode="Markdown")
        except Exception as e:
            logger.error(f"Error en envío directo de informe por médico {prof_id}: {e}")
            await query.edit_message_text(f"❌ Error al enviar el informe: {e}")

    elif data.startswith("inf_nota_"):
        target_user_id = data.replace("inf_nota_", "").strip()
        context.user_data['esperando_nota_informe_para'] = target_user_id
        
        await query.edit_message_text(
            f"✅ Paciente seleccionado (ID: `{target_user_id}`).\n\n"
            "✍️ **Escribí a continuación la nota u observación médica** que querés adjuntar al informe:",
            parse_mode="Markdown"
        )

    elif data == "inf_cancelar":
        context.user_data.pop('informe_medico_target', None)
        context.user_data.pop('informe_medico_mes', None)
        await query.edit_message_text("❌ Operación cancelada.", parse_mode="Markdown")

async def procesar_texto_nota_informe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Captura la nota escrita por el médico, genera el informe y lo envía al paciente."""
    target_user_id = context.user_data.get('esperando_nota_informe_para')
    if not target_user_id:
        return False # No era una nota de informe, dejar pasar

    prof_id = str(update.effective_user.id).strip()
    nota_texto = update.message.text.strip()
    mes_target = context.user_data.get('informe_medico_mes', obtener_ahora_arg().strftime("%Y-%m"))
    
    # Limpiar estados del contexto
    context.user_data.pop('esperando_nota_informe_para', None)
    context.user_data.pop('informe_medico_target', None)
    context.user_data.pop('informe_medico_mes', None)

    try:
        msg_esp = await update.message.reply_text("⏳ **Generando informe con la nota médica adjunta...**", parse_mode="Markdown")
        
        exito = await procesar_y_enviar_informe_mensual(context, user_id=int(target_user_id), chat_destino=int(target_user_id), mes_target=mes_target, forzar_envio=True)
        
        if exito:
            # Enviar la nota personalizada del médico al paciente
            mensaje_paciente = f"🩺 <b>Nota de tu profesional a cargo:</b>\n\n\"{html.escape(nota_texto)}\""
            await context.bot.send_message(chat_id=int(target_user_id), text=mensaje_paciente, parse_mode="HTML")
            
            await msg_esp.edit_text(f"✅ **Informe y nota médica enviados correctamente** al paciente con ID `{target_user_id}`.", parse_mode="Markdown")
        else:
            await msg_esp.edit_text(f"⚠️ No se pudo generar el informe para el paciente `{target_user_id}`.", parse_mode="Markdown")
        
        return True
    except Exception as e:
        logger.error(f"Error al enviar informe con nota desde el profesional {prof_id}: {e}")
        await update.message.reply_text(f"❌ Ocurrió un error al procesar el envío: {e}")
        return True

async def cmd_enviar_nota_paciente(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Comando interactivo por botones para que el profesional seleccione al paciente 
    al que desea enviarle una nota o indicación médica.
    Uso: /nota 
    """
    prof_id = str(update.effective_user.id).strip()
    
    especialidad_prof = obtener_especialidad_profesional(prof_id)
    if not especialidad_prof:
        await update.message.reply_text("⛔ **Acceso denegado:** Este comando es exclusivo para profesionales registrados.", parse_mode="Markdown")
        return

    pacientes = obtener_pacientes_por_medico(prof_id)
    if not pacientes:
        await update.message.reply_text("📋 No tenés pacientes activos asignados en este momento para enviarles notas.", parse_mode="Markdown")
        return

    # Armar teclado interactivo dinámico con los pacientes del médico
    keyboard = []
    for pac in pacientes:
        u_id = str(pac["user_id"])
        nombre = pac["nombre"]
        btn_text = f"👤 {nombre} (ID: {u_id})"
        callback_data = f"selec_nota_pac_{u_id}"
        keyboard.append([InlineKeyboardButton(btn_text, callback_data=callback_data)])

    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "📝 **Envío de Nota Médica**\n\n"
        "Seleccioná de la lista al paciente al que querés enviarle una indicación:",
        reply_markup=reply_markup,
        parse_mode="Markdown"
    )


async def callback_seleccionar_paciente_nota(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Maneja la selección del paciente por botón para la nota y activa el estado de espera del mensaje."""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    if not data.startswith("selec_nota_pac_"):
        return

    target_user_id = data.replace("selec_nota_pac_", "").strip()
    
    # Guardar el ID objetivo en el contexto del usuario para capturar su siguiente mensaje de texto
    context.user_data['esperando_texto_nota_para'] = target_user_id

    await query.edit_message_text(
        f"✅ Paciente seleccionado (ID: `{target_user_id}`).\n\n"
        "✍️ **Escribí a continuación el texto de la nota o indicación** que querés enviarle:",
        parse_mode="Markdown"
    )


async def procesar_texto_nota_medica(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Captura el texto escrito por el médico tras haber seleccionado al paciente y se lo envía."""
    target_user_id = context.user_data.get('esperando_texto_nota_para')
    if not target_user_id:
        return False # No era una nota pendiente, dejar pasar a otros message handlers

    prof_id = str(update.effective_user.id).strip()
    nota_texto = update.message.text.strip()
    
    # Limpiar estado del contexto
    context.user_data.pop('esperando_texto_nota_para', None)

    especialidad_prof = obtener_especialidad_profesional(prof_id)

    try:
        mensaje_paciente = (
            f"🩺 <b>Indicación de tu profesional a cargo ({html.escape(str(especialidad_prof))}):</b>\n\n"
            f"\"{html.escape(nota_texto)}\""
        )
        
        await context.bot.send_message(chat_id=int(target_user_id), text=mensaje_paciente, parse_mode="HTML")
        await update.message.reply_text(f"✅ **Nota enviada correctamente** al paciente con ID `{target_user_id}`.", parse_mode="Markdown")
        return True
    except Exception as e:
        logger.error(f"Error al enviar nota interactiva del profesional {prof_id} al paciente {target_user_id}: {e}")
        await update.message.reply_text(f"❌ Ocurrió un error al enviar la nota: {e}")
        return True


async def cmd_generar_manual_pdf(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Comando /manual: Muestra el resumen de comandos profesionales en pantalla
    y envía el archivo profesional.pdf directamente por Telegram.
    """
    prof_id = str(update.effective_user.id).strip()
    
    especialidad_prof = obtener_especialidad_profesional(prof_id)
    if not especialidad_prof:
        await update.message.reply_text("⛔ **Acceso denegado:** Este comando es exclusivo para profesionales registrados.", parse_mode="Markdown")
        return

    resumen_comandos = (
        "🩺 **Panel de Control — Guía de Comandos Profesionales**\n\n"
        "• `/pacientes`: Reporte clínico consolidado en PDF (últimos 6 meses) o `/pacientes ID` para ver últimos 3 días y PDF de presión.\n"
        "• `/alertas`: Escáner en vivo solo con pacientes que presentan desvíos o inactividad.\n"
        "• `/informe`: Previsualiza y reenvía el informe mensual en PDF (con o sin nota).\n"
        "• `/valores`: Consulta metas actuales y modifica Calorías/GET, Proteínas, Carbohidratos, Grasas y Peso de Etapa.\n"
        "• `/nota`: Envía indicaciones médicas directas y unidireccionales a un paciente.\n"
        "• `/anuncio`: Envía un mensaje masivo a todos tus pacientes activos.\n"
        "• `/epicrisis` (o `/obrasocial`): Genera el resumen de historia clínica editable (`.html` para Word).\n"
        "• `/baja`: Desvincula un paciente de tu cartera mediante menú interactivo.\n• `/manual`: Muestra esta guía y descarga el manual completo en PDF."
    )
    await update.message.reply_text(resumen_comandos, parse_mode="Markdown")

    import os
    rutas_posibles = [
        os.path.join("static", "profesional.pdf"),
        "profesional.pdf"
    ]
    ruta_encontrada = next((r for r in rutas_posibles if os.path.exists(r)), None)

    if ruta_encontrada:
        try:
            with open(ruta_encontrada, 'rb') as f_pdf:
                await update.message.reply_document(
                    document=f_pdf,
                    filename="Manual_Profesional_IA_NutriBot.pdf",
                    caption="📄 **Manual Operativo Oficial para Profesionales (PDF).**",
                    parse_mode="Markdown"
                )
        except Exception as e:
            logger.error(f"Error enviando profesional.pdf a {prof_id}: {e}")
            await update.message.reply_text("❌ Ocurrió un error al enviar el archivo PDF.")
    else:
        await update.message.reply_text("⚠️ El archivo `profesional.pdf` aún no se encuentra cargado en el servidor.", parse_mode="Markdown")
# ==========================================================================================================================================
#                    FINAL                      COMANDOS PROFESIONALES                               FINAL  
# ==========================================================================================================================================




async def cmd_baja_paciente(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Comando /baja: Despliega botones con los pacientes activos para desvincular uno."""
    prof_id = str(update.effective_user.id).strip()
    if not obtener_especialidad_profesional(prof_id):
        await update.message.reply_text("⛔ **Acceso denegado:** Este comando es exclusivo para profesionales registrados.", parse_mode="Markdown")
        return

    pacientes = obtener_pacientes_por_medico(prof_id)
    if not pacientes:
        await update.message.reply_text("📋 No tenés pacientes activos asignados en este momento.", parse_mode="Markdown")
        return

    keyboard = [
        [InlineKeyboardButton(f"👤 {p['nombre']} (ID: {p['user_id']})", callback_data=f"baja_pac_sel_{p['user_id']}")]
        for p in pacientes
    ]
    keyboard.append([InlineKeyboardButton("❌ Cancelar", callback_data="baja_pac_cancel")])

    await update.message.reply_text(
        "📤 **Desvincular Paciente (Alta / Baja de Cartera)**\n\n"
        "Seleccioná el paciente que deseás desvincular de tu seguimiento:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

async def callback_baja_paciente(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Confirma y ejecuta la desvinculación del paciente pasando su profesional a 123456789."""
    query = update.callback_query
    await query.answer()
    data = query.data
    prof_id = str(query.from_user.id).strip()

    if data == "baja_pac_cancel":
        await query.edit_message_text("❌ Operación cancelada.")
        return

    if data.startswith("baja_pac_sel_"):
        uid = data.replace("baja_pac_sel_", "").strip()
        pacientes = obtener_pacientes_por_medico(prof_id)
        pac = next((p for p in pacientes if str(p["user_id"]) == uid), None)
        nombre = pac["nombre"] if pac else f"ID {uid}"

        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ Sí, desvincular", callback_data=f"baja_pac_conf_{uid}")],
            [InlineKeyboardButton("❌ Cancelar", callback_data="baja_pac_cancel")]
        ])
        await query.edit_message_text(
            f"⚠️ **Confirmación de Desvinculación**\n\n"
            f"¿Estás seguro que deseás desvincular a **{nombre}** (ID: `{uid}`) de tu lista de pacientes?\n\n"
            f"_El paciente pasará a operar de forma autónoma (ID genérico `123456789`)._",
            reply_markup=keyboard,
            parse_mode="Markdown"
        )
        return

    if data.startswith("baja_pac_conf_"):
        uid = data.replace("baja_pac_conf_", "").strip()
        try:
            conn, cur = _asegurar_tabla_y_conectar("Usuarios", tipo_tabla="usuarios")
            cur.execute(
                'UPDATE "Usuarios" SET "profesional" = %s, "profesional_pendiente" = NULL WHERE TRIM(SPLIT_PART("User ID", \'.\', 1)) = %s OR "User ID" = %s',
                ("123456789", uid, f"{uid}.0")
            )
            conn.commit()
            cur.close(); conn.close()

            try:
                mes_act = obtener_ahora_arg().strftime("%Y-%m")
                conn_vc, cur_vc = _asegurar_tabla_y_conectar("Valores_Clinicos_Profesional", tipo_tabla="valores_clinicos")
                cur_vc.execute(
                    'DELETE FROM "Valores_Clinicos_Profesional" WHERE "user_id" = %s AND "mes" = %s',
                    (str(uid), mes_act)
                )
                conn_vc.commit()
                cur_vc.close(); conn_vc.close()
            except Exception as e_vc:
                logger.error(f"Error limpiando valores clínicos del mes actual en baja de {uid}: {e_vc}")

            await query.edit_message_text(
                f"✅ **Paciente desvinculado con éxito.**\n\n"
                f"El usuario `{uid}` fue removido de tu cartera y volvió al modo autónomo (`123456789`).",
                parse_mode="Markdown"
            )
            try:
                await context.bot.send_message(
                    chat_id=int(uid),
                    text="ℹ️ Tu profesional ha finalizado la supervisión clínica de tu cuenta. Podés seguir usando **IA NutriBot** normalmente de forma autónoma.",
                    parse_mode="Markdown"
                )
            except Exception as e_n:
                logger.error(f"No se pudo notificar desvinculación al paciente {uid}: {e_n}")
        except Exception as e:
            logger.error(f"Error desvinculando paciente {uid}: {e}")
            await query.edit_message_text(f"❌ Error al desvincular al paciente: {e}")
