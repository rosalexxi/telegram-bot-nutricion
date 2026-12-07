
# ==============================================================================================================================================
#                                 INICIO                                   CABECERA 2026 09 05                                    INICIO
#                                  https://github.com/rosalexxi/telegram-bot-nutricion
#                                  https://dashboard.render.com/web/srv-d9lcifijnfac73a8q1eg/events
#                                  https://supabase.com/dashboard/project/xsheilmjewqcvhmyqlnx/editor/17944?schema=public
#                                  https://dashboard.uptimerobot.com/monitors
#                                  https://ttsmaker.com/
#                                  https://ap.www.namecheap.com/
#                                  https://console.cloud.google.com/compute/instances?project=gen-lang-client-0889337586
# ==============================================================================================================================================

import os
import re
import io
import json
import base64
import threading
import inspect
import logging
import asyncio
import psycopg2  
import sys
import pytz
import pandas as pd
import html  
import cv2
import numpy as np
import requests
import math
import calendar
import time as time_mod
import google.generativeai as genai

from typing import Dict, Tuple, List, Optional, Any            
from urllib.parse import urlparse 
from datetime import datetime, date, timedelta, time
from dateutil.relativedelta import relativedelta
from flask import Flask, request, jsonify, render_template_string, send_from_directory, url_for
from functools import wraps
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup, 
    LabeledPrice, WebAppInfo, KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove
)


from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
    PreCheckoutQueryHandler,
    ConversationHandler
)

from dotenv import load_dotenv
load_dotenv()

logger = logging.getLogger(__name__)

# Definición de franjas horarias (sin tildes)
FRANJAS_COMIDAS = {
    "Desayuno": (8, 11),
    "Almuerzo": (11, 16),
    "Merienda": (16, 20),
    "Cena": (20, 24)
}

# Estados de conversación para Perfil y Fecha personalizada
AWAITING_PROFILE_DATA, AWAITING_CUSTOM_DATE, AWAITING_RESUMEN_MES, AWAITING_EDIT_ITEM = range(4)

# 1. ESTADOS DE CONVERSACIÓN ACTUALIZADOS
ING_TERMINOS, ING_IDIOMA, ING_PROFESIONAL, ING_NOMBRE, ING_EDAD, ING_SEXO, ING_ALTURA, ING_PESO, ING_MUNECA, ING_CUELLO, ING_CADERA, ING_OCUPACION, ING_CUMPLE, ING_RITMO = range(10, 24)

# Configuración de Entorno
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ARG_TZ = pytz.timezone('America/Argentina/Buenos_Aires')
PATTERN_VARS = re.compile(r'\{[^}]+\}')
ADMIN_USER_ID = "7363062724"  # Reemplazá esto por tu número de ID de Telegram real

# ==========================================
# INICIALIZACIÓN DE GEMINI Y MODELOS
# ==========================================

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY, transport="rest")
    
MODELO_TEXTO = "gemini-3.1-flash-lite"
MODELO_FOTO = "gemini-3.8-flash"  
MODELO_AUDIO = "gemini-3.1-flash-lite"
MODELO_RESPALDO = "gemini-3-flash-preview"
MODELO_EMERGENCIA = "gemini-3.5-flash-lite"
MODELO_FOTO_EMERGENCIA = "gemini-3.5-flash-lite"

# ==========================================
# INICIALIZACIÓN DE OPENROUTER Y MODELOS
# ==========================================

API_KEY_ROUTER = os.getenv("OPEN_ROUTER_API_KEY")
API_KEY_GROQ = os.getenv("GROQ_API_KEY")

ROUTER_FOTO = "nvidia/nemotron-3.5-super-vl:free"
ROUTER_TEXTO = "google/gemma-4-26b-a4b:free"
ROUTER_AYUDA = "baidu/ernie-5.5-flash-preview:free"
ROUTER_RESPALDO = "nvidia/nemotron-3-ultra:free"
ROUTER_AUDIO = "nvidia/nemotron-3-nano-omni:free"

GROQ_MODELO_1 = "openai/gpt-oss-120b"
GROQ_MODELO_2 = "qwen/qwen3.8-27b"
GROQ_MODELO_3 = "openai/gpt-oss-20b"
GROQ_MODELO_VISION = "qwen/qwen3.8-27b"
GROQ_MODELO_WHISPER = "whisper-large-v3-turbo"

# ==========================================
# ÚNICA INSTANCIA DE FLASK PARA TODO EL BOT
# ==========================================
app = Flask(__name__)

def run_flask():
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port, threaded=True)

# =====================================================================================================================================
#                FINAL                                   CABECERA                                       FINAL
# =====================================================================================================================================

# =============================================================================================================================================
#              INICIO                                   FUNCIONES SUPABASE                           INICIO
# =============================================================================================================================================
#              INICIO                                   FUNCIONES CONEXIONES                            
# =============================================================================================================================================

def _obtener_conexion_db():
    db_url = (os.getenv("DATABASE_URL") or "").replace(":5432/", ":6543/")
    if not db_url:
        raise Exception("DATABASE_URL no está configurada en las variables de entorno.")
    if "?" in db_url:
        if "sslmode" not in db_url:
            db_url += "&sslmode=require"
    else:
        db_url += "?sslmode=require"
    return psycopg2.connect(db_url)

_TABLAS_VERIFICADAS = set()
_COLUMNAS_PERFIL_VERIFICADAS = set()

def _asegurar_tabla_y_conectar(tabla_nombre, tipo_tabla="comida"):
    conn = _obtener_conexion_db()
    cur = conn.cursor()

    clave_cache = f"{tabla_nombre.lower()}:{tipo_tabla}"
    if clave_cache in _TABLAS_VERIFICADAS:
        return conn, cur

    cur.execute("""
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = 'public' 
          AND LOWER(table_name) = LOWER(%s)
    """, (tabla_nombre,))
    row = cur.fetchone()

    if not row:
        tabla_real = tabla_nombre

        if tipo_tabla == "comida":
            cur.execute(f"""
                CREATE TABLE IF NOT EXISTS "{tabla_real}" (
                    id SERIAL PRIMARY KEY,
                    "Fecha" TEXT,
                    "Momento/Actividad" TEXT,
                    "Alimento/Detalle" TEXT,
                    "Peso (g)" DOUBLE PRECISION,
                    "Calorías (kcal)" DOUBLE PRECISION,
                    "Proteínas (g)" DOUBLE PRECISION,
                    "Grasas (g)" DOUBLE PRECISION,
                    "Hidratos (g)" DOUBLE PRECISION,
                    "Fibras (g)" DOUBLE PRECISION
                );
            """)
        elif tipo_tabla == "perfil":
            cur.execute(f"""
                CREATE TABLE IF NOT EXISTS "{tabla_real}" (
                    id SERIAL PRIMARY KEY,
                    "EDAD" TEXT,
                    "PESO" DOUBLE PRECISION,
                    "peso_actual" DOUBLE PRECISION,
                    "ALTURA" DOUBLE PRECISION,
                    "GENERO" TEXT,
                    "ocupacion" DOUBLE PRECISION,
                    "MES" TEXT,
                    "Fecha_Actualizacion" TEXT,
                    "Cumple" TEXT
                );
            """)
        elif tipo_tabla == "presion":
            cur.execute(f"""
                CREATE TABLE IF NOT EXISTS "{tabla_real}" (
                    id SERIAL PRIMARY KEY,
                    "Fecha_Hora" TEXT,
                    "Fecha_Dia" TEXT,
                    "Alta" DOUBLE PRECISION,
                    "Baja" DOUBLE PRECISION,
                    "Pulsaciones" DOUBLE PRECISION,
                    "Nota" TEXT
                );
            """)
        elif tipo_tabla == "comidas_precargadas":
            cur.execute(f"""
                CREATE TABLE IF NOT EXISTS "{tabla_real}" (
                    id SERIAL PRIMARY KEY,
                    "Nombre" TEXT,
                    "Descripcion" TEXT,
                    "Peso" DOUBLE PRECISION,
                    "Calorias" DOUBLE PRECISION,
                    "Proteinas" DOUBLE PRECISION,
                    "Grasas" DOUBLE PRECISION,
                    "Carbohidratos" DOUBLE PRECISION,
                    "Fibras" DOUBLE PRECISION
                );
            """)
        elif tipo_tabla == "usuarios":
            cur.execute(f"""
                CREATE TABLE IF NOT EXISTS "{tabla_real}" (
                    id SERIAL PRIMARY KEY,
                    "User ID" TEXT UNIQUE,
                    "Nombre" TEXT,
                    "Estado" TEXT,
                    "Ultimo Mes Peso" TEXT,
                    "Notificaciones" TEXT,
                    "Fecha Alta" TEXT,
                    "Sexo" TEXT,
                    "cumple" TEXT,
                    "profesional" TEXT,
                    "reloj_actualizado_mes" TEXT,
                    "Idioma" TEXT,
                    "cintura_cm" DOUBLE PRECISION,
                    "cuello_cm" DOUBLE PRECISION,
                    "cadera_cm" DOUBLE PRECISION,
                    "ritmo_preferido" TEXT,
                    "dias_inactivo" INTEGER DEFAULT 0,
                    "plan_preferido" TEXT,
                    "plan_activo" TEXT,
                    "vencimiento_suscripcion" TEXT,
                    "saldo_estrellas" INTEGER DEFAULT 0,
                    "profesional_pendiente" TEXT,
                    "token_calculadora" TEXT,
                    "expiracion_token" DOUBLE PRECISION,
                    "pais" TEXT,
                    "ciudad" TEXT,
                    "zona_horaria" TEXT,
                    "manualdescargado" TEXT
                );
            """)
        elif tipo_tabla == "categorias_comida":
            cur.execute(f"""
                CREATE TABLE IF NOT EXISTS "{tabla_real}" (
                    id SERIAL PRIMARY KEY,
                    "Carne Vacuna" TEXT,
                    "Pollo" TEXT,
                    "Cerdo" TEXT,
                    "Pescado" TEXT,
                    "Lacteos" TEXT,
                    "Verduras" TEXT,
                    "Frutas" TEXT,
                    "Harinas Refinadas" TEXT,
                    "Harinas Integrales" TEXT
                );
            """)
        elif tipo_tabla == "profesionales":
            cur.execute(f"""
                CREATE TABLE IF NOT EXISTS "{tabla_real}" (
                    id SERIAL PRIMARY KEY,
                    "User ID" TEXT,
                    "Nombre" TEXT,
                    "Especialidad" TEXT
                );
            """)
        elif tipo_tabla == "planes":
            cur.execute(f"""
                CREATE TABLE IF NOT EXISTS "{tabla_real}" (
                    id SERIAL PRIMARY KEY,
                    "plan_id" TEXT UNIQUE,
                    "descripcion" TEXT,
                    "estrellas" INTEGER,
                    "meses" INTEGER DEFAULT 1,
                    "activo" BOOLEAN DEFAULT TRUE,
                    "fotos_diarias" INTEGER DEFAULT 10,
                    "textos_diarios" INTEGER DEFAULT 20
                );
            """)
        elif tipo_tabla == "uso_ia":
            cur.execute(f"""
                CREATE TABLE IF NOT EXISTS "{tabla_real}" (
                    id SERIAL PRIMARY KEY,
                    "user_id" TEXT,
                    "fecha" TEXT,
                    "fotos" INTEGER DEFAULT 0,
                    "textos" INTEGER DEFAULT 0,
                    UNIQUE ("user_id", "fecha")
                );
            """)
        elif tipo_tabla == "valores_clinicos":
            cur.execute(f"""
                CREATE TABLE IF NOT EXISTS "{tabla_real}" (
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
        conn.commit()

    _TABLAS_VERIFICADAS.add(clave_cache)
    return conn, cur

#              INICIO                           FUNCIONES CENTRALES DE ESCRITURA 
# =============================================================================================================================================


def registrar_evento_web_db(pais: str, ciudad: str, es_click_telegram: bool = False):
    return


#              INICIO                              FUNCIONES USUARIOS                       
# =============================================================================================================================================


def _core_guardar_perfil_db(user_id, mes, datos_perfil: dict):
    """
    Inserta o actualiza registros en la tabla Perfil_<user_id> en Supabase.
    """
    tabla_nombre = f"Perfil_{user_id}"
    conn = None
    cur = None
    try:
        conn, cur = _asegurar_tabla_y_conectar(tabla_nombre, tipo_tabla="perfil")
        if tabla_nombre not in _COLUMNAS_PERFIL_VERIFICADAS:
            cur.execute(f'ALTER TABLE "{tabla_nombre}" ADD COLUMN IF NOT EXISTS "peso_actual" DOUBLE PRECISION;')
            conn.commit()
            _COLUMNAS_PERFIL_VERIFICADAS.add(tabla_nombre)

        # Obtenemos el nombre real de la tabla por si en Supabase quedó con mayúsculas/minúsculas distintas
        cur.execute("""
            SELECT table_name FROM information_schema.tables 
            WHERE table_schema = 'public' AND LOWER(table_name) = LOWER(%s)
        """, (tabla_nombre,))
        row_t = cur.fetchone()
        tabla_real = row_t[0] if row_t else tabla_nombre

        cur.execute(f'SELECT id FROM "{tabla_real}" WHERE TRIM("MES") = %s ORDER BY id DESC LIMIT 1', (str(mes).strip(),))
        fila_existente = cur.fetchone()

        datos_limpios = {}
        for k, v in datos_perfil.items():
            if v is None or (isinstance(v, float) and pd.isna(v)):
                datos_limpios[k] = 0.0 if k in ["PESO", "peso_actual", "ALTURA", "ocupacion"] else ""
            else:
                datos_limpios[k] = v

        if fila_existente:
            row_id = fila_existente[0]
            set_clauses = []
            valores = []
            for col, val in datos_limpios.items():
                set_clauses.append(f'"{col}" = %s')
                valores.append(val)
            
            valores.append(row_id)
            query = f'UPDATE "{tabla_real}" SET {", ".join(set_clauses)} WHERE id = %s'
            cur.execute(query, tuple(valores))
        else:
            datos_limpios.setdefault("EDAD", "64")
            datos_limpios.setdefault("PESO", 0.0)
            datos_limpios.setdefault("peso_actual", 0.0)
            datos_limpios.setdefault("ALTURA", 170.0)
            datos_limpios.setdefault("GENERO", "M")
            datos_limpios.setdefault("ocupacion", 1.375)
            datos_limpios.setdefault("Fecha_Actualizacion", "")
            datos_limpios.setdefault("Cumple", "")
            
            columnas = list(datos_limpios.keys())
            columnas.append("MES")
            
            placeholders = ["%s"] * len(columnas)
            cols_sql = ', '.join([f'"{c}"' for c in columnas])
            vals_sql = ', '.join(placeholders)
            
            valores = [datos_limpios[k] for k in datos_limpios.keys()]
            valores.append(str(mes).strip())
            
            query = f'INSERT INTO "{tabla_real}" ({cols_sql}) VALUES ({vals_sql})'
            cur.execute(query, tuple(valores))

        conn.commit()
        return True
    except Exception as e:
        if conn:
            conn.rollback()
        logger.error(f"Error en _core_guardar_perfil_db para Perfil_{user_id}: {e}")
        raise e
    finally:
        if cur:
            try: cur.close()
            except: pass
        if conn:
            try: conn.close()
            except: pass
 
def guardar_perfil_db(user_id, peso, mes=None, edad=None, altura=None, genero=None, ocupacion=None, *args, **kwargs):
    """
    1. Recibe el peso de la ventana habilitada.
    2. Calcula el promedio de los factores de ocupación de los últimos 3 meses y se lo asigna al mes actual.
    3. Guarda el peso y la fecha de actualización en Perfil_<id> y en Usuarios (habilitando resúmenes).
    """
    ahora = obtener_ahora_arg()
    fecha_hoy_iso = ahora.strftime("%Y-%m-%d")
    mes_actual_str = ahora.strftime("%Y-%m")
    if not mes:
        mes = mes_actual_str

    peso_ingresado = float(peso or 0.0)
    if peso_ingresado > 1000:
        peso_ingresado /= 1000.0

    lang_usuario = obtener_idioma_usuario(user_id) or 'es'
    traducciones_msj = obtener_traducciones_db(lang_usuario) or {}

    def msg_t(clave, fallback):
        return traducciones_msj.get(clave.lower(), traducciones_msj.get(clave, fallback))

    def formatear_seguro(plantilla, **kwargs_fmt):
        txt = str(plantilla)
        for k, v in kwargs_fmt.items():
            txt = re.sub(r'\{' + re.escape(k) + r'(?::[^}]*)?\}', str(v), txt)
        return txt.replace('\\n', '\n')

    # --- Leer historial de Perfil_<user_id> y promediar los últimos 3 meses ---
    conn = None
    cur = None
    try:
        tabla_nombre = f"Perfil_{user_id}"
        conn, cur = _asegurar_tabla_y_conectar(tabla_nombre, tipo_tabla="perfil")
        if tabla_nombre not in _COLUMNAS_PERFIL_VERIFICADAS:
            cur.execute(f'ALTER TABLE "{tabla_nombre}" ADD COLUMN IF NOT EXISTS "peso_actual" DOUBLE PRECISION;')
            conn.commit()
            _COLUMNAS_PERFIL_VERIFICADAS.add(tabla_nombre)

        cur.execute("""
            SELECT table_name FROM information_schema.tables 
            WHERE table_schema = 'public' AND LOWER(table_name) = LOWER(%s)
        """, (tabla_nombre,))
        row_t = cur.fetchone()
        tabla_real = row_t[0] if row_t else tabla_nombre

        cur.execute(f'''
            SELECT "EDAD", "ALTURA", "GENERO", "ocupacion", "PESO", "peso_actual", "Fecha_Actualizacion", "MES"
            FROM "{tabla_real}"
            ORDER BY "MES" ASC, id ASC
        ''')
        filas = cur.fetchall()
    except Exception as e:
        logger.error(f"Error consultando Perfil_{user_id} en guardar_perfil_db: {e}")
        return {"error": True, "mensaje": msg_t("03_bot_err_db", "❌ Error al consultar la base de datos.")}
    finally:
        if cur:
            try: cur.close()
            except: pass
        if conn:
            try: conn.close()
            except: pass

    fila_actual = None
    ultima_fila_conocida = filas[-1] if filas else None
    factores_por_mes = {}

    for f in filas:
        m_str = str(f[7] or "").strip()
        if m_str == str(mes).strip():
            fila_actual = f
        else:
            val_oc = float(f[3] or 0.0)
            if val_oc > 10:
                val_oc /= 1000.0
            if val_oc > 0 and m_str:
                factores_por_mes[m_str] = val_oc

    ref_fila = fila_actual if fila_actual else ultima_fila_conocida

    edad_val = int(float(edad)) if edad is not None else (int(float(ref_fila[0])) if ref_fila and ref_fila[0] else 64)
    altura_val = float(altura) if altura is not None else (float(ref_fila[1]) if ref_fila and ref_fila[1] else 170.0)
    if altura_val > 1000:
        altura_val /= 1000.0
    genero_val = str(genero) if genero else (str(ref_fila[2]) if ref_fila and ref_fila[2] else "M")

    meses_previos_ordenados = sorted(factores_por_mes.keys())[-3:]
    if meses_previos_ordenados:
        valores_ultimos_3 = [factores_por_mes[m] for m in meses_previos_ordenados]
        nuevo_factor_promedio = round(sum(valores_ultimos_3) / len(valores_ultimos_3), 3)
    else:
        fac_fallback = float(ocupacion) if ocupacion is not None else (float(ref_fila[3]) if ref_fila and ref_fila[3] else 1.375)
        if fac_fallback > 10:
            fac_fallback /= 1000.0
        nuevo_factor_promedio = round(fac_fallback if fac_fallback > 0 else 1.375, 3)

    try:
        _core_guardar_perfil_db(user_id, str(mes), {
            "EDAD": str(edad_val),
            "PESO": peso_ingresado,
            "peso_actual": peso_ingresado,
            "ALTURA": altura_val,
            "GENERO": genero_val,
            "ocupacion": nuevo_factor_promedio,
            "Fecha_Actualizacion": fecha_hoy_iso
        })

        _core_guardar_usuario_db(user_id, {"Ultimo Mes Peso": fecha_hoy_iso})

        msg_default = (
            f"✅ **¡Peso registrado correctamente!**\n\n"
            f"• Peso actual ({mes}): `{peso_ingresado:.1f} kg`\n"
            f"• Factor de ocupación (promedio últ. 3 meses): `{nuevo_factor_promedio:.3f}`"
        )
        template = msg_t("03_peso_base_ok", msg_default)
        mensaje_final = formatear_seguro(
            template,
            mes=mes,
            peso=f"{peso_ingresado:.1f}",
            nuevo_val=f"{peso_ingresado:.1f}",
            factor=f"{nuevo_factor_promedio:.3f}",
            variacion="0.0"
        )
        return {"error": False, "mensaje": mensaje_final}

    except Exception as e_save:
        logger.error(f"Error guardando peso en Supabase para {user_id}: {e_save}")
        return {"error": True, "mensaje": formatear_seguro(msg_t("03_bot_err_grabar_db", "❌ Error al grabar en la base de datos: {e}"), e=e_save)}
        
def _core_guardar_usuario_db(user_id, campos_a_actualizar: dict):
    """
    Actualiza la tabla 'Usuarios' en Supabase asegurando coincidencia de User ID.
    """
    user_id_str = str(user_id).split('.')[0].strip()
    conn = None
    cur = None
    try:
        conn, cur = _asegurar_tabla_y_conectar("Usuarios", tipo_tabla="usuarios")
        
        set_clauses = []
        valores = []
        for col, val in campos_a_actualizar.items():
            if val is None or (isinstance(val, float) and pd.isna(val)):
                val = 0.0 if "cm" in col.lower() else ""
            set_clauses.append(f'"{col}" = %s')
            valores.append(val)
            
        valores.extend([user_id_str, f"{user_id_str}.0"])
        query = f'UPDATE "Usuarios" SET {", ".join(set_clauses)} WHERE TRIM(SPLIT_PART("User ID", \'.\', 1)) = %s OR "User ID" = %s'
        
        cur.execute(query, tuple(valores))
        conn.commit()
        _CACHE_IDIOMA_USUARIO.pop(user_id_str, None)
        return True
    except Exception as e:
        if conn:
            conn.rollback()
        logger.error(f"Error en _core_guardar_usuario_db para User {user_id}: {e}")
        raise e
    finally:
        if cur:
            try: cur.close()
            except: pass
        if conn:
            try: conn.close()
            except: pass





def obtener_valores_clinicos_profesional(user_id, mes_str):
    """Consulta la tabla Valores_Clinicos_Profesional en Supabase para un usuario y mes específico."""
    conn, cur = None, None
    try:
        conn, cur = _asegurar_tabla_y_conectar("Valores_Clinicos_Profesional", tipo_tabla="valores_clinicos")
        query = """
            SELECT tmb, get, peso_etapa, calorias_min, calorias_max,
                   proteinas_min, proteinas_max, hidratos_min, hidratos_max,
                   grasas_min, grasas_max, fibras_min
            FROM "Valores_Clinicos_Profesional"
            WHERE "user_id" = %s AND "mes" = %s
            ORDER BY id DESC LIMIT 1
        """
        cur.execute(query, (str(user_id).strip(), str(mes_str).strip()))
        fila = cur.fetchone()
        if fila:
            return {
                "tmb": float(fila[0] or 0),
                "get": float(fila[1] or 0),
                "peso_etapa": float(fila[2] or 0),
                "calorias_min": float(fila[3] or 0),
                "calorias_max": float(fila[4] or 0),
                "proteinas_min": float(fila[5] or 0),
                "proteinas_max": float(fila[6] or 0),
                "hidratos_min": float(fila[7] or 0),
                "hidratos_max": float(fila[8] or 0),
                "grasas_min": float(fila[9] or 0),
                "grasas_max": float(fila[10] or 0),
                "fibras_min": float(fila[11] or 0)
            }
    except Exception as e:
        logger.error(f"Error obteniendo valores clínicos del profesional para {user_id}: {e}")
    finally:
        if cur:
            try: cur.close()
            except Exception: pass
        if conn:
            try: conn.close()
            except Exception: pass
    return None
    
def obtener_datos_usuario(user_id):
    conn = None
    cur = None
    try:
        tabla_nombre = f"User_{user_id}"
        conn, cur = _asegurar_tabla_y_conectar(tabla_nombre, tipo_tabla="comida")
        
        query = f"""
            SELECT id, "Fecha", "Momento/Actividad", "Alimento/Detalle", 
                   "Peso (g)", "Calorías (kcal)", "Proteínas (g)", 
                   "Grasas (g)", "Hidratos (g)", "Fibras (g)"
            FROM "{tabla_nombre}"
        """
        df = pd.read_sql(query, conn)
        
        if df.empty:
            return pd.DataFrame()
        
        col_map = {
            'id': 'id_registro',
            'Fecha': 'Fecha',
            'Momento/Actividad': 'Momento',
            'Alimento/Detalle': 'Alimento',
            'Peso (g)': 'Peso',
            'Calorías (kcal)': 'Calorias',
            'Proteínas (g)': 'Proteinas',
            'Grasas (g)': 'Grasas',
            'Hidratos (g)': 'Carbohidratos',
            'Fibras (g)': 'Fibras'
        }
        
        df = df.rename(columns=col_map)
        if "Fecha" in df.columns and not df.empty:
            df['Fecha'] = df['Fecha'].astype(str).str.strip()
            for col in ['Peso', 'Calorias', 'Proteinas', 'Grasas', 'Carbohidratos', 'Fibras']:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0.0)
                else:
                    df[col] = 0.0
                    
        return df
    except Exception as e:
        print(f"Error al obtener datos de Supabase para el usuario {user_id}: {e}")
        return pd.DataFrame()
    finally:
        if cur:
            try: cur.close()
            except: pass
        if conn:
            try: conn.close()
            except: pass

def obtener_datos_completos_usuario(user_id, mes_target=None):
    datos_completos = {}
    conn, cur = None, None
    try:
        user_id_str = str(user_id).split('.')[0].strip()
        conn, cur = _asegurar_tabla_y_conectar("Usuarios", tipo_tabla="usuarios")
        query = """
            SELECT "User ID", "Nombre", "Sexo", "cumple", "profesional", "cintura_cm", 
                   "cuello_cm", "cadera_cm", "ritmo_preferido", "Idioma" 
            FROM "Usuarios"
            WHERE TRIM(SPLIT_PART("User ID", '.', 1)) = %s OR "User ID" = %s
            LIMIT 1
        """
        cur.execute(query, (user_id_str, f"{user_id_str}.0"))
        fila_usuario = cur.fetchone()

        if fila_usuario:
            datos_completos.update({
                'Nombre': str(fila_usuario[1] or 'S/D'),
                'Sexo': str(fila_usuario[2] or 'S/D'),
                'cumple': str(fila_usuario[3] or 'S/D'),
                'profesional': str(fila_usuario[4] or 'S/D'),
                'cintura_cm': float(fila_usuario[5] or 0.0),
                'cuello_cm': float(fila_usuario[6] or 0.0),
                'cadera_cm': float(fila_usuario[7] or 0.0),
                'ritmo_preferido': str(fila_usuario[8] or '2'),
                'Idioma': str(fila_usuario[9] or 'es')
            })
    except Exception as e:
        logger.error(f"Error obteniendo datos fijos de Usuarios: {e}")
    finally:
        if cur:
            try: cur.close()
            except: pass
        if conn:
            try: conn.close()
            except: pass

    perfil_mes = obtener_perfil_usuario(user_id, mes_target=mes_target)
    if perfil_mes:
        datos_completos.update(perfil_mes)

    return datos_completos if datos_completos else None
        
def obtener_perfil_usuario(user_id, mes_target=None):
    conn = None
    cur = None
    try:
        tabla_nombre = f"Perfil_{user_id}"
        conn, cur = _asegurar_tabla_y_conectar(tabla_nombre, tipo_tabla="perfil")

        if tabla_nombre not in _COLUMNAS_PERFIL_VERIFICADAS:
            cur.execute(f'ALTER TABLE "{tabla_nombre}" ADD COLUMN IF NOT EXISTS "peso_actual" DOUBLE PRECISION;')
            conn.commit()
            _COLUMNAS_PERFIL_VERIFICADAS.add(tabla_nombre)
        
        query = f"""
            SELECT "EDAD", "PESO", "ALTURA", "GENERO", "ocupacion", "MES", "Fecha_Actualizacion", "peso_actual"
            FROM "{tabla_nombre}"
            ORDER BY id ASC
        """
        cur.execute(query)
        filas = cur.fetchall()
        
        if not filas:
            return None
            
        records = []
        for fila in filas:
            records.append({
                'EDAD': fila[0], 
                'PESO': fila[1], 
                'ALTURA': fila[2],
                'GENERO': fila[3], 
                'ocupacion': fila[4], 
                'MES': fila[5],
                'Fecha_Actualizacion': fila[6],
                'peso_actual_col': fila[7]
            })
            
        ritmo_usr = "moderado"
        try:
            cur.execute('SELECT "ritmo_preferido" FROM "Usuarios" WHERE "User ID" = %s', (str(user_id).strip(),))
            row_u = cur.fetchone()
            if row_u and row_u[0]:
                ritmo_usr = str(row_u[0]).strip()
        except Exception:
            pass

        perfil_raw = None
        if mes_target:
            target_clean = str(mes_target).strip()
            for r in records:
                m_val = str(r.get('MES', '')).strip()
                if m_val.startswith(target_clean):
                    perfil_raw = r
                    break
        
        if not perfil_raw:
            perfil_raw = records[-1]
        
        perfil = {
            'Ritmo': ritmo_usr,
            'ritmo_preferido': ritmo_usr
        }
        peso_hallado = None

        for k, v in perfil_raw.items():
            k_upper = str(k).strip().upper()
            if k_upper == 'EDAD':
                val = float(v or 0)
                perfil['Edad'] = val
                perfil['edad'] = val
            elif k_upper == 'PESO':
                val = float(v or 0)
                if val > 1000: val /= 1000.0
                peso_hallado = val if val > 0 else None
                perfil['Peso'] = val
                perfil['peso'] = val
                perfil['PESO'] = val
                perfil['peso_actual'] = val
            elif k_upper == 'PESO_ACTUAL_COL':
                val = float(v or 0)
                if val > 1000: val /= 1000.0
                perfil['ultimo_peso_informado'] = val if val > 0 else (peso_hallado or 0.0)
            elif k_upper == 'ALTURA':
                val = float(v or 0)
                if val > 1000: val /= 1000.0
                perfil['Altura'] = val
                perfil['altura'] = val
            elif k_upper in ['GENERO', 'SEXO']:
                perfil['Sexo'] = str(v).strip()
                perfil['genero'] = str(v).strip()
            elif k_upper == 'OCUPACION':
                val = float(v or 0)
                if val > 10: val /= 1000.0
                factor_final = val if val > 0 else 1.375
                perfil['Ocupacion'] = factor_final
                perfil['ocupacion'] = factor_final
                perfil['factor_actividad'] = factor_final
            elif k_upper == 'MES':
                perfil['Mes'] = str(v).strip()
                perfil['mes'] = str(v).strip()
            elif k_upper == 'FECHA_ACTUALIZACION':
                perfil['Fecha_Actualizacion'] = str(v or '').strip()

        perfil['peso_pendiente'] = (peso_hallado is None or peso_hallado <= 0)
        return perfil
    except Exception as e:
        print(f"Error obteniendo perfil de Supabase para el usuario {user_id}: {e}")
        return None
    finally:
        if cur:
            try: cur.close()
            except: pass
        if conn:
            try: conn.close()
            except: pass
                

#              INICIO                             FUNCIONES LECTURA COMIDAS                         
# =============================================================================================================================================

def obtener_comidas_usuario(user_id):
    conn = None
    cur = None
    try:
        tabla_nombre = f"Comidas_{user_id}"
        conn, cur = _asegurar_tabla_y_conectar(tabla_nombre, tipo_tabla="comidas_precargadas")
        
        query = f"""
            SELECT "Nombre", "Descripcion", "Peso", "Calorias", "Proteinas", "Grasas", "Carbohidratos", "Fibras"
            FROM "{tabla_nombre}"
        """
        cur.execute(query)
        filas = cur.fetchall()
        
        records = []
        for fila in filas:
            def parse_val(val):
                if val is None or (isinstance(val, float) and pd.isna(val)):
                    return 0.0
                if isinstance(val, (int, float)):
                    return float(val)
                val_str = str(val).strip().replace(',', '.')
                if not val_str:
                    return 0.0
                try:
                    return float(val_str)
                except ValueError:
                    return 0.0

            records.append({
                'Nombre': str(fila[0] or '').strip(), 
                'Descripcion': str(fila[1] or '').strip(),
                'Peso': parse_val(fila[2]), 
                'Calorias': parse_val(fila[3]),
                'Proteinas': parse_val(fila[4]), 
                'Grasas': parse_val(fila[5]), 
                'Carbohidratos': parse_val(fila[6]), 
                'Fibras': parse_val(fila[7])
            })
            
        return records
    except Exception as e:
        print(f"ERROR CRÍTICO en obtener_comidas_usuario para {user_id}: {e}")
        logger.error(f"Error al obtener comidas de Supabase: {e}")
        return []
    finally:
        if cur:
            try: cur.close()
            except: pass
        if conn:
            try: conn.close()
            except: pass
                                
def eliminar_comida_precargada_db(user_id, nombre_a_borrar):
    """Elimina una comida precargada de la tabla 'Comidas_<user_id>' en Supabase de forma exacta."""
    tabla_nombre = f"Comidas_{user_id}"
    conn = None
    cur = None
    try:
        conn, cur = _asegurar_tabla_y_conectar(tabla_nombre, tipo_tabla="comidas_precargadas")
        
        query = f'DELETE FROM "{tabla_nombre}" WHERE UPPER(TRIM("Nombre")) = %s'
        cur.execute(query, (nombre_a_borrar.strip().upper(),))
        
        filas_afectadas = cur.rowcount
        conn.commit()
        
        return filas_afectadas > 0
    except Exception as e:
        if conn: conn.rollback()
        print(f"Error al eliminar comida precargada en Supabase para {user_id}: {e}")
        return False 
    finally:
        if cur:
            try: cur.close()
            except: pass
        if conn:
            try: conn.close()
            except: pass

    
#              INICIO                                   FUNCIONES USUARIOS                        
# =============================================================================================================================================

def _garantizar_fila_mes_actual(user_id: int, ahora_dt) -> bool:
    mes_actual_str = ahora_dt.strftime("%Y-%m")
    tabla_nombre = f"Perfil_{user_id}"

    conn = None
    cur = None
    try:
        conn, cur = _asegurar_tabla_y_conectar(tabla_nombre, tipo_tabla="perfil")
        if tabla_nombre not in _COLUMNAS_PERFIL_VERIFICADAS:
            cur.execute(f'ALTER TABLE "{tabla_nombre}" ADD COLUMN IF NOT EXISTS "peso_actual" DOUBLE PRECISION;')
            conn.commit()
            _COLUMNAS_PERFIL_VERIFICADAS.add(tabla_nombre)
        
        # Si la fila ya la generó el día 26 del mes pasado, no hace nada
        cur.execute(f'SELECT id FROM "{tabla_nombre}" WHERE "MES" = %s', (str(mes_actual_str),))
        fila_existente = cur.fetchone()
        if fila_existente:
            return False

        # Si el usuario es nuevo o se saltó el día 26, hereda la última fila
        cur.execute(f'SELECT "EDAD", "PESO", "ALTURA", "GENERO", "ocupacion", "Cumple", "peso_actual" FROM "{tabla_nombre}" ORDER BY id DESC LIMIT 1')
        ultima_fila = cur.fetchone()
        
        if ultima_fila:
            edad_val = str(ultima_fila[0] or "64")
            peso_heredado = float(ultima_fila[6] if ultima_fila[6] and float(ultima_fila[6]) > 0 else (ultima_fila[1] or 70.0))
            if peso_heredado > 1000: peso_heredado /= 1000.0
            altura_val = float(ultima_fila[2] or 170.0)
            genero_val = str(ultima_fila[3] or "M")
            ocupacion_val = float(ultima_fila[4] or 1.375)
            cumple_val = str(ultima_fila[5] or "")
        else:
            edad_val, peso_heredado, altura_val, genero_val, ocupacion_val, cumple_val = "64", 70.0, 170.0, "M", 1.375, ""

        if cur: cur.close()
        if conn: conn.close()

        _core_guardar_perfil_db(user_id, str(mes_actual_str), {
            "EDAD": str(edad_val),
            "PESO": float(peso_heredado),
            "peso_actual": float(peso_heredado),
            "ALTURA": float(altura_val),
            "GENERO": str(genero_val),
            "ocupacion": float(ocupacion_val),
            "Fecha_Actualizacion": "",
            "Cumple": str(cumple_val)
        })

        return True

    except Exception as e:
        logger.error(f"Error al garantizar fila mensual en Supabase para User {user_id}: {e}")
        return False
    finally:
        if cur:
            try: cur.close()
            except: pass
        if conn:
            try: conn.close()
            except: pass
                            
def obtener_todos_usuarios() -> list:
    conn, cur = None, None
    try:
        conn, cur = _asegurar_tabla_y_conectar("Usuarios", tipo_tabla="usuarios")
        query = """
            SELECT "User ID", "Nombre", "Estado", "Ultimo Mes Peso", "Notificaciones",
                   "Fecha Alta", "Sexo", "cumple", "profesional", "reloj_actualizado_mes",
                   "Idioma", "cintura_cm", "cuello_cm", "ritmo_preferido"
            FROM "Usuarios"
        """
        cur.execute(query)
        filas = cur.fetchall()
        records = []
        for fila in filas:
            records.append({
                "User ID": fila[0],
                "Nombre": fila[1],
                "Estado": fila[2],
                "Ultimo Mes Peso": fila[3],
                "Notificaciones": fila[4],
                "Fecha Alta": fila[5],
                "Sexo": fila[6],
                "cumple": fila[7],
                "profesional": fila[8],
                "reloj_actualizado_mes": fila[9],
                "Idioma": fila[10],
                "cintura_cm": fila[11],
                "cuello_cm": fila[12],
                "ritmo_preferido": fila[13]
            })
        return records
    except Exception as e:
        logger.error(f"Error al obtener usuarios de Supabase: {e}")
        return []
    finally:
        if cur:
            try: cur.close()
            except Exception: pass
        if conn:
            try: conn.close()
            except Exception: pass
        
def obtener_registros_usuario(user_id: str) -> list:
    conn = None
    cur = None
    try:
        tabla_nombre = f"User_{user_id}"
        conn, cur = _asegurar_tabla_y_conectar(tabla_nombre, tipo_tabla="comida")
        query = f"""
            SELECT "Fecha", "Momento/Actividad", "Alimento/Detalle", 
                   "Peso (g)", "Calorías (kcal)", "Proteínas (g)", 
                   "Grasas (g)", "Hidratos (g)", "Fibras (g)"
            FROM "{tabla_nombre}"
        """
        cur.execute(query)
        filas = cur.fetchall()

        records = []
        for fila in filas:
            records.append({
                "Fecha": fila[0],
                "Momento/Actividad": fila[1],
                "Alimento/Detalle": fila[2],
                "Peso (g)": fila[3],
                "Calorías (kcal)": fila[4],
                "Proteínas (g)": fila[5],
                "Grasas (g)": fila[6],
                "Hidratos (g)": fila[7],
                "Fibras (g)": fila[8]
            })
        return records
    except Exception as e:
        logger.error(f"Error al obtener registros de usuario en Supabase para {user_id}: {e}")
        return []
    finally:
        if cur:
            try: cur.close()
            except: pass
        if conn:
            try: conn.close()
            except: pass

def actualizar_estado_usuario(user_id: str, nuevo_estado: str):
    """Actualiza el estado de un usuario delegando en la función central."""
    _core_guardar_usuario_db(user_id, {"Estado": str(nuevo_estado)})

def eliminar_registro_por_id(user_id, item_id):
    """Borra el registro exclusivamente de la tabla en Supabase."""
    conn = None
    cur = None
    try:
        tabla_nombre = f"User_{user_id}"
        conn, cur = _asegurar_tabla_y_conectar(tabla_nombre, tipo_tabla="comida")
        cur.execute(f'DELETE FROM "{tabla_nombre}" WHERE id = %s', (int(item_id),))
        conn.commit()
    except Exception as e:
        if conn: conn.rollback()
        print(f"Error al eliminar registro en Supabase para el usuario {user_id}: {e}")
        return False
    finally:
        if cur:
            try: cur.close()
            except: pass
        if conn:
            try: conn.close()
            except: pass
    return True

def obtener_datos_usuario_general(user_id):
    """Obtiene los datos generales del usuario desde la tabla 'Usuarios'."""
    conn, cur = None, None
    try:
        user_id_str = str(user_id).split('.')[0].strip()
        conn, cur = _asegurar_tabla_y_conectar("Usuarios", tipo_tabla="usuarios")
        cur.execute(
            'SELECT "User ID", "reloj_actualizado_mes" FROM "Usuarios" WHERE TRIM(SPLIT_PART("User ID", \'.\', 1)) = %s OR "User ID" = %s LIMIT 1',
            (user_id_str, f"{user_id_str}.0")
        )
        fila = cur.fetchone()
        if fila:
            return {"user_id": fila[0], "ocupacion": 1.375, "reloj_actualizado_mes": fila[1]}
        return {}
    except Exception as e:
        logger.error(f"Error al obtener datos generales de usuario para {user_id}: {e}")
        return {}
    finally:
        if cur:
            try: cur.close()
            except: pass
        if conn:
            try: conn.close()
            except: pass

def obtener_precio_plan_mensual() -> int:
    """Obtiene el precio en estrellas del plan base 'basico_1m' desde la tabla Planes en Supabase."""
    conn = None
    cur = None
    try:
        conn, cur = _asegurar_tabla_y_conectar("Planes", tipo_tabla="planes")
        cur.execute('SELECT "estrellas" FROM "Planes" WHERE "plan_id" = %s', ('basico_1m',))
        fila = cur.fetchone()
        if fila and fila[0] is not None:
            return int(fila[0])
    except Exception as e:
        logger.error(f"Error al obtener el precio del plan mensual: {e}")
    finally:
        if cur:
            try: cur.close()
            except Exception: pass
        if conn:
            try: conn.close()
            except Exception: pass
    return 149


def obtener_datos_rescate_basico(dia_actual: int, user_id=None, traducciones=None) -> dict:
    """
    Devuelve estrellas, payload y textos traducidos para los 3 tramos fijos del Plan Básico:
    - Días 1 a 10: 149 ⭐ (mes completo en curso)
    - Días 11 a 20: 99 ⭐ (prorrateo hasta fin de mes)
    - Días 21 a fin de mes: 149 ⭐ (mes siguiente anticipado + días restantes bonificados)
    """
    if traducciones is None:
        lang = obtener_idioma_usuario(user_id) if user_id else "es"
        traducciones = obtener_traducciones_db(lang) or {}

    def _tr(clave, default):
        return traducciones.get(clave, default).replace("\\n", "\n")

    # Ciclo operativo del 10 al 10:
    # - Días 10 a 19: inicio de ciclo -> 149 ⭐ hasta el 10 del mes siguiente
    # - Días 20 a 29: mitad de ciclo -> 99 ⭐ prorrateado hasta el 10 del mes siguiente
    # - Días 30 a 9: cierre de ciclo -> 149 ⭐ ciclo siguiente adelantado + días hasta este 10 bonificados
    if 10 <= dia_actual <= 19:
        return {
            "estrellas": 149,
            "bonificado": False,
            "item_desc": _tr("04_rescate_t1_item_desc", "Plan Básico (ciclo hasta el día 10)"),
            "inv_titulo": _tr("04_rescate_t1_inv_titulo", "Activación Plan Básico"),
            "inv_desc": _tr("04_rescate_t1_inv_desc", "Abono mensual de 149 Estrellas para habilitar el uso completo con IA y fotos hasta el día 10 del próximo mes."),
            "msg_cartel": _tr(
                "04_rescate_t1_msg_cartel",
                "⭐ **Reactivación de Plan Básico (149 ⭐)**\n\n"
                "Te enviamos la factura por **149 Estrellas** para reactivar tu Plan Básico hasta el **día 10** del próximo mes."
            ),
        }
    elif 20 <= dia_actual <= 29:
        return {
            "estrellas": 99,
            "bonificado": False,
            "item_desc": _tr("04_rescate_t2_item_desc", "Plan Básico prorrateado (hasta el día 10)"),
            "inv_titulo": _tr("04_rescate_t2_inv_titulo", "Activación Plan Básico (Prorrateo)"),
            "inv_desc": _tr("04_rescate_t2_inv_desc", "Abono prorrateado de 99 Estrellas para habilitar el uso con IA y fotos hasta el próximo día 10."),
            "msg_cartel": _tr(
                "04_rescate_t2_msg_cartel",
                "⭐ **Reactivación de Plan Básico (99 ⭐)**\n\n"
                "Te enviamos la factura prorrateada por **99 Estrellas** para reactivar tu Plan Básico hasta el próximo **día 10**."
            ),
        }
    else:
        return {
            "estrellas": 149,
            "bonificado": True,
            "item_desc": _tr("04_rescate_t3_item_desc", "Plan Básico mes siguiente (+ días hasta el 10 bonificados)"),
            "inv_titulo": _tr("04_rescate_t3_inv_titulo", "Plan Básico Anticipado (+ Días Bonificados)"),
            "inv_desc": _tr("04_rescate_t3_inv_desc", "Abonando hoy el mes siguiente (149 Estrellas), te bonificamos gratis los días que faltan hasta este día 10 y quedás cubierto hasta el 10 del mes siguiente."),
            "msg_cartel": _tr(
                "04_rescate_t3_msg_cartel",
                "🎁 **¡Activación con días bonificados! (149 ⭐)**\n\n"
                "Si abonás hoy el mes siguiente por adelantado (**149 Estrellas**), reactivás tu Plan Básico ahora mismo, **te bonificamos gratis los días que faltan hasta este día 10** y quedás cubierto hasta el **día 10 del mes siguiente**."
            ),
        }

#              INICIO                                   FUNCIONES GUARDAR                        
# =============================================================================================================================================

def guardar_ingesta_db(user_id, items, fecha, momento, tipo="Comida"):
    """Guarda los registros de ingesta alimentaria exclusivamente en Supabase."""
    conn = None
    cur = None
    try:
        tabla_nombre = f"User_{user_id}"
        conn, cur = _asegurar_tabla_y_conectar(tabla_nombre, tipo_tabla="comida")
        
        for item in items:
            query = f"""
                INSERT INTO "{tabla_nombre}" ("Fecha", "Momento/Actividad", "Alimento/Detalle", "Peso (g)", "Calorías (kcal)", "Proteínas (g)", "Grasas (g)", "Hidratos (g)", "Fibras (g)")
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            valores = (
                str(fecha), 
                str(momento), 
                str(item.get("alimento", item.get("Alimento/Detalle", "Desconocido"))), 
                float(item.get("peso", item.get("Peso (g)", 0)) or 0.0), 
                float(item.get("calorias", item.get("Calorías (kcal)", 0)) or 0.0), 
                float(item.get("proteinas", item.get("Proteínas (g)", 0)) or 0.0), 
                float(item.get("grasas", item.get("Grasas (g)", 0)) or 0.0), 
                float(item.get("carbohidratos", item.get("hidratos", item.get("Hidratos (g)", 0))) or 0.0), 
                float(item.get("fibras", item.get("Fibras (g)", 0)) or 0.0)
            )
            cur.execute(query, valores)
            
        conn.commit()
    except Exception as e:
        if conn: conn.rollback()
        logger.error(f"Error interno al guardar ingesta en Supabase (User_{user_id}): {e}")
    finally:
        if cur:
            try: cur.close()
            except: pass
        if conn:
            try: conn.close()
            except: pass
            
def guardar_comida_precargada_db(user_id, fila):
    """Guarda en Supabase adaptándose a las mayúsculas/minúsculas de la tabla existente."""
    codigo_original = fila.get('Nombre', fila.get('nombre', ''))
    tabla_nombre = f"Comidas_{user_id}"
    conn = None
    cur = None
    try:
        conn, cur = _asegurar_tabla_y_conectar(tabla_nombre, tipo_tabla="comidas_precargadas")
        
        # Nombre real de la tabla
        cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' AND LOWER(table_name) = LOWER(%s)", (tabla_nombre,))
        row_t = cur.fetchone()
        tabla_real = row_t[0] if row_t else tabla_nombre

        # Nombres reales de columnas
        cur.execute("SELECT column_name FROM information_schema.columns WHERE table_name = %s", (tabla_real,))
        cols_db = {r[0].lower(): r[0] for r in cur.fetchall()}
        
        col_nom = cols_db.get('nombre', cols_db.get('código / nombre', 'Nombre'))
        col_desc = cols_db.get('descripcion', cols_db.get('descripción', cols_db.get('descripcic', 'Descripcion')))
        col_peso = cols_db.get('peso', cols_db.get('peso (g)', 'Peso'))
        col_cal = cols_db.get('calorias', cols_db.get('calorías', 'Calorias'))
        col_prot = cols_db.get('proteinas', cols_db.get('proteínas', 'Proteinas'))
        col_gras = cols_db.get('grasas', 'Grasas')
        col_carb = cols_db.get('carbohidratos', cols_db.get('hidratos', cols_db.get('carbohidr', 'Carbohidratos')))
        col_fibr = cols_db.get('fibras', 'Fibras')

        query_sel = f'SELECT "{col_nom}" FROM "{tabla_real}"'
        cur.execute(query_sel)
        codigos_existentes = set(str(f[0]).strip().upper() for f in cur.fetchall() if f[0] is not None)
        if len(codigos_existentes) >= 30:
            _lang_cp = obtener_idioma_usuario(user_id) or "es"
            _trad_cp = obtener_traducciones_db(_lang_cp) or {}
            raise ValueError(_trad_cp.get("06_bot_limite_30_comidas", "Alcanzaste el límite máximo de 30 comidas precargadas. Borrá alguna con /borracomida antes de agregar una nueva.").replace("\\n", "\n"))

        codigo_limpio = str(codigo_original).strip().upper()
        codigo_unico = codigo_limpio
        i = 1
        while codigo_unico in codigos_existentes:
            i += 1
            codigo_unico = f"{codigo_limpio}{i}"

        p_val = float(fila.get('Peso', fila.get('peso', 0)) or 0.0)
        c_val = float(fila.get('Calorias', fila.get('calorias', 0)) or 0.0)
        pr_val = float(fila.get('Proteinas', fila.get('proteinas', 0)) or 0.0)
        g_val = float(fila.get('Grasas', fila.get('grasas', 0)) or 0.0)
        h_val = float(fila.get('Carbohidratos', fila.get('carbohidratos', fila.get('Hidratos', 0))) or 0.0)
        f_val = float(fila.get('Fibras', fila.get('fibras', 0)) or 0.0)

        query = f"""
            INSERT INTO "{tabla_real}" ("{col_nom}", "{col_desc}", "{col_peso}", "{col_cal}", "{col_prot}", "{col_gras}", "{col_carb}", "{col_fibr}")
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        # --- AQUÍ QUITAMOS LA DIVISIÓN DESTRUCTORA POR 1000 ---
        valores = (
            str(codigo_unico), 
            str(fila.get('Descripcion', fila.get('descripcion', ''))), 
            p_val, 
            c_val, 
            pr_val, 
            g_val, 
            h_val, 
            f_val
        )
        cur.execute(query, valores)
        conn.commit()
        return codigo_unico
    except ValueError:
        if conn: conn.rollback()
        raise
    except Exception as e:
        if conn: conn.rollback()
        logger.error(f"Error al grabar Comida Precargada en Supabase (Comidas_{user_id}): {e}")
        raise
    finally:
        if cur:
            try: cur.close()
            except: pass
        if conn:
            try: conn.close()
            except: pass
            
def guardar_presion_db(user_id, alta, baja, pulsaciones=None, nota=""):
    """Guarda los registros de presión arterial exclusivamente en Supabase."""
    ahora = obtener_ahora_arg()
    conn = None
    cur = None

    try:
        tabla_nombre = f"Presion_{user_id}"
        conn, cur = _asegurar_tabla_y_conectar(tabla_nombre, tipo_tabla="presion")

        query = f"""
            INSERT INTO "{tabla_nombre}" ("Fecha_Hora", "Fecha_Dia", "Alta", "Baja", "Pulsaciones", "Nota")
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        valores = (
            ahora.strftime("%Y-%m-%d"), 
            ahora.strftime("%Y-%m-%d"), 
            float(alta or 0.0), 
            float(baja or 0.0), 
            float(pulsaciones) if pulsaciones is not None else 0.0, 
            str(nota or "").strip()
        )
        cur.execute(query, valores)
        conn.commit()
    except Exception as e:
        if conn: conn.rollback()
        logger.error(f"Error al grabar Presión en Supabase (Presion_{user_id}): {e}")
    finally:
        if cur:
            try: cur.close()
            except: pass
        if conn:
            try: conn.close()
            except: pass

                                                         
def guardar_ocupacion_db(user_id, nuevo_factor, mes_actual, reloj_actualizado=None):
    """Actualiza el factor de ocupación en la tabla Perfil_<user_id> y el control del reloj en Usuarios."""
    user_id_str = str(user_id).strip()

    # Solo actualizamos 'reloj_actualizado_mes' en la tabla Usuarios si viene informado (ej: comando /GET)
    if reloj_actualizado:
        _core_guardar_usuario_db(user_id_str, {
            "reloj_actualizado_mes": str(reloj_actualizado)
        })

    # La columna 'ocupacion' vive en la tabla Perfil_<user_id>
    _core_guardar_perfil_db(user_id, str(mes_actual), {
        "ocupacion": float(nuevo_factor or 1.375)
    })

# =============================================================================================================================================
#              FINAL                                   FUNCIONES SUPABASE                           FINAL
# =============================================================================================================================================

# =============================================================================================================================================
#              INICIO                         FUNCIONES AUXILIARES INTERNAS                  INICIO
# =============================================================================================================================================
#              INICIO                             FUNCIONES DE PARSING Y FECHAS                  INICIO
# =============================================================================================================================================

async def animar_carga(msg_obj, traducciones=None):
    if traducciones is None: traducciones = {}
    textos = [
        traducciones.get("03_anim_1", "🔍 Identificando ingredientes y porciones en la imagen..."),
        traducciones.get("03_anim_2", "⚖️ Separando proteínas, carbohidratos y grasas..."),
        traducciones.get("03_anim_3", "🧮 Ajustando cálculos matemáticos de calorías..."),
        traducciones.get("03_anim_4", "⚙️ Generando el informe nutricional..."),
        traducciones.get("03_anim_5", "📝 Ya casi lo tenemos...")
    ]
    i = 0
    try:
        while True:
            # Espera 8 segundos entre cada mensaje
            await asyncio.sleep(6)
            try:
                await msg_obj.edit_text(textos[i])
            except Exception:
                pass # Si Telegram chilla por la red, pasa al siguiente
            # Avanza al siguiente texto (y vuelve a empezar si se acaban)
            i = (i + 1) % len(textos)
    except asyncio.CancelledError:
        # Esto se ejecuta silenciosamente cuando frenamos la animación
        pass

def es_administrador(user_id) -> bool:
    """Verifica si el ID de usuario corresponde al administrador."""
    if not ADMIN_USER_ID:
        return False
    return str(user_id).strip() == str(ADMIN_USER_ID).strip()

# --- INICIO CONTROL DE LÍMITE DIARIO DE IA Y AVISO AL ADMIN ---
_CONTADOR_DIARIO_IA = {}
_ALERTAS_ABUSO_HOY = set()

def notificar_abuso_admin(user_id, motivo: str):
    """Envía una alerta silenciosa al Telegram del Administrador cuando un usuario supera un límite."""
    if not ADMIN_USER_ID or not TELEGRAM_TOKEN:
        return
    try:
        uid = str(user_id).strip()
        # Intentamos obtener el nombre para que el aviso sea más claro
        nombre_usr = "Desconocido"
        conn_a, cur_a = None, None
        try:
            conn_a, cur_a = _asegurar_tabla_y_conectar("Usuarios", tipo_tabla="usuarios")
            cur_a.execute('SELECT "Nombre" FROM "Usuarios" WHERE TRIM(SPLIT_PART("User ID", \'.\', 1)) = %s OR "User ID" = %s LIMIT 1', (uid, f"{uid}.0"))
            fila = cur_a.fetchone()
            if fila and fila[0]:
                nombre_usr = str(fila[0]).strip()
        except Exception:
            pass
        finally:
            if cur_a:
                try: cur_a.close()
                except Exception: pass
            if conn_a:
                try: conn_a.close()
                except Exception: pass

        ahora_str = obtener_ahora_arg().strftime("%Y-%m-%d %H:%M")
        texto_alerta = (
            f"🚨 *ALERTA DE LÍMITE / ABUSO*\n\n"
            f"• 👤 *Usuario:* {nombre_usr}\n"
            f"• 🆔 *ID:* `{uid}`\n"
            f"• ⚠️ *Motivo:* {motivo}\n"
            f"• 🕒 *Hora:* `{ahora_str}`\n\n"
            f"💡 _Si es reincidente, podés suspenderlo enviando:_\n"
            f"`/bloquear {uid}`"
        )
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        requests.post(
            url, 
            json={"chat_id": ADMIN_USER_ID, "text": texto_alerta, "parse_mode": "Markdown"}, 
            timeout=4
        )
    except Exception as e:
        logger.error(f"Error enviando alerta de abuso al admin: {e}")

# Memoria para no repetir la alerta del mismo modelo caído en el mismo día
_ALERTAS_MODELOS_HOY = set()

def notificar_fallo_modelo_admin(proveedor: str, modelo_fallido: str, modulo: str, detalle_error: str = ""):
    """Registra el fallo del modelo solo en los logs del servidor (sin enviar cartel por Telegram)."""
    logger.warning(f"Cambio a respaldo IA | Módulo: {modulo} | {proveedor} ({modelo_fallido}): {str(detalle_error)[:180]}")
    return
            
def verificar_limite_diario_ia(user_id, tipo="texto") -> tuple[bool, str]:
    if not user_id:
        return True, ""

    uid = str(user_id).split('.')[0].strip()
    ahora = obtener_ahora_arg()
    hoy_str = ahora.strftime("%Y-%m-%d")

    conn = None
    cur = None
    try:
        # Aseguramos la tabla de estadísticas diarias
        conn, cur = _asegurar_tabla_y_conectar("Uso_IA_Diario", tipo_tabla="uso_ia")
        
 
        # 1. Obtener el plan activo del usuario
        cur.execute('SELECT "plan_activo" FROM "Usuarios" WHERE TRIM(SPLIT_PART("User ID", \'.\', 1)) = %s OR "User ID" = %s LIMIT 1', (uid, f"{uid}.0"))
        fila_plan = cur.fetchone()
        plan_raw = str(fila_plan[0]).strip().lower() if fila_plan and fila_plan[0] else "basico_1m"

        # 2. Leer topes dinámicamente desde la tabla Planes (solo Básico y Sin IA tienen respaldo fijo)
        limite_fotos, limite_textos = None, None
        plan_activo = plan_raw
        if any(k in plan_raw for k in ["free", "manual", "sin_ia", "sinia"]):
            plan_activo = "manual"
            limite_fotos, limite_textos = 0, 0
        else:
            try:
                cur.execute('SELECT "fotos_diarias", "textos_diarios" FROM "Planes" WHERE LOWER("plan_id") = %s LIMIT 1', (plan_raw,))
                fila_lim = cur.fetchone()
                if fila_lim and fila_lim[0] is not None and fila_lim[1] is not None:
                    limite_fotos, limite_textos = int(fila_lim[0]), int(fila_lim[1])
            except Exception:
                pass

        if limite_fotos is None or limite_textos is None:
            plan_activo = "basico"
            limite_fotos, limite_textos = 10, 20

        lang = obtener_idioma_usuario(uid) or 'es'
        traducciones = obtener_traducciones_db(lang) or {}

        # Si es plan Manual / Sin IA (0 consultas de IA), frenamos acá sin tocar el contador ni alertar abuso
        if limite_fotos == 0 and limite_textos == 0:
            msg_free = traducciones.get(
                "06_bot_plan_free_sin_ia",
                "🔒 **Tu plan actual es Manual (Sin IA).**\n\n"
                "Podés registrar todo de forma manual e ilimitada usando `/menu`, `/actividad`, `/barra`, `/presi` o tus comidas precargadas (`*CODIGO`).\n\n"
                "⭐ Si querés analizar fotos, audios y textos con Inteligencia Artificial, consultá los planes vigentes en `/planes`."
            ).replace('\\n', '\n')
            return False, msg_free

        # 3. Crear el registro del día si no existe (No duplica gracias al UNIQUE)
        cur.execute("""
            INSERT INTO "Uso_IA_Diario" ("user_id", "fecha", "fotos", "textos")
            VALUES (%s, %s, 0, 0)
            ON CONFLICT ("user_id", "fecha") DO NOTHING;
        """, (uid, hoy_str))
        conn.commit()
        
        # 4. Leer el consumo de hoy
        cur.execute('SELECT "fotos", "textos" FROM "Uso_IA_Diario" WHERE "user_id" = %s AND "fecha" = %s', (uid, hoy_str))
        consumo = cur.fetchone()
        fotos_usadas = consumo[0] if consumo else 0
        textos_usados = consumo[1] if consumo else 0

        # 5. Evaluar límite e incrementar contador en Supabase
        if tipo == "foto":
            if fotos_usadas >= limite_fotos:
                clave_alerta = (uid, hoy_str, "foto")
                if clave_alerta not in _ALERTAS_ABUSO_HOY:
                    _ALERTAS_ABUSO_HOY.add(clave_alerta)
                    notificar_abuso_admin(uid, f"Límite diario FOTOS ({plan_activo}) alcanzado: {limite_fotos}/{limite_fotos}")
                msg = traducciones.get(
                    "06_bot_limite_fotos_diario",
                    "⛔ **Límite diario de imágenes alcanzado ({limite_fotos}/{limite_fotos}).**\n\nPodés seguir registrando tus ingestas manualmente con `/menu` o volver a enviar fotos mañana."
                ).replace('\\n', '\n').format(limite_fotos=limite_fotos)
                return False, msg
            
            cur.execute('UPDATE "Uso_IA_Diario" SET "fotos" = "fotos" + 1 WHERE "user_id" = %s AND "fecha" = %s', (uid, hoy_str))
            
        else:
            if textos_usados >= limite_textos:
                clave_alerta = (uid, hoy_str, "texto")
                if clave_alerta not in _ALERTAS_ABUSO_HOY:
                    _ALERTAS_ABUSO_HOY.add(clave_alerta)
                    notificar_abuso_admin(uid, f"Límite diario TEXTO ({plan_activo}) alcanzado: {limite_textos}/{limite_textos}")
                msg = traducciones.get(
                    "06_bot_limite_texto_diario",
                    "⛔ **Límite diario de consultas a la IA alcanzado ({limite_textos}/{limite_textos}).**\n\nPodés seguir utilizando tus comandos manuales (`/menu`, `/actividad`, `/presi`) o volver a consultar mañana."
                ).replace('\\n', '\n').format(limite_textos=limite_textos)
                return False, msg
            
            cur.execute('UPDATE "Uso_IA_Diario" SET "textos" = "textos" + 1 WHERE "user_id" = %s AND "fecha" = %s', (uid, hoy_str))

        conn.commit()
        return True, ""

    except Exception as e:
        logger.error(f"Error en verificar_limite_diario_ia con Supabase para {uid}: {e}")
        return True, "" # Failsafe: Si Supabase cae, dejamos pasar para no bloquear el bot a los usuarios pagos
    finally:
        if cur:
            try: cur.close()
            except: pass
        if conn:
            try: conn.close()
            except: pass

def consultar_disponibilidad_ia_texto(user_id) -> bool:
    """Consulta de solo lectura (sin consumir cuota) si el usuario tiene consultas de IA disponibles hoy."""
    if not user_id:
        return False
    uid = str(user_id).split('.')[0].strip()
    hoy_str = obtener_ahora_arg().strftime("%Y-%m-%d")
    conn, cur = None, None
    try:
        conn, cur = _asegurar_tabla_y_conectar("Uso_IA_Diario", tipo_tabla="uso_ia")
        cur.execute('SELECT "plan_activo", "Estado" FROM "Usuarios" WHERE TRIM(SPLIT_PART("User ID", \'.\', 1)) = %s OR "User ID" = %s LIMIT 1', (uid, f"{uid}.0"))
        fila_plan = cur.fetchone()
        if not fila_plan:
            return False
        est_raw = str(fila_plan[1] if fila_plan[1] is not None else "0").strip().lower()
        if est_raw in ("3", "baja", "suspendido"):
            return False
        plan_raw = str(fila_plan[0]).strip().lower() if fila_plan[0] else "basico_1m"
        if any(k in plan_raw for k in ["free", "manual", "sin_ia", "sinia"]):
            return False
        limite_textos = None
        try:
            cur.execute('SELECT "textos_diarios" FROM "Planes" WHERE LOWER("plan_id") = %s LIMIT 1', (plan_raw,))
            fila_lim = cur.fetchone()
            if fila_lim and fila_lim[0] is not None:
                limite_textos = int(fila_lim[0])
        except Exception:
            pass
        if limite_textos is None:
            limite_textos = 20
        if limite_textos <= 0:
            return False
        cur.execute('SELECT "textos" FROM "Uso_IA_Diario" WHERE "user_id" = %s AND "fecha" = %s', (uid, hoy_str))
        consumo = cur.fetchone()
        textos_usados = int(consumo[0] or 0) if consumo else 0
        return textos_usados < limite_textos
    except Exception as e:
        logger.error(f"Error en consultar_disponibilidad_ia_texto para {uid}: {e}")
        return True
    finally:
        if cur:
            try: cur.close()
            except: pass
        if conn:
            try: conn.close()
            except: pass

# --- FIN CONTROL DE LÍMITE DIARIO DE IA Y AVISO AL ADMIN ---

def parse_raw_val(val):
    if val is None or val == "":
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    val_str = str(val).strip().replace(',', '.')
    try:
        return float(val_str)
    except ValueError:
        return 0.0

def obtener_ahora_arg():
    return datetime.now(pytz.timezone('America/Argentina/Buenos_Aires'))
    
def obtener_momento_y_fecha_auto():
    ahora = obtener_ahora_arg()
    hora = ahora.time()
    fecha_obj = ahora.date()
    
    if time(0, 0) <= hora < time(4, 0):
        fecha_obj = fecha_obj - timedelta(days=1)
        momento = "Cena"
    elif time(4, 0) <= hora < time(11, 0):
        momento = "Desayuno"
    elif time(11, 0) <= hora < time(16, 0):
        momento = "Almuerzo"
    elif time(16, 0) <= hora < time(20, 0):
        momento = "Merienda"
    else:
        momento = "Cena"        
    return fecha_obj.strftime("%Y-%m-%d"), momento

#              INICIO                     FUNCIONES BIOMETRICAS Y METRICAS                   INICIO
# =============================================================================================================================================

def calcular_metricas_mensuales(df_mes, perfil_dict, user_id=None, mes_str=None):
    if df_mes is not None and not df_mes.empty and 'Fecha' in df_mes.columns:
        todas_comidas = {"Desayuno", "Almuerzo", "Merienda", "Cena"}
        comidas_principales = {"Almuerzo", "Cena"}
        dias_validos_filtrados = []
        
        for fecha, grupo in df_mes.groupby('Fecha'):
            comidas_del_dia = [
                str(r.get("Momento/Actividad") or r.get("Momento", "")).capitalize() 
                for _, r in grupo.iterrows()
                if str(r.get("Momento/Actividad") or r.get("Momento", "")).capitalize() in todas_comidas
            ]
            
            total_comidas = len(comidas_del_dia)
            tiene_principal = any(c in comidas_principales for c in comidas_del_dia)
            
            if total_comidas >= 2 and tiene_principal:
                dias_validos_filtrados.append(fecha)
                
        df_mes = df_mes[df_mes['Fecha'].isin(dias_validos_filtrados)]

    dias_registrados = df_mes['Fecha'].nunique() if (df_mes is not None and not df_mes.empty) else 1
    if dias_registrados == 0:
        dias_registrados = 1

    tot_cons_mes = float(df_mes[df_mes['Calorias'] > 0]['Calorias'].sum()) if df_mes is not None and 'Calorias' in df_mes.columns else 0.0
    tot_quem_mes = float(abs(df_mes[df_mes['Calorias'] < 0]['Calorias'].sum())) if df_mes is not None and 'Calorias' in df_mes.columns else 0.0

    minutos_totales_actividad = 0
    if df_mes is not None and not df_mes.empty and 'Momento' in df_mes.columns and 'Alimento' in df_mes.columns:
        for _, row in df_mes.iterrows():
            momento_str = str(row.get('Momento', '')).strip().lower()
            alimento_str = str(row.get('Alimento', '')).strip()
            cal_val = float(row.get('Calorias', 0) or 0)
            if cal_val < 0 or 'actividad' in momento_str or 'ejercicio' in momento_str or 'caminata' in momento_str:
                match = re.match(r'^(\d+)', alimento_str)
                if match:
                    minutos_totales_actividad += int(match.group(1))

    prom_minutos_act = int(round(minutos_totales_actividad / dias_registrados))

    prom_cons = tot_cons_mes / dias_registrados
    prom_quem = tot_quem_mes / dias_registrados
    prom_bal_neto = prom_cons - prom_quem

    tot_prot = float(df_mes['Proteinas'].sum()) if df_mes is not None and 'Proteinas' in df_mes.columns else 0.0
    tot_gras = float(df_mes['Grasas'].sum()) if df_mes is not None and 'Grasas' in df_mes.columns else 0.0
    tot_carb = float(df_mes['Carbohidratos'].sum()) if df_mes is not None and 'Carbohidratos' in df_mes.columns else 0.0
    tot_fibr = float(df_mes['Fibras'].sum()) if df_mes is not None and 'Fibras' in df_mes.columns else 0.0

    prom_cal = int(round(prom_cons))
    prom_prot = int(round(tot_prot / dias_registrados))
    prom_gras = int(round(tot_gras / dias_registrados))
    prom_carb = int(round(tot_carb / dias_registrados))
    prom_fibr = int(round(tot_fibr / dias_registrados))

    perfil_dict = perfil_dict if isinstance(perfil_dict, dict) else {}
    
    def get_perfil_num(key_list, default):
        for k in key_list:
            if k in perfil_dict and perfil_dict[k] is not None:
                val = parse_raw_val(perfil_dict[k])
                if val != 0.0:
                    return val
        return default

    edad = int(get_perfil_num(['Edad', 'edad', 'EDAD'], 64))
    altura = get_perfil_num(['Altura', 'altura', 'ALTURA'], 167.5)
    peso_actual = get_perfil_num(['PESO', 'Peso', 'peso', 'peso_actual'], 104.6)
    
    ocupacion = perfil_dict.get('Ocupacion') or perfil_dict.get('ocupacion') or perfil_dict.get('actividad', 1.375)
    genero = str(perfil_dict.get('GENERO') or perfil_dict.get('Genero') or perfil_dict.get('Sexo') or perfil_dict.get('genero', 'masculino')).strip()
    gen_clean = genero.lower()
    is_femenino = gen_clean in ["femenino", "f", "mujer", "female"]
    ritmo_usuario = str(perfil_dict.get('Ritmo') or perfil_dict.get('ritmo_preferido', 'moderado')).strip()

    # 1. Calculamos Peso Ideal y Peso de Etapa (promedio ponderado entre actual e ideal)
    peso_ideal_secreto = calcular_peso_ideal(genero, altura, edad=edad)
    peso_etapa_calculado = calcular_peso_etapa(peso_actual, peso_ideal_secreto, ritmo_usuario)
    
    peso_referencia = round(peso_etapa_calculado, 1)
    peso_ideal_dinamico = peso_referencia  
    
    # 2. Calculamos el GET del peso actual (para el balance real de variación de peso)
    #    y el GET correspondiente al peso de etapa
    _, get_real = calcular_tmb_y_get(
        peso_actual=peso_actual, altura_cm=altura, edad=edad, genero=genero, actividad=ocupacion, peso_ideal=peso_ideal_dinamico
    )
    _, get_meta = calcular_tmb_y_get(
        peso_actual=peso_referencia, altura_cm=altura, edad=edad, genero=genero, actividad=ocupacion, peso_ideal=peso_ideal_dinamico
    )

    balance_diario = prom_cons - (get_real + prom_quem)
    cambio_peso_kg = (balance_diario * dias_registrados) / 7700.0

    if is_femenino:
        factor_proteina_min = 1.0
        factor_proteina_max = 1.2
        fibr_min = 25
    else:
        factor_proteina_min = 1.2
        factor_proteina_max = 1.5
        fibr_min = 30

    # 3. Definición del Rango Calórico Saludable basado en el Peso de Etapa:
    #    Si el peso_referencia (etapa) es menor al peso_actual, proyectamos las calorías
    #    en proporción directa al peso de etapa para garantizar el descenso hacia esa meta.
    if peso_actual > 0 and peso_referencia < peso_actual:
        cal_etapa_objetivo = get_real * (peso_referencia / peso_actual)
        cal_min = int(round(min(cal_etapa_objetivo, get_meta) - 50))
        cal_max = int(round(max(cal_etapa_objetivo, get_meta) + 50))

        # Si la diferencia entre cal_min y cal_max quedó muy estrecha, aseguramos al menos 150 kcal de banda
        if (cal_max - cal_min) < 200:
            centro = int(round(cal_etapa_objetivo))
            cal_min = centro - 100
            cal_max = centro + 100
    else:
        # Si ya está en su peso ideal (peso_actual == peso_referencia), damos margen de mantenimiento (+/- 100 kcal)
        val_get_meta = int(round(get_meta))
        cal_min = val_get_meta - 100
        cal_max = val_get_meta + 100

    # 4. Macronutrientes calculados directamente sobre el peso de etapa y su rango calórico
    prot_min = int(round(float(peso_referencia) * factor_proteina_min))
    prot_max = int(round(float(peso_referencia) * factor_proteina_max))

    gras_min = int(round((cal_min * 0.20) / 9.0))
    gras_max = int(round((cal_max * 0.30) / 9.0))

    carb_min = int(round((cal_min * 0.40) / 4.0))
    carb_max = int(round((cal_max * 0.55) / 4.0))

    # --- SUPREMACÍA CLÍNICA: VERIFICAR SI TIENE VALORES DEL PROFESIONAL ---
    valores_personalizados = False
    if user_id and mes_str:
        valores_prof = obtener_valores_clinicos_profesional(user_id, mes_str)
        if valores_prof:
            valores_personalizados = True
            cal_min = int(valores_prof.get("calorias_min", cal_min))
            cal_max = int(valores_prof.get("calorias_max", cal_max))
            prot_min = int(valores_prof.get("proteinas_min", prot_min))
            prot_max = int(valores_prof.get("proteinas_max", prot_max))
            carb_min = int(valores_prof.get("hidratos_min", carb_min))
            carb_max = int(valores_prof.get("hidratos_max", carb_max))
            gras_min = int(valores_prof.get("grasas_min", gras_min))
            gras_max = int(valores_prof.get("grasas_max", gras_max))
            fibr_min = int(valores_prof.get("fibras_min", fibr_min))
            if valores_prof.get("peso_etapa", 0) > 0:
                peso_referencia = float(valores_prof.get("peso_etapa"))

    act_min_calc, act_max_calc = calcular_rango_actividad_fisica(float(peso_actual), float(peso_referencia))
    return {
        "dias_registrados": dias_registrados,
        "act_min": act_min_calc,
        "act_max": act_max_calc,
        "prom_cal": prom_cal,
        "prom_quem": int(round(prom_quem)),
        "prom_bal_neto": int(round(prom_bal_neto)),
        "prom_prot": prom_prot,
        "prom_gras": prom_gras,
        "prom_carb": prom_carb,
        "prom_fibr": prom_fibr,
        "prom_minutos_act": prom_minutos_act,
        "cal_min": cal_min, "cal_max": cal_max,
        "prot_min": prot_min, "prot_max": prot_max,
        "gras_min": gras_min, "gras_max": gras_max,
        "carb_min": carb_min, "carb_max": carb_max,
        "fibr_min": fibr_min,
        "peso_actual": round(float(peso_actual), 1),
        "peso_referencia": round(float(peso_referencia), 1),
        "cambio_peso_kg": cambio_peso_kg,
        "valores_personalizados": valores_personalizados
    }
     
def obtener_mensaje_variacion_peso(cambio_kg: float, traducciones: dict = None) -> str:
    """Devuelve un mensaje cualitativo según la variación de peso mensual estimada."""
    if traducciones is None:
        traducciones = {}

    if abs(cambio_kg) <= 0.8:
        return traducciones.get("08_inf_var_peso_estable", "Prácticamente estable")
    elif 0.8 < cambio_kg <= 1.8:
        return traducciones.get("08_inf_var_peso_peq_arriba", "Pequeña variación hacia arriba")
    elif 1.8 < cambio_kg <= 3.0:
        return traducciones.get("08_inf_var_peso_mod_arriba", "Variación moderada hacia arriba")
    elif cambio_kg > 3.0:
        return traducciones.get("08_inf_var_peso_imp_arriba", "Variación importante hacia arriba")
    elif -1.8 <= cambio_kg < -0.8:
        return traducciones.get("08_inf_var_peso_peq_abajo", "Pequeña variación hacia abajo")
    elif -3.0 <= cambio_kg < -1.8:
        return traducciones.get("08_inf_var_peso_mod_abajo", "Variación moderada hacia abajo")
    else:
        return traducciones.get("08_inf_var_peso_imp_abajo", "Variación importante hacia abajo")

def calcular_rango_actividad_fisica(peso_actual: float, peso_referencia: float) -> tuple[int, int]:
    min_minutos = 30  
    if peso_referencia <= 0:
        return min_minutos, 60

    exceso_pct = max(0.0, (peso_actual - peso_referencia) / peso_referencia)

    if exceso_pct >= 0.20:
        max_minutos = 60
    elif exceso_pct <= 0.0:
        max_minutos = 90
    else:
        max_minutos = int(90 - (exceso_pct / 0.20) * 30)
        max_minutos = max(60, min(90, max_minutos))

    return min_minutos, max_minutos

def calcular_edad_desde_cumple(cumple_str: str) -> int:
    try:
        nacimiento = datetime.strptime(cumple_str, "%Y-%m-%d")
        ahora = obtener_ahora_arg()
        edad = ahora.year - nacimiento.year - ((ahora.month, ahora.day) < (nacimiento.month, nacimiento.day))
        return max(10, edad)
    except Exception:
        return 64

def _obtener_biometria_encapsulada(sexo_arg=None, altura_arg=None, peso_arg=None, edad_arg=None):
    datos = {
        "sexo": str(sexo_arg or "M").strip(),
        "altura": float(altura_arg or 1.0),
        "peso": float(peso_arg or 1.0),
        "edad": int(float(edad_arg or 1)),
        "cintura": 1.0,
        "cuello": 1.0,
        "cadera": 0.0
    }
    if datos["altura"] > 1000:
        datos["altura"] /= 1000.0
    if datos["peso"] > 1000:
        datos["peso"] /= 1000.0

    uid = None
    try:
        frame = inspect.currentframe()
        while frame:
            locs = frame.f_locals
            for clave in ('user_id', 'uid', 'u_id', 'target_user_id'):
                if clave in locs and locs[clave] is not None:
                    val_id = str(locs[clave]).split('.')[0].strip()
                    if val_id.isdigit():
                        uid = val_id
                        break
            if uid:
                break
            frame = frame.f_back
    except Exception:
        uid = None
    finally:
        if 'frame' in locals():
            del frame

    if not uid:
        return datos

    conn, cur = None, None
    try:
        conn = _obtener_conexion_db()
        cur = conn.cursor()

        cur.execute(
            'SELECT "cintura_cm", "cuello_cm", "cadera_cm", "Sexo", "cumple" FROM "Usuarios" WHERE TRIM(SPLIT_PART("User ID", \'.\', 1)) = %s OR "User ID" = %s LIMIT 1',
            (str(uid), f"{uid}.0")
        )
        fila_u = cur.fetchone()
        if fila_u:
            if fila_u[0] is not None:
                datos["cintura"] = float(fila_u[0] or 1.0)
            if fila_u[1] is not None:
                datos["cuello"] = float(fila_u[1] or 1.0)
            if fila_u[2] is not None:
                datos["cadera"] = float(fila_u[2] or 0.0)
            if not sexo_arg and fila_u[3]:
                datos["sexo"] = str(fila_u[3]).strip()
            if not edad_arg and fila_u[4] and 'calcular_edad_desde_cumple' in globals():
                datos["edad"] = calcular_edad_desde_cumple(str(fila_u[4]).strip())

        if datos["peso"] <= 1.0 or datos["altura"] <= 1.0 or datos["edad"] <= 1:
            tabla_perfil = f"Perfil_{uid}"
            cur.execute("""
                SELECT table_name FROM information_schema.tables 
                WHERE table_schema = 'public' AND LOWER(table_name) = LOWER(%s)
            """, (tabla_perfil,))
            t_row = cur.fetchone()
            if t_row:
                cur.execute(f'SELECT "EDAD", "PESO", "ALTURA", "GENERO" FROM "{t_row[0]}" ORDER BY id DESC LIMIT 1')
                fila_p = cur.fetchone()
                if fila_p:
                    if (not edad_arg or datos["edad"] <= 1) and fila_p[0]:
                        datos["edad"] = int(float(fila_p[0]))
                    if (not peso_arg or datos["peso"] <= 1.0) and fila_p[1]:
                        p_db = float(fila_p[1])
                        datos["peso"] = p_db / 1000.0 if p_db > 1000 else p_db
                    if (not altura_arg or datos["altura"] <= 1.0) and fila_p[2]:
                        a_db = float(fila_p[2])
                        datos["altura"] = a_db / 1000.0 if a_db > 1000 else a_db
                    if not sexo_arg and fila_p[3]:
                        datos["sexo"] = str(fila_p[3]).strip()

    except Exception as e:
        logger.error(f"Error en _obtener_biometria_encapsulada para {uid}: {e}")
    finally:
        if cur:
            try: cur.close()
            except Exception: pass
        if conn:
            try: conn.close()
            except Exception: pass

    return datos
    
# 6. ESTIMACIÓN DE GRASA Y MASA MAGRA (MARINA EE.UU. EXCLUSIVA ADULTOS)
def calcular_grasa_y_magra(sexo: str, altura_cm: float, cintura_cm: float, cuello_cm: float, peso_actual: float, cadera_cm: float = None, edad: int = 30) -> tuple[Optional[float], Optional[float]]:
    if edad is not None and edad < 18:
        return None, None

    gen_clean = str(sexo).strip().lower()
    is_femenino = gen_clean in ["femenino", "f", "mujer", "female", "chica", "niña"]
    
    try:
        alt = max(50.0, float(altura_cm))
        cint = float(cintura_cm)
        cuell = float(cuello_cm)

        if is_femenino:
            if cadera_cm is None or float(cadera_cm) <= 1.0:
                return None, None
            cad = float(cadera_cm)
            diff = cint + cad - cuell
            if diff <= 1.0:
                return None, None
            densidad = 1.29579 - (0.35004 * math.log10(diff)) + (0.22100 * math.log10(alt))
            gc = (495.0 / densidad) - 450.0
        else:
            diff = cint - cuell
            if diff <= 1.0:
                return None, None
            densidad = 1.0324 - (0.19077 * math.log10(diff)) + (0.15456 * math.log10(alt))
            gc = (495.0 / densidad) - 450.0
            
        gc = max(4.0, min(65.0, gc))
        masa_grasa = float(peso_actual) * (gc / 100.0)
        masa_magra = float(peso_actual) - masa_grasa
        return round(gc, 1), round(masa_magra, 1)

    except Exception as e:
        logger.error(f"Error en calcular_grasa_y_magra: {e}")
        return None, None

# 7. PESO IDEAL (OMS PEDIÁTRICO, IMC 22 PARA < 1.50 M Y LORENTZ/MAGRA ADULTOS)
def calcular_peso_ideal(sexo: str, altura_cm: float, edad: int = None) -> float:
    bio = _obtener_biometria_encapsulada(sexo_arg=sexo, altura_arg=altura_cm, edad_arg=edad)
    gen_clean = str(bio["sexo"]).strip().lower()
    is_femenino = gen_clean in ["femenino", "f", "mujer", "female", "chica", "niña"]
    alt = bio["altura"]
    anios = int(bio.get("edad", 30))
    alt_m = alt / 100.0

    # 1. Pediátrico (< 18 años): Tablas OMS Mediana (P50)
    if anios < 18:
        imc_p50 = 15.5 + max(0, anios - 3) * (5.5 / 14.0) if not is_femenino else 15.3 + max(0, anios - 3) * (5.7 / 14.0)
        peso_pediatrico = imc_p50 * (alt_m ** 2)
        return round(max(12.0, peso_pediatrico), 1)

    # 2. Adultos < 1.50 m: IMC 22 objetivo (anula el fallo de Lorentz)
    if alt < 150.0:
        peso_base = 22.0 * (alt_m ** 2)
        return round(max(35.0, peso_base), 1)

    # 3. Adultos >= 1.50 m: Lorentz de respaldo + Composición corporal si hay medidas
    if not is_femenino:
        peso_lorentz = (alt - 100.0) - ((alt - 150.0) / 4.0)
    else:
        peso_lorentz = (alt - 100.0) - ((alt - 150.0) / 2.5)

    cintura = bio["cintura"]
    cuello = bio["cuello"]
    cadera = bio.get("cadera", 0.0)
    peso_act = bio["peso"]

    if cintura > 1.0 and cuello > 1.0 and peso_act > 1.0:
        if is_femenino and cadera > 1.0:
            _, masa_magra = calcular_grasa_y_magra(bio["sexo"], alt, cintura, cuello, peso_act, cadera_cm=cadera, edad=anios)
        elif not is_femenino and cintura > cuello:
            _, masa_magra = calcular_grasa_y_magra(bio["sexo"], alt, cintura, cuello, peso_act, edad=anios)
        else:
            masa_magra = None

        if masa_magra is not None and masa_magra > 1.0:
            tramo_edad = max(0.0, (anios - 30.0) * 0.12)
            grasa_objetivo_pct = (24.0 + tramo_edad) if is_femenino else (16.0 + tramo_edad)
            grasa_objetivo_pct = min(33.0 if is_femenino else 25.0, grasa_objetivo_pct)

            peso_por_composicion = masa_magra / (1.0 - (grasa_objetivo_pct / 100.0))
            peso_final = (peso_por_composicion * 0.65) + (peso_lorentz * 0.35)
            return round(max(40.0, peso_final), 1)

    return round(max(40.0, peso_lorentz), 1)

def obtener_datos_presion_db(user_id):
    conn = None
    cur = None
    try:
        tabla_nombre = f"Presion_{user_id}"
        conn, cur = _asegurar_tabla_y_conectar(tabla_nombre, tipo_tabla="presion")
        
        query = f"""
            SELECT "Fecha_Hora", "Fecha_Dia", "Alta", "Baja", "Pulsaciones", "Nota"
            FROM "{tabla_nombre}"
        """
        df = pd.read_sql(query, conn)
        
        if df.empty:
            return pd.DataFrame()

        for col in ['Alta', 'Baja', 'Pulsaciones']:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)

        if 'Fecha_Dia' in df.columns:
            df['Fecha_Dia'] = df['Fecha_Dia'].astype(str).str.strip()

        if 'Nota' not in df.columns:
            df['Nota'] = ""

        return df
    except Exception as e:
        logger.error(f"Error al obtener datos de presión de Supabase: {e}")
        return pd.DataFrame()
    finally:
        if cur:
            try: cur.close()
            except: pass
        if conn:
            try: conn.close()
            except: pass
        
def obtener_ultimo_peso(user_id: int) -> dict:
    conn, cur = None, None
    try:
        uid_str = str(user_id).split('.')[0].strip()
        conn, cur = _asegurar_tabla_y_conectar("Usuarios", tipo_tabla="usuarios")
        cur.execute(
            'SELECT "Ultimo Mes Peso" FROM "Usuarios" WHERE TRIM(SPLIT_PART("User ID", \'.\', 1)) = %s OR "User ID" = %s LIMIT 1',
            (uid_str, f"{uid_str}.0")
        )
        fila = cur.fetchone()
        if fila and fila[0]:
            return {"fecha": str(fila[0]).strip()}
        return None
    except Exception as e:
        logger.error(f"Error en obtener_ultimo_peso para User {user_id}: {e}")
        return None
    finally:
        if cur:
            try: cur.close()
            except: pass
        if conn:
            try: conn.close()
            except: pass
          
def _calcular_y_actualizar_factor_mes_anterior(user_id, mes_anterior_str, peso_fin_mes_override=None):
    """
    Calcula el factor de ocupación REAL que tuvo el usuario en 'mes_anterior_str'
    en base a sus calorías consumidas, quemadas por actividad, TMB y variación de peso,
    y actualiza la columna 'ocupacion' de ese mes anterior en Perfil_<user_id>.
    """
    try:
        df_datos = obtener_datos_usuario(user_id) 
        if df_datos.empty or 'Fecha' not in df_datos.columns:
            return None

        df_mes = df_datos[df_datos['Fecha'].astype(str).str.startswith(mes_anterior_str)].copy()
        if df_mes.empty:
            return None

        dias_registrados = df_mes['Fecha'].nunique()
        if dias_registrados <= 0:
            return None

        tot_cons_mes = float(df_mes[df_mes['Calorias'] > 0]['Calorias'].sum()) if 'Calorias' in df_mes.columns else 0.0
        tot_quem_mes = float(abs(df_mes[df_mes['Calorias'] < 0]['Calorias'].sum())) if 'Calorias' in df_mes.columns else 0.0

        ingesta_diaria = tot_cons_mes / dias_registrados
        ejercicio_diario = tot_quem_mes / dias_registrados

        perfil = obtener_perfil_usuario(user_id, mes_target=mes_anterior_str)
        if not perfil or str(perfil.get('Mes', '')).strip() != mes_anterior_str:
            return None
        
        peso_inicio_mes = float(perfil.get('Peso', perfil.get('peso', 0.0)) or 0.0)
        if peso_inicio_mes > 1000:
            peso_inicio_mes /= 1000.0
        if peso_inicio_mes <= 0:
            return None
        
        altura = float(perfil.get('Altura', perfil.get('altura', 170.0)) or 170.0)
        if altura > 1000:
            altura /= 1000.0
        
        edad = int(float(perfil.get('Edad', perfil.get('edad', 64)) or 64))
        genero = str(perfil.get('GENERO', perfil.get('genero', 'M'))).strip()

        tmb_pura, _ = calcular_tmb_y_get(
            peso_actual=peso_inicio_mes, altura_cm=altura, edad=edad, genero=genero, actividad=1.0
        )
        if tmb_pura <= 0:
            tmb_pura = 1813.0

        if peso_fin_mes_override is not None and float(peso_fin_mes_override) > 0:
            peso_fin_mes = float(peso_fin_mes_override)
            if peso_fin_mes > 1000:
                peso_fin_mes /= 1000.0
            delta_peso = peso_fin_mes - peso_inicio_mes
        else:
            delta_peso = 0.0

        # Gasto diario total real = Ingesta promedio - (Variación de peso en kcal / días registrados)
        gasto_diario_total = ingesta_diaria - ((delta_peso * 7700.0) / dias_registrados)
        factor_real = (gasto_diario_total - ejercicio_diario) / tmb_pura
        
        # Acotamos dentro de márgenes biológicos lógicos (1.20 a 1.85)
        factor_real = max(1.20, min(1.85, factor_real))
        ocupacion_real_db = float(round(factor_real, 3))

        # 2. Actualizamos la fila del MES ANTERIOR con su factor real
        _core_guardar_perfil_db(user_id, str(mes_anterior_str), {
            "ocupacion": ocupacion_real_db
        })

        return ocupacion_real_db

    except Exception as e:
        logger.error(f"Error al calcular factor real del mes anterior en Supabase para User {user_id}: {e}")
        return None

def calcular_peso_etapa(peso_actual: float, peso_ideal: float, ritmo_preferido: str = "moderado") -> float:
    # Si ya está en su peso ideal (con un margen de 500 gramos), se mantiene.
    if abs(peso_actual - peso_ideal) <= 0.5:
        return round(peso_actual, 1)
    
    ritmo_clean = str(ritmo_preferido).strip().lower()
    if "tranquilo" in ritmo_clean or "lento" in ritmo_clean or ritmo_clean == "1":
        factor_actual = 0.90
    elif "rapido" in ritmo_clean or "intenso" in ritmo_clean or "decidido" in ritmo_clean or ritmo_clean == "3":
        factor_actual = 0.75
    else:
        factor_actual = 0.85
        
    factor_ideal = 1.0 - factor_actual
    # Esta misma fórmula sirve tanto para déficit (bajar) como superávit (subir)
    peso_etapa = (peso_actual * factor_actual) + (peso_ideal * factor_ideal)
    return round(peso_etapa, 1)
    
# 8. CÁLCULO DE TMB Y GET (SCHOFIELD OMS EN NIÑOS, KATCH/MIFFLIN AJUSTADO EN ADULTOS)
def calcular_tmb_y_get(peso_actual: float, altura_cm: float, edad: int, genero: str = "masculino", actividad: float = 1.375, masa_magra: float = None, peso_ideal: float = None, cadera_cm: float = None) -> tuple[float, float]:
    try:
        peso = float(peso_actual)
        if peso > 1000: 
            peso /= 1000.0
            
        altura = float(altura_cm)
        if altura < 3.0:
            altura *= 100.0  # Corrige metros a centímetros
        elif altura > 500.0:
            altura /= 10.0   # Corrige milímetros a centímetros

        anios = int(float(edad))
    except (TypeError, ValueError):
        peso, altura, anios = 1.0, 1.0, 1

    gen_clean = str(genero).strip().lower()
    is_femenino = gen_clean in ["femenino", "f", "mujer", "female", "chica", "niña"]

    try:
        factor_act = float(actividad)
        if factor_act > 10:
            factor_act /= 1000.0
        if factor_act <= 0:
            factor_act = 1.375
    except (TypeError, ValueError):
        factor_act = 1.375

    # --- PEDIATRÍA (< 18 AÑOS): SCHOFIELD / OMS CON DEPÓSITO DE CRECIMIENTO ---
    if anios < 18:
        if is_femenino:
            if anios < 10:
                tmb = (22.500 * peso) + 499.0
            else:
                tmb = (13.384 * peso) + 692.6
        else:
            if anios < 10:
                tmb = (22.706 * peso) + 504.3
            else:
                tmb = (17.686 * peso) + 658.2

        calorias_crecimiento = 25.0
        get = (tmb * factor_act) + calorias_crecimiento
        return round(tmb, 2), round(get, 2)

    # --- ADULTOS (>= 18 AÑOS): KATCH-MCARDLE + AJUSTE DINÁMICO POR PESO EVALUADO ---
    if is_femenino:
        tmb_mifflin = (10.0 * peso) + (6.25 * altura) - (5.0 * anios) - 161.0
    else:
        tmb_mifflin = (10.0 * peso) + (6.25 * altura) - (5.0 * anios) + 5.0

    if masa_magra is None or masa_magra <= 1.0:
        # Buscamos los datos biométricos reales del usuario en la base de datos (sin pisar su peso real)
        bio = _obtener_biometria_encapsulada(sexo_arg=genero, altura_arg=altura, peso_arg=None, edad_arg=anios)
        cint_eval = bio.get("cintura", 1.0)
        cuell_eval = bio.get("cuello", 1.0)
        cad_eval = cadera_cm if (cadera_cm is not None and float(cadera_cm) > 0) else bio.get("cadera", 0.0)
        peso_real_db = bio.get("peso", 0.0)
        if peso_real_db <= 1.0:
            peso_real_db = peso

        # Calculamos la masa magra real de la persona en base a su peso real y sus circunferencias actuales
        masa_magra_real = None
        if is_femenino:
            if cint_eval > 1.0 and cuell_eval > 1.0 and cad_eval > 1.0:
                _, masa_magra_real = calcular_grasa_y_magra(genero, altura, cint_eval, cuell_eval, peso_real_db, cadera_cm=cad_eval, edad=anios)
        else:
            if cint_eval > 1.0 and cuell_eval > 1.0 and cint_eval > cuell_eval:
                _, masa_magra_real = calcular_grasa_y_magra(genero, altura, cint_eval, cuell_eval, peso_real_db, edad=anios)

        if masa_magra_real is not None and masa_magra_real > 1.0:
            # Si estamos calculando para un peso distinto al real (ej: peso_etapa o peso_ideal),
            # ajustamos la masa libre de grasa considerando que de cada kg de diferencia de peso,
            # ~75% es tejido adiposo y ~25% es componente magro/hídrico de sostén:
            diferencia_peso = peso - peso_real_db
            masa_magra = max(25.0, masa_magra_real + (diferencia_peso * 0.25))

    if masa_magra is not None and masa_magra > 1.0:
        tmb_katch = 370.0 + (21.6 * float(masa_magra))
        # Combinamos Katch-McArdle (precisión por composición magra) con Mifflin (impacto del peso total a trasladar)
        tmb = (tmb_katch * 0.70) + (tmb_mifflin * 0.30)
    else:
        tmb = tmb_mifflin

    get = tmb * factor_act
    return round(tmb, 2), round(get, 2)
     
async def _validar_peso_mes_actual(update: Update = None, context: ContextTypes.DEFAULT_TYPE = None, user_id: int = None) -> bool:
    uid = user_id or (update.effective_user.id if update else None)
    if not uid:
        return False

    ahora = obtener_ahora_arg() if 'obtener_ahora_arg' in globals() else datetime.now()
    mes_actual_str = ahora.strftime("%Y-%m")
    mes_anterior_str = (ahora.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")
    fecha_hoy_str = ahora.strftime("%Y-%m-%d")

    # 1. Garantizar que exista la fila del mes actual en Perfil_<uid>, pero sin autovalidar el pesaje si aún no se pesó
    if '_garantizar_fila_mes_actual' in globals():
        _garantizar_fila_mes_actual(uid, ahora)

    # 2. Verificar en Usuarios si ya figura actualizado en el mes actual
    try:
        ultimo_registro = obtener_ultimo_peso(uid) if 'obtener_ultimo_peso' in globals() else None
    except Exception as e:
        logger.error(f"Error en validar_peso_mes_actual para User {uid}: {e}")
        ultimo_registro = None

    peso_valido = False

    if ultimo_registro:
        fecha_val = (
            ultimo_registro.get("fecha") or  
            ultimo_registro.get("Ultimo Mes Peso") or  
            ultimo_registro.get("MES") or  
            ""
        )
        fecha_str = str(fecha_val).strip()

        if fecha_str:
            formatos = ["%d/%m/%Y", "%Y-%m-%d", "%d/%m/%y", "%Y-%m", "%m/%Y"]
            fecha_dt = None
            for fmt in formatos:
                try:
                    fecha_dt = datetime.strptime(fecha_str, fmt)
                    break
                except ValueError:
                    continue

            if fecha_dt:
                if fecha_dt.year == ahora.year and fecha_dt.month == ahora.month:
                    peso_valido = True
            else:
                if mes_actual_str in fecha_str or ahora.strftime("%m/%Y") in fecha_str:
                    peso_valido = True

    if peso_valido:
        return True

    # 3. Si aún no figura validado este mes, verificamos en Perfil_<uid> si en el mes anterior se cargó peso después del día 24
    conn, cur, conn_u, cur_u = None, None, None, None
    try:
        tabla_nombre = f"Perfil_{uid}"
        conn, cur = _asegurar_tabla_y_conectar(tabla_nombre, tipo_tabla="perfil")
        if tabla_nombre not in _COLUMNAS_PERFIL_VERIFICADAS:
            cur.execute(f'ALTER TABLE "{tabla_nombre}" ADD COLUMN IF NOT EXISTS "peso_actual" DOUBLE PRECISION;')
            conn.commit()
            _COLUMNAS_PERFIL_VERIFICADAS.add(tabla_nombre)

        cur.execute(f"""
            SELECT "PESO", "peso_actual", "Fecha_Actualizacion"
            FROM "{tabla_nombre}"
            WHERE "MES" = %s
            ORDER BY id DESC LIMIT 1
        """, (str(mes_anterior_str),))
        fila_ant = cur.fetchone()
        cur.close()
        conn.close()

        if fila_ant:
            peso_base_ant = float(fila_ant[0] or 0.0)
            if peso_base_ant > 1000: peso_base_ant /= 1000.0
            peso_act_ant = float(fila_ant[1] or 0.0)
            if peso_act_ant > 1000: peso_act_ant /= 1000.0
            fecha_act_ant = str(fila_ant[2] or "").strip()

            dia_act = 0
            if fecha_act_ant:
                for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d/%m/%y"):
                    try:
                        dia_act = datetime.strptime(fecha_act_ant, fmt).day
                        break
                    except ValueError:
                        continue

            peso_heredado = peso_act_ant if peso_act_ant > 0 else peso_base_ant
            if dia_act > 24 and peso_heredado > 0:
                factor_nuevo = None
                if '_calcular_y_actualizar_factor_mes_anterior' in globals():
                    factor_nuevo = _calcular_y_actualizar_factor_mes_anterior(
                        uid, mes_anterior_str, peso_fin_mes_override=peso_heredado
                    )

                conn, cur = _asegurar_tabla_y_conectar(tabla_nombre, tipo_tabla="perfil")
                if factor_nuevo and factor_nuevo > 0:
                    cur.execute(f"""
                        UPDATE "{tabla_nombre}"
                        SET "PESO" = %s, "peso_actual" = %s, "ocupacion" = %s, "Fecha_Actualizacion" = %s
                        WHERE "MES" = %s
                    """, (peso_heredado, peso_heredado, float(factor_nuevo), fecha_hoy_str, str(mes_actual_str)))
                else:
                    cur.execute(f"""
                        UPDATE "{tabla_nombre}"
                        SET "PESO" = %s, "peso_actual" = %s, "Fecha_Actualizacion" = %s
                        WHERE "MES" = %s
                    """, (peso_heredado, peso_heredado, fecha_hoy_str, str(mes_actual_str)))
                conn.commit()
                cur.close()
                conn.close()

                conn_u, cur_u = _asegurar_tabla_y_conectar("Usuarios", tipo_tabla="usuarios")
                cur_u.execute('UPDATE "Usuarios" SET "Ultimo Mes Peso" = %s WHERE "User ID" = %s', (fecha_hoy_str, str(uid)))
                conn_u.commit()
                cur_u.close()
                conn_u.close()

                if factor_nuevo and factor_nuevo > 0:
                    guardar_ocupacion_db(uid, factor_nuevo, mes_actual_str)

                return True
    except Exception as e_post24:
        logger.error(f"Error verificando peso post-día 24 para {uid}: {e_post24}")
    finally:
        for _c in (cur, conn, cur_u, conn_u):
            if _c:
                try: _c.close()
                except Exception: pass

    # 4. Si no hay peso en el mes actual ni posterior al día 24 del mes pasado, solicitar el peso al usuario
    lang = obtener_idioma_usuario(uid) or 'es'
    traducciones = obtener_traducciones_db(lang) or {}
    msg_falta_peso = traducciones.get(
        "04_bot_solic_peso_mensual",
        "⚖️ **Actualización de Peso Mensual Requerida**\n\n"
        "Para continuar con tus reportes de este nuevo mes, por favor ingresá a `/perfil` y tocá el botón **⚖️ Peso** para actualizar tu peso actual."
    ).replace('\\n', '\n')

    try:
        if update and update.message:
            await update.message.reply_text(msg_falta_peso, parse_mode="Markdown")
        elif update and update.callback_query:
            await update.callback_query.message.reply_text(msg_falta_peso, parse_mode="Markdown")
        elif context and hasattr(context, 'bot'):
            await context.bot.send_message(chat_id=int(uid), text=msg_falta_peso, parse_mode="Markdown")
    except Exception as e_msg:
        logger.error(f"No se pudo enviar aviso de peso mensual a {uid}: {e_msg}")

    return False       
    
#              INICIO                     FUNCIONES SOPORTE MULTILENGUAJE                   INICIO
# =============================================================================================================================================

_CACHE_IDIOMA_USUARIO: Dict[str, str] = {}
_CACHE_TRADUCCIONES: Dict[str, dict] = {}

def limpiar_cache_traducciones():
    _CACHE_TRADUCCIONES.clear()
    _CACHE_IDIOMA_USUARIO.clear()

def obtener_idioma_usuario(user_id):
    """Obtiene el idioma configurado para un usuario de Telegram usando caché en memoria."""
    if not user_id:
        return 'es'
    uid_str = str(user_id).split('.')[0].strip()
    if uid_str in _CACHE_IDIOMA_USUARIO:
        return _CACHE_IDIOMA_USUARIO[uid_str]
    conn, cur = None, None
    try:
        conn, cur = _asegurar_tabla_y_conectar("Usuarios", tipo_tabla="usuarios")
        cur.execute(
            'SELECT "Idioma" FROM "Usuarios" WHERE TRIM(SPLIT_PART("User ID", \'.\', 1)) = %s OR "User ID" = %s LIMIT 1',
            (uid_str, f"{uid_str}.0")
        )
        row = cur.fetchone()
        if row and row[0]:
            lang_val = str(row[0]).strip().lower()
            _CACHE_IDIOMA_USUARIO[uid_str] = lang_val
            return lang_val
    except Exception as e:
        logger.error(f"Error obteniendo idioma para {user_id}: {e}")
    finally:
        if cur:
            try: cur.close()
            except: pass
        if conn:
            try: conn.close()
            except: pass
    return 'es'

def obtener_traducciones_db(lang):
    """Consulta la tabla 'multi' en Supabase usando caché en memoria."""
    lang_clean = str(lang or "es").strip().lower()
    if lang_clean in _CACHE_TRADUCCIONES and _CACHE_TRADUCCIONES[lang_clean]:
        return _CACHE_TRADUCCIONES[lang_clean]

    traducciones = {}
    conn = None
    cur = None
    try:
        conn, cur = _asegurar_tabla_y_conectar("multi", tipo_tabla="comidas_precargadas")
        cur.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_schema = 'public' AND LOWER(table_name) = 'multi'
        """)
        columnas_reales = {row[0].strip().lower(): row[0] for row in cur.fetchall() if row[0]}
        
        col_var_real = columnas_reales.get('variables', 'variables')
        col_lang_real = (
            columnas_reales.get(lang_clean) or 
            columnas_reales.get('es') or 
            columnas_reales.get('en')
        )

        if not col_lang_real:
            return traducciones

        query = f'SELECT "{col_var_real}", "{col_lang_real}" FROM "multi"'
        cur.execute(query)
        for fila in cur.fetchall():
            var_name = str(fila[0] or "").strip()
            var_text = str(fila[1] or "").strip()
            if var_name and var_text:
                traducciones[var_name] = var_text
                traducciones[var_name.lower()] = var_text
        if traducciones:
            _CACHE_TRADUCCIONES[lang_clean] = traducciones
    except Exception as e:
        logger.error(f"Error al obtener traducciones de Supabase para el idioma {lang}: {e}")
    finally:
        if cur:
            try: cur.close()
            except: pass
        if conn:
            try: conn.close()
            except: pass
    return traducciones


def generar_pdf_resumen_bytes(mes_str, df_mes, df_presion, perfil, tmb_val, user_id):
    lang = obtener_idioma_usuario(user_id) or 'es'
    traducciones = obtener_traducciones_db(lang) or {}

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=25, leftMargin=25, topMargin=25, bottomMargin=25)
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle('DocTitle', parent=styles['Heading1'], fontSize=14, textColor=colors.HexColor('#1E3A8A'), spaceAfter=4)
    sub_style = ParagraphStyle('SubTitle', parent=styles['Heading2'], fontSize=10, textColor=colors.HexColor('#2563EB'), spaceBefore=6, spaceAfter=2)
    body_style = ParagraphStyle('Body', parent=styles['Normal'], fontSize=8, leading=10, textColor=colors.HexColor('#1E293B'))
    header_style = ParagraphStyle('HeaderStyle', parent=styles['Normal'], fontSize=8, leading=10, textColor=colors.white, fontName='Helvetica-Bold', alignment=1)

    t_titulo_tmpl = traducciones.get("08_PDF_resumen_titulo", "Reporte Nutricional Mensual - {mes_str}")
    t_usr_tmpl = traducciones.get("08_PDF_resumen_usuario_id", "**Usuario Telegram ID:** {user_id}")

    story = [
        Paragraph(f"<b>{t_titulo_tmpl.format(mes_str=mes_str)}</b>", title_style),
        Paragraph(re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t_usr_tmpl.format(user_id=user_id)), body_style),
        HRFlowable(width="100%", thickness=1, color=colors.HexColor('#2563EB'), spaceAfter=6)
    ]

    h_fecha = traducciones.get("08_PDF_resumen_th_fecha", "Fecha")
    h_cal_cons = traducciones.get("08_PDF_resumen_th_cal_cons", "Cal. Consumid.")
    h_cal_quem = traducciones.get("08_PDF_resumen_th_cal_quem", "Cal. Quemad.")
    h_bal_neto = traducciones.get("08_PDF_resumen_th_bal_neto", "Bal. Neto")
    h_prot = traducciones.get("08_PDF_resumen_th_proteinas", "Proteinas (g)")
    h_gras = traducciones.get("08_PDF_resumen_th_grasas", "Grasas (g)")
    h_carb = traducciones.get("08_PDF_resumen_th_carbs", "Carbohidratos (g)")
    h_fibr = traducciones.get("08_PDF_resumen_th_fibras", "Fibras (g)")

    headers_h1 = [h_fecha, h_cal_cons, h_cal_quem, h_bal_neto, h_prot, h_gras, h_carb, h_fibr]
    table_data_h1 = [[Paragraph(h, header_style) for h in headers_h1]]

    tot_cons, tot_quem, tot_prot, tot_gras, tot_carb, tot_fibr = 0.0, 0.0, 0.0, 0.0, 0.0, 0.0

    if df_mes is not None and not df_mes.empty:
        fechas_unicas = sorted(df_mes['Fecha'].unique())

        for f in fechas_unicas:
            sub = df_mes[df_mes['Fecha'] == f]
            
            c_cons = float(sub[sub['Calorias'] > 0]['Calorias'].sum()) if 'Calorias' in sub.columns else 0.0
            c_quem = float(abs(sub[sub['Calorias'] < 0]['Calorias'].sum())) if 'Calorias' in sub.columns else 0.0
            b_neto = c_cons - c_quem
            
            prot = float(sub['Proteinas'].sum()) if 'Proteinas' in sub.columns else 0.0
            gras = float(sub['Grasas'].sum()) if 'Grasas' in sub.columns else 0.0
            carb = float(sub['Carbohidratos'].sum()) if 'Carbohidratos' in sub.columns else 0.0
            fibr = float(sub['Fibras'].sum()) if 'Fibras' in sub.columns else 0.0

            tot_cons += c_cons
            tot_quem += c_quem
            tot_prot += prot
            tot_gras += gras
            tot_carb += carb
            tot_fibr += fibr

            table_data_h1.append([
                Paragraph(str(f), body_style),
                Paragraph(f"{int(round(c_cons))} kcal", body_style),
                Paragraph(f"{int(round(c_quem))} kcal", body_style),
                Paragraph(f"{int(round(b_neto))} kcal", body_style),
                Paragraph(f"{int(round(prot))} g", body_style),
                Paragraph(f"{int(round(gras))} g", body_style),
                Paragraph(f"{int(round(carb))} g", body_style),
                Paragraph(f"{int(round(fibr))} g", body_style)
            ])
        
        tot_neto = tot_cons - tot_quem
        dias_activos = len(fechas_unicas) if len(fechas_unicas) > 0 else 1

        lbl_tot = traducciones.get("08_PDF_resumen_total_mes", "TOTAL MES")
        lbl_prom = traducciones.get("08_PDF_resumen_prom_diario", "PROM. DIARIO")

        table_data_h1.append([
            Paragraph(f"<b>{lbl_tot}</b>", body_style),
            Paragraph(f"<b>{int(round(tot_cons))} kcal</b>", body_style),
            Paragraph(f"<b>{int(round(tot_quem))} kcal</b>", body_style),
            Paragraph(f"<b>{int(round(tot_neto))} kcal</b>", body_style),
            Paragraph(f"<b>{int(round(tot_prot))} g</b>", body_style),
            Paragraph(f"<b>{int(round(tot_gras))} g</b>", body_style),
            Paragraph(f"<b>{int(round(tot_carb))} g</b>", body_style),
            Paragraph(f"<b>{int(round(tot_fibr))} g</b>", body_style)
        ])

        table_data_h1.append([
            Paragraph(f"<b>{lbl_prom}</b>", body_style),
            Paragraph(f"<b>{int(round(tot_cons/dias_activos))} kcal</b>", body_style),
            Paragraph(f"<b>{int(round(tot_quem/dias_activos))} kcal</b>", body_style),
            Paragraph(f"<b>{int(round(tot_neto/dias_activos))} kcal</b>", body_style),
            Paragraph(f"<b>{int(round(tot_prot/dias_activos))} g</b>", body_style),
            Paragraph(f"<b>{int(round(tot_gras/dias_activos))} g</b>", body_style),
            Paragraph(f"<b>{int(round(tot_carb/dias_activos))} g</b>", body_style),
            Paragraph(f"<b>{int(round(tot_fibr/dias_activos))} g</b>", body_style)
        ])

    t1 = Table(table_data_h1, colWidths=[65, 75, 70, 70, 65, 60, 80, 55])
    t1.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2563EB')),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('BACKGROUND', (0, -2), (-1, -1), colors.HexColor('#F1F5F9'))
    ]))
    story.append(t1)

    story.append(PageBreak())
    
    sub_analisis = traducciones.get("08_PDF_resumen_analisis_sub", "Análisis Metabólico y Tabla Comparativa de Macronutrientes (Rangos Saludables)")
    story.append(Paragraph(f"<b>{sub_analisis}</b>", title_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#2563EB'), spaceAfter=6))

    perfil_dict = perfil if isinstance(perfil, dict) else {}
    m = calcular_metricas_mensuales(df_mes, perfil_dict, user_id=user_id, mes_str=mes_str)

    th_nutriente = traducciones.get("08_PDF_resumen_th_nutriente", "Nutriente / Métrica")
    th_prom_real = traducciones.get("08_PDF_resumen_th_prom_real", "Promedio Diario Real (Mes)")
    th_rango_salud = traducciones.get("08_PDF_resumen_th_rango_salud", "Rango / Mínimo Saludable")

    n_cal = traducciones.get("08_PDF_resumen_nutr_calorias", "Balance Neto (kcal)")
    n_prot = traducciones.get("08_PDF_resumen_nutr_proteinas", "Proteínas")
    n_gras = traducciones.get("08_PDF_resumen_nutr_grasas", "Grasas")
    n_carb = traducciones.get("08_PDF_resumen_nutr_carbs", "Carbohidratos")
    n_fibr = traducciones.get("08_PDF_resumen_nutr_fibras", "Fibras")
    min_tpl = traducciones.get("08_PDF_resumen_minimo", "Mínimo {val} g")

    table_comp = [
        [Paragraph(f"<b>{th_nutriente}</b>", header_style), Paragraph(f"<b>{th_prom_real}</b>", header_style), Paragraph(f"<b>{th_rango_salud}</b>", header_style)],
        [Paragraph(n_cal, body_style), Paragraph(f"{m.get('prom_bal_neto', 0)} kcal", body_style), Paragraph(f"{m.get('cal_min', 0)} - {m.get('cal_max', 0)} kcal", body_style)],
        [Paragraph(n_prot, body_style), Paragraph(f"{m.get('prom_prot', 0)} g", body_style), Paragraph(f"{m.get('prot_min', 0)} - {m.get('prot_max', 0)} g", body_style)],
        [Paragraph(n_gras, body_style), Paragraph(f"{m.get('prom_gras', 0)} g", body_style), Paragraph(f"{m.get('gras_min', 0)} - {m.get('gras_max', 0)} g", body_style)],
        [Paragraph(n_carb, body_style), Paragraph(f"{m.get('prom_carb', 0)} g", body_style), Paragraph(f"{m.get('carb_min', 0)} - {m.get('carb_max', 0)} g", body_style)],
        [Paragraph(n_fibr, body_style), Paragraph(f"{m.get('prom_fibr', 0)} g", body_style), Paragraph(min_tpl.format(val=m.get('fibr_min', 0)), body_style)]
    ]
    t_comp = Table(table_comp, colWidths=[150, 185, 185])
    t_comp.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2563EB')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8FAFC')])
    ]))
    story.append(t_comp)
    story.append(Spacer(1, 4))

    peso_act_pdf = round(float(m.get('peso_actual', 0)), 1)
    peso_ref_pdf = round(float(m.get('peso_referencia', 0)), 1)

    p_perfil_tmpl = traducciones.get("08_PDF_resumen_perfil_reg", "• <b>PERFIL REGISTRADO EN EL MES ({mes_str}):</b> Peso Registrado: {peso_act_pdf} kg | Peso Objetivo de esta etapa : {peso_ref_pdf} kg |")
    p_cambio_tmpl = traducciones.get("08_PDF_resumen_cambio_peso", "• <b>TENDENCIA ESTIMADA DE PESO:</b> {cambio_txt}")
    p_act_tmpl = traducciones.get("08_PDF_resumen_act_fisica", "• <b>ACTIVIDAD FÍSICA PROMEDIO:</b> {act_minutos} min/día (Rango recomendado: {act_min} - {act_max} min/día)")
    p_nota_act = traducciones.get("08_PDF_resumen_nota_act", "<i>(Nota: Los rangos de actividad consideran impacto corporal; actividades de bajo impacto como aquagym, natación o yoga no aplican restricciones de sobrepeso).</i>")

    story.append(Paragraph(p_perfil_tmpl.format(mes_str=mes_str, peso_act_pdf=peso_act_pdf, peso_ref_pdf=peso_ref_pdf), body_style))
    
    cambio_val = float(m.get('cambio_peso_kg', 0))
    mensaje_variacion = obtener_mensaje_variacion_peso(cambio_val, traducciones)
    story.append(Paragraph(p_cambio_tmpl.format(cambio_txt=mensaje_variacion), body_style))
    
    story.append(Paragraph(p_act_tmpl.format(act_minutos=m.get('prom_minutos_act', 0), act_min=m.get('act_min', 30), act_max=m.get('act_max', 60)), body_style))
    story.append(Spacer(1, 2))
    story.append(Paragraph(p_nota_act, body_style))

    story.append(Spacer(1, 6))
    
    # --- NUEVA LÓGICA DE DISCLAIMER ---
    es_personalizado = m.get('valores_personalizados', False)
    id_prof = str(perfil_dict.get('profesional', '123456789')).strip()
    
    if es_personalizado:
        nota_pdf = traducciones.get("08_pdf_resumen_nota_pers", "<i>👨‍⚕️ <b>Nota Clínica:</b> Las metas y rangos de macronutrientes de este reporte han sido analizados, personalizados y aprobados explícitamente por tu profesional a cargo, reemplazando el cálculo estándar.</i>")
    elif id_prof != "123456789" and id_prof != "S/D" and id_prof != "":
        nota_pdf = traducciones.get("08_pdf_resumen_nota_prof_pend", "<i>🤖 <b>Nota del Sistema:</b> Tu profesional a cargo aún no ha personalizado las metas para este período. Los rangos mostrados han sido calculados de forma automática por el motor clínico del asistente (Fórmulas estandarizadas).</i>")
    else:
        nota_pdf = traducciones.get("08_pdf_resumen_nota_auto", "<i>🤖 <b>Nota del Sistema:</b> Reporte generado mediante métricas analíticas directas y cálculos automatizados. La tendencia de peso indicada es una proyección matemática aproximada calculada en base a tus registros.</i>")

    story.append(Paragraph(nota_pdf, body_style))

    doc.build(story)
    buffer.seek(0)
    return buffer

async def procesar_y_enviar_informe_mensual(context, user_id: int, chat_destino: int, mes_target: str, es_automatico_15: bool = False, forzar_envio: bool = False):
    lang = obtener_idioma_usuario(user_id) or 'es'
    traducciones = obtener_traducciones_db(lang) or {}

    try:
        peso_ok = await _validar_peso_mes_actual(context=context, user_id=user_id)
        if not peso_ok and not forzar_envio:
            return False

        df_datos = await asyncio.to_thread(obtener_datos_usuario, user_id) 
        if df_datos.empty or 'Fecha' not in df_datos.columns:
            msg_nodata = traducciones.get("08_sup_inf_no_registros", "⚠️ No hay suficientes registros para generar el reporte.")
            await context.bot.send_message(chat_id=chat_destino, text=msg_nodata)
            return False

        df_datos['Fecha_dt'] = pd.to_datetime(df_datos['Fecha'], errors='coerce').dt.tz_localize(None).dt.normalize()
        
        ahora_arg = obtener_ahora_arg()
        if hasattr(ahora_arg, 'tzinfo') and ahora_arg.tzinfo is not None:
            ahora_arg = ahora_arg.replace(tzinfo=None)
        
        hoy_ts = pd.Timestamp(ahora_arg).normalize()
        ayer_ts = hoy_ts - pd.Timedelta(days=1)
        mes_actual_str = hoy_ts.strftime("%Y-%m")

        if es_automatico_15:
            inicio_periodo = pd.Timestamp(f"{mes_target}-01").normalize()
            fin_periodo = pd.Timestamp(f"{mes_target}-14").normalize()
            etiqueta_tmpl = traducciones.get("08_sup_inf_periodo_quincenal", "Quincenal ({mes_target}: 1 al 14)")
            etiqueta_periodo = etiqueta_tmpl.format(mes_target=mes_target)
        else:
            inicio_periodo = pd.Timestamp(f"{mes_target}-01").normalize()
            if mes_target == mes_actual_str:
                fin_periodo = ayer_ts
                etiqueta_tmpl = traducciones.get("08_sup_inf_periodo_mes_actual", "Mes Actual en curso ({mes_target}: del 01 al {ayer_ts})")
                etiqueta_periodo = etiqueta_tmpl.format(mes_target=mes_target, ayer_ts=ayer_ts.strftime('%d/%m'))
            else:
                fin_periodo = (inicio_periodo + pd.offsets.MonthEnd(0)).normalize()
                etiqueta_tmpl = traducciones.get("08_sup_inf_periodo_mes_completo", "Mes Completo ({mes_target})")
                etiqueta_periodo = etiqueta_tmpl.format(mes_target=mes_target)

        df_filtrado = df_datos[(df_datos['Fecha_dt'] >= inicio_periodo) & (df_datos['Fecha_dt'] <= fin_periodo)].copy()

        if df_filtrado.empty:
            msg_template = traducciones.get("08_sup_inf_sin_registros_periodo", "⚠️ No se encontraron registros cerrados para el período {etiqueta_periodo}.")
            msg_closed = msg_template.format(etiqueta_periodo=etiqueta_periodo)
            await context.bot.send_message(chat_id=chat_destino, text=msg_closed)
            return False

        perfil = obtener_perfil_usuario(user_id, mes_target=mes_target) or {}
        m = calcular_metricas_mensuales(df_filtrado, perfil, user_id=user_id, mes_str=mes_target) or {}

        df_presion = pd.DataFrame()
        tmb_val = perfil.get('tmb', 0) if isinstance(perfil, dict) else 0
        pdf_buffer = await asyncio.to_thread(
            generar_pdf_resumen_bytes,
            mes_target,
            df_filtrado,
            df_presion,
            perfil,
            tmb_val,
            user_id
        )
        
        # Envío del informe al usuario
        cap_tmpl = traducciones.get("08_sup_inf_caption_reporte", "📊 **Reporte Mensual correspondiente a {mes_target}**")
        caption_txt = cap_tmpl.format(mes_target=mes_target)
        
        await context.bot.send_document(
            chat_id=chat_destino,
            document=pdf_buffer,
            filename=f"Informe_Mensual_{mes_target}.pdf",
            caption=caption_txt,
            parse_mode="Markdown"
        )

        # --- ALERTA CLÍNICA AUTOMÁTICA AL PROFESIONAL SI TIENE MÉDICO ASIGNADO ---
        prof_asignado = str(perfil.get("profesional", "")).strip() if isinstance(perfil, dict) else ""
        if not prof_asignado:
            # Intentar buscar el profesional desde la tabla de usuarios
            conn_u, cur_u = None, None
            try:
                uid_c = str(user_id).split('.')[0].strip()
                conn_u, cur_u = _asegurar_tabla_y_conectar("Usuarios", tipo_tabla="usuarios")
                cur_u.execute('SELECT "profesional" FROM "Usuarios" WHERE TRIM(SPLIT_PART("User ID", \'.\', 1)) = %s OR "User ID" = %s LIMIT 1', (uid_c, f"{uid_c}.0"))
                fila_prof = cur_u.fetchone()
                if fila_prof and fila_prof[0]:
                    prof_asignado = str(fila_prof[0]).split('.')[0].strip()
            except Exception:
                pass
            finally:
                if cur_u:
                    try: cur_u.close()
                    except Exception: pass
                if conn_u:
                    try: conn_u.close()
                    except Exception: pass

        if prof_asignado and prof_asignado != "123456789":
            try:
                # Verificar desvío respecto a los rangos clínicos
                bal_neto = m.get("prom_bal_neto", 0)
                c_min = m.get("cal_min", 0)
                c_max = m.get("cal_max", 0)
                
                desvio = False
                motivo_desvio = ""
                if bal_neto < c_min:
                    desvio = True
                    m_inferior_tmpl = traducciones.get("08_sup_inf_motivo_inf", "Balance neto inferior al mínimo establecido ({bal_neto} kcal vs mín {c_min} kcal)")
                    motivo_desvio = m_inferior_tmpl.format(bal_neto=bal_neto, c_min=c_min)
                elif bal_neto > c_max:
                    desvio = True
                    m_superior_tmpl = traducciones.get("08_sup_inf_motivo_sup", "Balance neto superior al máximo establecido ({bal_neto} kcal vs máx {c_max} kcal)")
                    motivo_desvio = m_superior_tmpl.format(bal_neto=bal_neto, c_max=c_max)

                if desvio:
                    alerta_tmpl = traducciones.get(
                        "08_sup_inf_alerta_medico",
                        "⚠️ **ALERTA CLÍNICA DE DESVÍO**\n\nEl paciente **{nombre_paciente}** (ID: `{user_id}`) ha presentado un desvío en su reporte mensual de `{mes_target}`:\n• *Motivo:* {motivo_desvio}\n\nSe adjunta copia del informe para su revisión."
                    )
                    alerta_medico = alerta_tmpl.format(
                        nombre_paciente=perfil.get('Nombre', user_id),
                        user_id=user_id,
                        mes_target=mes_target,
                        motivo_desvio=motivo_desvio
                    ).replace('\\n', '\n')
                    
                    pdf_buffer.seek(0)
                    await context.bot.send_message(chat_id=int(prof_asignado), text=alerta_medico, parse_mode="Markdown")
                    pdf_buffer.seek(0)
                    await context.bot.send_document(
                        chat_id=int(prof_asignado),
                        document=pdf_buffer,
                        filename=f"Alerta_Paciente_{user_id}_{mes_target}.pdf"
                    )
            except Exception as e_medico:
                logger.error(f"Error al enviar alerta clínica al profesional {prof_asignado} para el usuario {user_id}: {e_medico}")

        return True
    except Exception as e:
        logger.error(f"Error in procesar_y_enviar_informe_mensual for {user_id}: {e}")
        return False
   
async def limpiar_teclado_anterior(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Elimina los botones del menú anterior si el usuario inicia una nueva acción."""
    chat_id = update.effective_chat.id if update.effective_chat else None
    if not chat_id:
        return

    # Detectamos si el usuario acaba de enviar un comando (ej: /dia, /perfil, /x)
    es_comando = bool(
        update.message and 
        update.message.text and 
        update.message.text.strip().startswith('/')
    )

    # 1. Si está enviando el valor de edición (texto o audio) y NO es un comando nuevo,
    # conservamos 'last_menu_msg_id' para que pueda actualizar el cartel original.
    if update.message and not es_comando and (
        context.user_data.get('awaiting_edit_item_val') or 
        context.user_data.get('awaiting_custom_date')
    ):
        return

    # Si mandó un comando nuevo mientras estaba a mitad de una edición, limpiamos los estados colgados
    if es_comando:
        context.user_data.pop('awaiting_edit_item_val', None)
        context.user_data.pop('editing_item_idx', None)
        context.user_data.pop('awaiting_custom_date', None)
        msg_solic_ed = context.user_data.pop('msg_solicitud_edit_id', None)
        if msg_solic_ed:
            try: await context.bot.delete_message(chat_id=chat_id, message_id=msg_solic_ed)
            except Exception: pass

    # 2. Si el usuario tocó un botón dentro del mismo menú de confirmación:
    if update.callback_query and update.callback_query.data:
        cb_data = update.callback_query.data
        
        # Si cambia momento (set_m_), fecha rápida (set_d_hoy/ayer) o borra un ítem (del_item_),
        # aseguramos que el ID quede registrado y dejamos que render_confirmation_screen actualice el cartel.
        # Si luego el usuario pasa a otro comando, el Punto 3 borrará estos botones.
        if cb_data.startswith(("set_m_", "del_item_")) or cb_data in ("set_d_hoy", "set_d_ayer"):
            context.user_data['last_menu_msg_id'] = update.callback_query.message.message_id
            return
            
        # Si toca editar ítem (edit_item_) o pedir otra fecha (set_d_otro/custom),
        # BORRAMOS los botones de la pantalla ahora mismo, pero guardamos 'last_menu_msg_id'
        # para poder restaurar el cartel cuando ingrese el número.
        if cb_data.startswith("edit_item_") or cb_data in ("set_d_otro", "set_d_custom"):
            last_msg_id = update.callback_query.message.message_id
            context.user_data['last_menu_msg_id'] = last_msg_id
            try:
                await context.bot.edit_message_reply_markup(
                    chat_id=chat_id,
                    message_id=last_msg_id,
                    reply_markup=None
                )
            except Exception:
                pass
            return

    # 3. Para cualquier otra acción o comando nuevo, borramos los botones del mensaje anterior y limpiamos el ID
    last_msg_id = context.user_data.pop('last_menu_msg_id', None)
    if last_msg_id:
        try:
            await context.bot.edit_message_reply_markup(
                chat_id=chat_id,
                message_id=last_msg_id,
                reply_markup=None
            )
        except Exception:
            pass
            
def requiere_registro(func):
    """Decorador que verifica registro con WHERE directo, controla timeouts globales y bloquea usuarios suspendidos."""
    @wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
        if func.__name__ in ("cmd_start", "cmd_soporte", "cmd_ingreso_start", "cmd_pagar", "cmd_registrar_profesional"):
            if 'limpiar_teclado_anterior' in globals():
                await limpiar_teclado_anterior(update, context)
            return await func(update, context, *args, **kwargs)

        tiempo_actual = time_mod.time()
        ultimo_acceso = context.user_data.get('ultimo_acceso', tiempo_actual)

        estados_staff = [
            'campo_clinico_a_editar', 'esperando_texto_nota_para', 'esperando_nota_informe_para',
            'esperando_usuario_saldo', 'esperando_estrellas_saldo_para'
        ]
        estados_pendientes = [
            'awaiting_edit_item_val', 'editing_item_idx', 'awaiting_custom_date',
            'awaiting_del_custom_date', 'awaiting_diario_custom_date',
            'awaiting_presion_nota', 'pending_presion_foto', 'msg_solicitud_perfil_id',
            'awaiting_edit_perfil_peso', 'awaiting_edit_perfil_altura', 'awaiting_edit_perfil_cintura',
            'awaiting_edit_perfil_cuello', 'awaiting_edit_perfil_cadera', 'awaiting_edit_perfil_nombre',
            'awaiting_edit_perfil_edad', 'awaiting_edit_perfil_sexo', 'awaiting_edit_perfil_actividad',
            'awaiting_edit_perfil_objetivo', 'awaiting_edit_perfil_ritmo', 'awaiting_edit_perfil_idioma',
            'awaiting_edit_perfil_prof', 'msg_solicitud_edit_id', 'pending_items',
            'esperando_consulta_ayuda', 'act_manual_step', 'act_manual_data', 'msg_act_manual_id',
            'awaiting_barcode_input', 'msg_solicitud_barcode_id', 'awaiting_activity_text', 'awaiting_activity_voice'
        ] + estados_staff

        tenia_algo_pendiente = any(key in context.user_data for key in estados_pendientes)
        es_flujo_staff = (func.__name__ == "handle_message" and any(context.user_data.get(k) for k in estados_staff))

        if update.message and not es_administrador(update.effective_user.id) and not tenia_algo_pendiente:
            ultimo_msg_ts = context.user_data.get('ultimo_msg_ts', 0)
            restante = 10 - (tiempo_actual - ultimo_msg_ts)
            if restante > 0:
                _lang_rl = obtener_idioma_usuario(update.effective_user.id) or "es"
                _trad_rl = obtener_traducciones_db(_lang_rl) or {}
                _msg_rl = _trad_rl.get(
                    "04_bot_espera_anti_spam",
                    "⏳ **Aguardá {segundos} segundos** antes de enviar otro mensaje o imagen."
                ).replace("\\n", "\n").format(segundos=int(restante) + 1)
                await update.message.reply_text(_msg_rl, parse_mode="Markdown")
                return
            context.user_data['ultimo_msg_ts'] = tiempo_actual

        if tenia_algo_pendiente and (tiempo_actual - ultimo_acceso > 180):
            msg_zombie = context.user_data.get('last_menu_msg_id') or context.user_data.get('msg_act_manual_id') or context.user_data.get('msg_solicitud_edit_id') or context.user_data.get('msg_solicitud_perfil_id')
            if msg_zombie and update.effective_chat:
                try: await context.bot.edit_message_reply_markup(chat_id=update.effective_chat.id, message_id=msg_zombie, reply_markup=None)
                except Exception: pass

            for key in estados_pendientes:
                context.user_data.pop(key, None)
            context.user_data.pop('last_menu_msg_id', None)

            _lang_to = obtener_idioma_usuario(update.effective_user.id) if update.effective_user else "es"
            _trad_to = obtener_traducciones_db(_lang_to or "es") or {}
            msg_timeout = _trad_to.get(
                "04_bot_timeout_operacion",
                "⏳ **Tiempo de espera agotado (3 minutos).**\n\nPor seguridad, se desactivaron los botones del menú anterior y se canceló la operación que estaba pendiente.\n👉 Volvé a enviar el comando o tus datos para iniciar de nuevo."
            ).replace("\\n", "\n")
            if update.callback_query:
                await update.callback_query.answer(msg_timeout, show_alert=True)
            elif update.message:
                await update.message.reply_text(msg_timeout, parse_mode="Markdown")

            context.user_data['ultimo_acceso'] = tiempo_actual
            return

        context.user_data['ultimo_acceso'] = tiempo_actual

        if es_flujo_staff:
            return await func(update, context, *args, **kwargs)
            return
            
        context.user_data['ultimo_acceso'] = tiempo_actual

        if 'limpiar_teclado_anterior' in globals():
            await limpiar_teclado_anterior(update, context)
            
        user_id = str(update.effective_user.id).strip()
        encontrado = False
        esta_activo = True
        estado_val = "0"
        lang = "es"

        def _consultar_usuario_db(uid_clean):
            conn, cur = _asegurar_tabla_y_conectar("Usuarios", tipo_tabla="usuarios")
            try:
                cur.execute(
                    'SELECT "Estado", "Idioma" FROM "Usuarios" WHERE TRIM(SPLIT_PART("User ID", \'.\', 1)) = %s OR "User ID" = %s LIMIT 1',
                    (uid_clean, f"{uid_clean}.0")
                )
                return cur.fetchone()
            finally:
                cur.close()
                conn.close()

        try:
            fila = await asyncio.to_thread(_consultar_usuario_db, user_id)
            if fila is not None:
                encontrado = True
                estado_val = str(fila[0] if fila[0] is not None else "0").strip().lower()
                if fila[1]:
                    lang = str(fila[1]).strip().lower()
                if estado_val in ['baja', 'suspendido']:
                    esta_activo = False
        except Exception as e:
            logger.error(f"Error al verificar registro y pagos en decorador: {e}")

        traducciones = obtener_traducciones_db(lang) or {}

        mensaje_no_registrado = traducciones.get(
            "04_bot_no_registrado", 
            "⚠️ **¡Aún no estás registrado!**\n\n"
            "Para usar este comando y acceder a tu plan nutricional, primero debés registrarte.\n\n"
            "👉 Usá el comando `/alta` para crear tu perfil en un par de pasos."
        ).replace('\\n', '\n')        
        
        mensaje_deshabilitado = traducciones.get(
            "04_bot_deshabilitado", 
            "❌ **Tu cuenta ha sido deshabilitada por inactividad o eliminación del sistema. Por favor, contactá al administrador.**"
        )

        if not encontrado:
            txt_alert_reg = traducciones.get("04_bot_alert_reg", "⚠️ Registro requerido")
            if update.message:
                await update.message.reply_text(mensaje_no_registrado, parse_mode="Markdown")
            elif update.callback_query:
                await update.callback_query.answer(txt_alert_reg, show_alert=True)
                await update.callback_query.message.reply_text(mensaje_no_registrado, parse_mode="Markdown")
            return

        if not esta_activo:
            txt_alert_disabled = traducciones.get("04_bot_alert_disabled", "⚠️ Cuenta deshabilitada")
            if update.message:
                await update.message.reply_text(mensaje_deshabilitado, parse_mode="Markdown")
            elif update.callback_query:
                await update.callback_query.answer(txt_alert_disabled, show_alert=True)
                await update.callback_query.message.reply_text(mensaje_deshabilitado, parse_mode="Markdown")
            return

        if estado_val == '3':
            mensaje_bloqueo = traducciones.get(
                "04_bot_prueba_fin",
                "⚠️ **Tu período de prueba gratuito ha finalizado.**\n\n"
                "Para seguir usando todas las funciones del asistente, podés activar tu cuenta abonando los días que restan hasta fin de mes.\n\n"
                "Una vez abonado, volverás a tener acceso total y tu ciclo de facturación se alineará al día 1 del mes próximo."
            ).replace('\\n', '\n')

            txt_btn_activar = traducciones.get("04_bot_btn_activar_mes", "⭐ Activar mes en curso")
            keyboard = InlineKeyboardMarkup([
                [InlineKeyboardButton(txt_btn_activar, callback_data="rescate_mensual")]
            ])
            
            txt_alert_susp = traducciones.get("04_bot_alert_susp", "⚠️ Cuenta suspendida")
            
            if update.message:
                await update.message.reply_text(mensaje_bloqueo, reply_markup=keyboard, parse_mode="Markdown")
            elif update.callback_query:
                await update.callback_query.answer(txt_alert_susp, show_alert=True)
                await update.callback_query.message.reply_text(mensaje_bloqueo, reply_markup=keyboard, parse_mode="Markdown")
            return

        return await func(update, context, *args, **kwargs)
    return wrapper

        
# =============================================================================================================================================
#              FINAL                          FUNCIONES AUXILIARES INTERNAS                  FINAL
# =============================================================================================================================================

# ======================================================================================================================================       
#                INICIO                       14 FUNCIONES IA                                      INICIO
# ======================================================================================================================================

def _llamar_openrouter_sync(modelo: str, system_prompt: str, prompt_usuario: str, base64_image: str = None, audio_bytes: bytes = None, json_mode: bool = True, temperature: float = 0.1, max_tokens: int = 1500) -> str:
    if not API_KEY_ROUTER:
        raise Exception("OPEN_ROUTER_API_KEY no configurada.")

    # Si viene audio (.ogg de Telegram) y tenemos Groq, transcribimos con Whisper en 0.5s
    if audio_bytes and API_KEY_GROQ:
        try:
            r_wh = requests.post(
                "https://api.groq.com/openai/v1/audio/transcriptions",
                headers={"Authorization": f"Bearer {API_KEY_GROQ}"},
                files={"file": ("audio.ogg", bytes(audio_bytes), "audio/ogg")},
                data={"model": GROQ_MODELO_WHISPER, "response_format": "json"},
                timeout=12
            )
            if r_wh.status_code == 200:
                transcripcion_previa = r_wh.json().get("text", "").strip()
                if transcripcion_previa:
                    prompt_usuario = f"Transcripción exacta del audio del usuario: '{transcripcion_previa}'. Procesá esta solicitud respetando el JSON requerido."
                    audio_bytes = None
                    if modelo == ROUTER_AUDIO:
                        modelo = ROUTER_TEXTO
        except Exception as e_wh:
            logger.warning(f"Whisper previo para OpenRouter falló, enviando audio directo: {e_wh}")

    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {API_KEY_ROUTER}",
        "Content-Type": "application/json"
    }

    messages = []
    es_gemma = "gemma" in modelo.lower()
    if system_prompt and not es_gemma:
        messages.append({"role": "system", "content": system_prompt})
        texto_final_usr = prompt_usuario
    elif system_prompt and es_gemma:
        texto_final_usr = f"{system_prompt}\n\n---\nSOLICITUD DEL USUARIO:\n{prompt_usuario}"
    else:
        texto_final_usr = prompt_usuario

    if base64_image:
        user_content = [
            {"type": "text", "text": texto_final_usr},
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}}
        ]
    elif audio_bytes:
        b64_audio = base64.b64encode(bytes(audio_bytes)).decode("utf-8")
        user_content = [
            {"type": "text", "text": texto_final_usr},
            {"type": "input_audio", "input_audio": {"data": b64_audio, "format": "ogg"}}
        ]
    else:
        user_content = texto_final_usr

    messages.append({"role": "user", "content": user_content})
    payload = {
        "model": modelo,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens
    }

    resp = requests.post(url, headers=headers, json=payload, timeout=25)
    if resp.status_code == 200:
        contenido = resp.json()["choices"][0]["message"]["content"].strip()
        contenido = re.sub(r"<think>.*?</think>", "", contenido, flags=re.DOTALL).strip()
        if json_mode:
            match_json = re.search(r"\{.*\}", contenido, flags=re.DOTALL)
            if match_json:
                return match_json.group(0).strip()
        return contenido
    raise Exception(f"OpenRouter HTTP {resp.status_code}: {resp.text[:180]}")


async def ejecutar_consulta_ia(
    prompt: str,
    max_tokens: int = 1500,
    temperature: float = 0.4,
    system_prompt: str = None,
    modelo_override: str = None,
):
    configuracion_gen = {
        "temperature": temperature,
        "max_output_tokens": max_tokens,
    }
    secuencia = [
        ("GEMINI", modelo_override or MODELO_TEXTO),
        ("OPENROUTER", ROUTER_TEXTO),
        ("GEMINI", MODELO_RESPALDO),
        ("OPENROUTER", ROUTER_RESPALDO),
    ]
    for prov, mod in secuencia:
        try:
            if prov == "GEMINI":
                model = genai.GenerativeModel(mod, system_instruction=system_prompt)
                response = await asyncio.to_thread(model.generate_content, prompt, generation_config=configuracion_gen)
                if response and response.text:
                    return response.text.strip()
            else:
                res_txt = await asyncio.to_thread(_llamar_openrouter_sync, mod, system_prompt, prompt, None, None, False, temperature, max_tokens)
                if res_txt:
                    return res_txt
        except Exception as e:
            logger.warning(f"⚠️ Falla en ejecutar_consulta_ia [{prov} - {mod}]: {e}")
    return ""

  
def obtener_nombre_lenguaje_ia(user_id=None):
    if not user_id:
        return "Español"
    conn, cur = None, None
    try:
        uid_c = str(user_id).split('.')[0].strip()
        conn, cur = _asegurar_tabla_y_conectar("Usuarios", tipo_tabla="usuarios")
        cur.execute('SELECT "Idioma" FROM "Usuarios" WHERE TRIM(SPLIT_PART("User ID", \'.\', 1)) = %s OR "User ID" = %s LIMIT 1', (uid_c, f"{uid_c}.0"))
        row = cur.fetchone()
        if row and row[0]:
            return str(row[0]).strip()
    except Exception as e:
        logger.error(f"Error obteniendo lenguaje IA para {user_id}: {e}")
    finally:
        if cur:
            try: cur.close()
            except Exception: pass
        if conn:
            try: conn.close()
            except Exception: pass
    return "Español"


async def analizar_con_ia(prompt_text, user_id=None, msg_obj=None, contar_limite=True):
    if contar_limite:
        permitido, msg_limite = await asyncio.to_thread(verificar_limite_diario_ia, user_id, tipo="texto")
        if not permitido:
            if msg_obj:
                try: await msg_obj.edit_text(msg_limite, parse_mode="Markdown")
                except Exception: pass
            return {"tipo": "LIMITE"}

    nombre_lenguaje = await asyncio.to_thread(obtener_idioma_usuario, user_id) or "es"
    traducciones = obtener_traducciones_db(nombre_lenguaje) or {}
    ahora = obtener_ahora_arg()
    fecha_hoy = ahora.strftime("%Y-%m-%d")
    mes_actual = ahora.strftime("%Y-%m")

    system_prompt = (
        f"Sos un asistente inteligente de salud. Idioma: {nombre_lenguaje}. "
        f"La fecha de HOY es {fecha_hoy} y el mes actual es {mes_actual}.\n"
        f"Clasificá el texto ingresado en SOLO TRES opciones:\n"
        "1. COMIDA (alimentos/bebidas)\n"
        "2. ACTIVIDAD (ejercicio)\n"
        "3. RECHAZO (cualquier otra cosa ajena al registro)\n\n"
        "REGLA ANTI-SPAM: Si el usuario ingresa alimentos ficticios, combinaciones absurdas (ej: 'piedras con mayonesa') o cantidades humanamente imposibles de ingerir en una sola comida (ej: '50 pizzas', '20 litros de bebida'), clasificalo inmediatamente como RECHAZO.\n\n"
        "REGLA MATEMÁTICA PARA COMIDAS: Calorías = (Proteínas*4) + (Carbohidratos*4) + (Grasas*9). Ajustá los valores para que la ecuación sea perfecta.\n"
        "Devolvé EXCLUSIVAMENTE un JSON estricto según estas reglas:\n"
        "SI ES COMIDA: {\"tipo\": \"Comida\", \"items\": [{\"alimento\": \"...\", \"peso\": 0, \"calorias\": 0, \"proteinas\": 0, \"grasas\": 0, \"carbohidratos\": 0, \"fibras\": 0}]}\n"
        "SI ES ACTIVIDAD: {\"tipo\": \"Actividad\", \"items\": [{\"alimento\": \"[MINUTOS] min [DETALLE COMPLETO]\", \"peso\": 0, \"calorias\": -0, \"proteinas\": 0, \"grasas\": 0, \"carbohidratos\": 0, \"fibras\": 0}]} "
        "(REGLA OBLIGATORIA PARA ACTIVIDAD: El campo 'alimento' DEBE empezar SIEMPRE con los minutos en número seguidos de 'min' y mantener todo el detalle del texto original sin resumir. Ejemplo: '50 min caminata en el parque recorriendo 3000 metros').\n"
        "SI ES RECHAZO: {\"tipo\": \"Rechazo\"}"
    )

    configuracion_gen = {"response_mime_type": "application/json", "temperature": 0.1}
    secuencia_texto = [
        ("GEMINI", MODELO_TEXTO),
        ("OPENROUTER", ROUTER_TEXTO),
        ("GEMINI", MODELO_RESPALDO),
        ("OPENROUTER", ROUTER_RESPALDO),
    ]

    for idx, (prov, mod) in enumerate(secuencia_texto):
        try:
            if prov == "GEMINI":
                model = genai.GenerativeModel(mod, system_instruction=system_prompt)
                response = await asyncio.to_thread(model.generate_content, prompt_text, generation_config=configuracion_gen)
                texto_limpio = response.text.replace("```json", "").replace("```", "").strip()
            else:
                texto_raw = await asyncio.to_thread(_llamar_openrouter_sync, mod, system_prompt, prompt_text, None, None, True, 0.1)
                texto_limpio = texto_raw.replace("```json", "").replace("```", "").strip()
            return json.loads(texto_limpio)
        except Exception as e_mod:
            logger.warning(f"⚠️ Falla Texto ({prov} - {mod}): {e_mod}. Pasando al siguiente respaldo...")
            notificar_fallo_modelo_admin(prov, mod, "Texto Bot", str(e_mod))
            if msg_obj and idx == 0:
                msg_ocupado = traducciones.get("06_bot_ia_main_busy", "⚠️ Servidor principal ocupado. Cambiando a servidor de respaldo...")
                try: await msg_obj.edit_text(msg_ocupado)
                except Exception: pass
            elif msg_obj and idx == 2:
                msg_emerg = traducciones.get("06_bot_ia_backup_busy", "⚠️ Reintentando conexión con servidor de emergencia...")
                try: await msg_obj.edit_text(msg_emerg)
                except Exception: pass

    logger.error("❌ Fallaron todos los modelos de texto (GEMINI -> OPENROUTER -> GEMINI -> OPENROUTER)")
    return {"items": [], "tipo": "Error_IA"}


async def analizar_imagen_con_ia(base64_image: str, user_id=None, msg_obj=None, caption=""):
    permitido, msg_limite = await asyncio.to_thread(verificar_limite_diario_ia, user_id, tipo="foto")
    if not permitido:
        if msg_obj:
            try: await msg_obj.edit_text(msg_limite, parse_mode="Markdown")
            except Exception: pass
        return {"tipo": "LIMITE"}

    nombre_lenguaje = await asyncio.to_thread(obtener_idioma_usuario, user_id) or "es"
    ahora = obtener_ahora_arg()
    fecha_hoy = ahora.strftime("%Y-%m-%d")
    mes_actual = ahora.strftime("%Y-%m")

    system_prompt = (
        f"Sos un software analítico clínico y bromatológico. Idioma: ({nombre_lenguaje}).\n"
        f"La fecha de HOY es {fecha_hoy} y el mes actual es {mes_actual}.\n"
        f"Analizá la imagen y determiná si corresponde a un TENSIÓMETRO DIGITAL, a un PLATO DE COMIDA/BEBIDA, o a NINGUNO, y actuá según estas reglas:\n\n"
        f"1. SI ES UN TENSIÓMETRO: Extraé la presión sistólica (alta), diastólica (baja) y las pulsaciones. El campo 'tipo' debe ser 'Presion'.\n"
        f"2. SI ES COMIDA: Aplicá CERO INVENCIÓN. Identificá los alimentos basándote en tablas oficiales (ej. USDA). REGLA MATEMÁTICA ESTRICTA: Las calorías deben coincidir exactamente con la fórmula (Proteínas * 4) + (Carbohidratos * 4) + (Grasas * 9). Ajustá los valores en silencio hasta que la ecuación sea matemáticamente perfecta. El campo 'tipo' debe ser 'Comida'.\n"
        f"3. SI ES OTRA COSA (paisajes, animales, personas u objetos ajenos): El campo 'tipo' debe ser 'Rechazo'.\n\n"
        f"Devolvé EXCLUSIVAMENTE un JSON con esta estructura exacta:\n"
        '{"tipo": "...", "alta": 0.0, "baja": 0.0, "pulsaciones": 0.0, "items": [{"alimento": "...", "peso": 0.0, "calorias": 0.0, "proteinas": 0.0, "grasas": 0.0, "carbohidratos": 0.0, "fibras": 0.0}]}'
    )

    imagen_data = {"mime_type": "image/jpeg", "data": base64.b64decode(base64_image)}
    if caption:
        prompt_usuario = f"El usuario proporcionó esta descripción o peso exacto: '{caption}'. Usa OBLIGATORIAMENTE estos datos para identificar los alimentos, ajustar tu análisis y distribuir el peso total. Realiza el desglose científico de la imagen."
    else:
        prompt_usuario = "Realiza el desglose científico de esta imagen según las directrices establecidas."

    configuracion_gen = {"response_mime_type": "application/json", "temperature": 0.0}
    secuencia_foto = [
        ("GEMINI", MODELO_FOTO),
        ("OPENROUTER", ROUTER_FOTO),
        ("GEMINI", MODELO_RESPALDO),
        ("OPENROUTER", ROUTER_RESPALDO),
    ]

    for prov, mod in secuencia_foto:
        try:
            if prov == "GEMINI":
                model = genai.GenerativeModel(mod, system_instruction=system_prompt)
                response = await asyncio.to_thread(model.generate_content, [prompt_usuario, imagen_data], generation_config=configuracion_gen, request_options={'timeout': 25})
                texto_limpio = response.text.replace("```json", "").replace("```", "").strip()
            else:
                texto_raw = await asyncio.to_thread(_llamar_openrouter_sync, mod, system_prompt, prompt_usuario, base64_image, None, True, 0.0)
                texto_limpio = texto_raw.replace("```json", "").replace("```", "").strip()
            return json.loads(texto_limpio)
        except Exception as e_mod:
            logger.warning(f"⚠️ Falla Foto ({prov} - {mod}): {e_mod}. Pasando al siguiente respaldo...")
            notificar_fallo_modelo_admin(prov, mod, "Foto Bot", str(e_mod))

    logger.error("❌ Fallaron todos los modelos de foto (GEMINI -> OPENROUTER -> GEMINI -> OPENROUTER)")
    return {"items": [], "tipo": "Error_IA"}

                
# =====================================================================================================================================
#                    FINAL                          FUNCIONES IA                                     FINAL
# =====================================================================================================================================

# ======================================================================================================================================
#                  INICIO               COMANDOS CONFIRMACION FUNCIONES BOTONES                    INICIO
# ======================================================================================================================================
#                  INICIO               INTERFAZ Y RENDER DE CONFIRMACIÓN                      INICIO
# ======================================================================================================================================

async def render_confirmation_screen(msg_or_query, context):
    # 1. Extracción segura del chat_id y user_id (Soporta Update, CallbackQuery y Message)
    chat_id = None
    user_id = None
    
    if hasattr(msg_or_query, 'effective_chat') and msg_or_query.effective_chat:
        chat_id = msg_or_query.effective_chat.id
    elif hasattr(msg_or_query, 'chat') and msg_or_query.chat:
        chat_id = msg_or_query.chat.id
    elif hasattr(msg_or_query, 'message') and msg_or_query.message and msg_or_query.message.chat:
        chat_id = msg_or_query.message.chat.id

    if hasattr(msg_or_query, 'effective_user') and msg_or_query.effective_user and not msg_or_query.effective_user.is_bot:
        user_id = msg_or_query.effective_user.id
    elif hasattr(msg_or_query, 'from_user') and msg_or_query.from_user and not msg_or_query.from_user.is_bot:
        user_id = msg_or_query.from_user.id
    elif hasattr(msg_or_query, 'message') and msg_or_query.message and msg_or_query.message.from_user and not msg_or_query.message.from_user.is_bot:
        user_id = msg_or_query.message.from_user.id
    else:
        user_id = chat_id # Fallback de emergencia

    if not chat_id:
        logger.error("No se pudo extraer chat_id en render_confirmation_screen")
        return

    lang = obtener_idioma_usuario(user_id) if 'obtener_idioma_usuario' in globals() else 'es'
    traducciones = obtener_traducciones_db(lang) or {}

    items = context.user_data.get('pending_items', [])
    fecha = context.user_data.get('pending_fecha', obtener_ahora_arg().strftime("%Y-%m-%d"))
    momento = context.user_data.get('pending_momento', 'Comida')
    
    # Traducción del momento para visualización
    momento_display = traducciones.get(f'06_bot_momento_{momento.lower()}', momento)

    # 2. Formato HTML puro (sin markdown que rompa la pantalla)
    if momento == 'Actividad':
        t_reg_act = traducciones.get('06_bot_reg_actividad', "📝 <b>Registro de Actividad:</b>")
        t_fecha = traducciones.get('06_bot_label_fecha', "📅 Fecha")
        txt = f"{t_reg_act}\n{t_fecha}: <code>{fecha}</code>\n\n"
    else:
        t_conf_ing = traducciones.get('06_bot_conf_ingesta', "📝 <b>Confirmación de Ingesta:</b>")
        t_fecha = traducciones.get('06_bot_label_fecha', "📅 Fecha")
        t_momento = traducciones.get('06_bot_label_momento', "Momento")
        txt = f"{t_conf_ing}\n{t_fecha}: <code>{fecha}</code> | {t_momento}: <code>{momento_display}</code>\n\n"

    for idx, item in enumerate(items, start=1):
        peso_total = item.get('peso', 0)
        cal_total = item.get('calorias', 0)
        prot_total = item.get('proteinas', 0)
        grasas_total = item.get('grasas', 0)
        fibras_total = item.get('fibras', 0)
        
        alimento_str = item.get('alimento_display') or item.get('alimento', item.get('nombre', ''))
        alimento_limpio = html.escape(alimento_str.replace('§', '').strip())

        if momento == 'Actividad':
            txt += f"<b>{idx}. {alimento_limpio}</b>: <code>{cal_total:.1f} kcal</code>\n"
        else:
            t_calorias = traducciones.get('06_bot_macro_calorias', "Calorías")
            t_proteinas = traducciones.get('06_bot_macro_proteinas', "Proteínas")
            t_grasas = traducciones.get('06_bot_macro_grasas', "Grasas tot.")
            t_fibras = traducciones.get('06_bot_macro_fibras', "Fibras")

            txt += f"<b>{idx}. {alimento_limpio}</b> ({peso_total:.1f}g):\n"
            txt += f"   • {t_calorias}: <code>{cal_total:.1f} kcal</code>\n"
            txt += f"   • {t_proteinas}: <code>{prot_total:.1f} g</code>\n"
            txt += f"   • {t_grasas}: <code>{grasas_total:.1f} g</code>\n"
            txt += f"   • {t_fibras}: <code>{fibras_total:.1f} g</code>\n\n"

    keyboard = []
    
    if momento != 'Actividad':
        momentos_config = [
            ("Desayuno", traducciones.get("06_bot_btn_desayuno", "🌅 08-11")),
            ("Almuerzo", traducciones.get("06_bot_btn_almuerzo", "☀️ 11-16")),
            ("Merienda", traducciones.get("06_bot_btn_merienda", "☕ 16-20")),
            ("Cena", traducciones.get("06_bot_btn_cena", "🌙 20-00"))
        ]
        m_buttons = []
        for nombre_momento, etiqueta_visual in momentos_config:
            estado = "✅" if nombre_momento.lower() == momento.lower() else "⏰"
            m_buttons.append(InlineKeyboardButton(f"{etiqueta_visual} {estado}", callback_data=f"set_m_{nombre_momento}"))
        keyboard.append(m_buttons)

    for idx, item in enumerate(items, start=1):
        nombre_corto = item.get('alimento', item.get('nombre', ''))[:10]
        
        # Armamos la fila base con el nombre del ítem
        fila_botones = [InlineKeyboardButton(f"#{idx} {nombre_corto}", callback_data=f"noop_{idx}")]
        
        # Solo agregamos el botón de editar (📝) si la fuente NO es manual
        if item.get('fuente') != 'Manual':
            fila_botones.append(InlineKeyboardButton("📝", callback_data=f"edit_item_{idx}"))
            
        # El botón de eliminar (❌) siempre va
        fila_botones.append(InlineKeyboardButton("❌", callback_data=f"del_item_{idx}"))
        
        keyboard.append(fila_botones)

    ahora_arg = obtener_ahora_arg() if 'obtener_ahora_arg' in globals() else datetime.now()
    hoy_str = ahora_arg.strftime("%Y-%m-%d")
    ayer_str = (ahora_arg - timedelta(days=1)).strftime("%Y-%m-%d")
    
    hoy_label = ahora_arg.strftime("%d/%m")
    ayer_label = (ahora_arg - timedelta(days=1)).strftime("%d/%m")
    
    mark_hoy = "✅ " if fecha == hoy_str else ""
    mark_ayer = "✅ " if fecha == ayer_str else ""
    mark_otro = "✅ " if fecha not in [hoy_str, ayer_str] else ""

    keyboard.append([
        InlineKeyboardButton(f"{mark_hoy}🗓️ {hoy_label}", callback_data="set_d_hoy"),
        InlineKeyboardButton(f"{mark_ayer}🗓️ {ayer_label}", callback_data="set_d_ayer"),
        InlineKeyboardButton(f"{mark_otro}📅✏️", callback_data="set_d_otro")
    ])

    keyboard.append([
        InlineKeyboardButton("🗑️", callback_data="cancel_entry"),
        InlineKeyboardButton("💾", callback_data="confirm_save")
    ])

    markup = InlineKeyboardMarkup(keyboard)

    # 3. Despliegue seguro distinguiendo CallbackQuery real de Update/Message
    is_callback = hasattr(msg_or_query, 'edit_message_text')

    if is_callback:
        try:
            await msg_or_query.edit_message_text(txt, reply_markup=markup, parse_mode="HTML")
            if hasattr(msg_or_query, 'message') and msg_or_query.message:
                context.user_data['last_menu_msg_id'] = msg_or_query.message.message_id
            return
        except Exception:
            pass

    if hasattr(msg_or_query, 'edit_text'):
        try:
            await msg_or_query.edit_text(txt, reply_markup=markup, parse_mode="HTML")
            context.user_data['last_menu_msg_id'] = msg_or_query.message_id
            return
        except Exception as e:
            logger.error(f"Fallo edit_text en render_confirmation_screen: {e}")

    if chat_id:
        msg_id = context.user_data.get('last_menu_msg_id')
        if msg_id:
            try:
                await context.bot.edit_message_text(
                    chat_id=chat_id, message_id=msg_id, text=txt, reply_markup=markup, parse_mode="HTML"
                )
                return
            except Exception:
                pass

        try:
            nuevo_msg = await context.bot.send_message(chat_id=chat_id, text=txt, reply_markup=markup, parse_mode="HTML")
            context.user_data['last_menu_msg_id'] = nuevo_msg.message_id
        except Exception as e:
            logger.error(f"Fallo send_message en render_confirmation_screen: {e}")
            
            
async def procesar_y_mostrar_confirmacion(data_json, msg_obj, context):
    items = data_json.get("items", [])
    tipo = str(data_json.get("tipo", "Comida")).strip().capitalize()
    total_calorias = sum(float(item.get("calorias", 0)) for item in items)
    
    user_id = msg_obj.chat_id if hasattr(msg_obj, 'chat_id') else (msg_obj.chat.id if hasattr(msg_obj, 'chat') else None)
    lang = await asyncio.to_thread(obtener_idioma_usuario, user_id) if user_id and 'obtener_idioma_usuario' in globals() else 'es'
    traducciones = obtener_traducciones_db(lang) if 'obtener_traducciones_db' in globals() else {}

    if not items or (total_calorias == 0 and tipo != "Actividad"):
        txt_err = traducciones.get("06_bot_error_ia_vacio", "⚠️ No pude identificar alimentos o calorías válidas en tu texto. Por favor, sé más específico (ej: 'Comí 200g de pollo').")
        try: 
            await msg_obj.edit_text(txt_err)
        except Exception: 
            pass
        return
        
    magnitud_calorica = abs(total_calorias)
    limite_exceso = 1000 if tipo == "Actividad" else 2200

    if magnitud_calorica > limite_exceso:
        if tipo == "Actividad":
            tpl_exc = traducciones.get(
                "06_bot_act_limite_superado",
                "⚠️ **Límite de actividad superado**\n\n"
                "El gasto energético ingresado (`{magnitud_calorica} kcal`) supera el límite máximo permitido por registro (1.000 kcal).\n\n"
                "Si realizaste un entrenamiento muy extenso, podés dividirlo en dos registros separados (ej: turno mañana y turno tarde)."
            )
        else:
            tpl_exc = traducciones.get(
                "06_bot_comida_limite_superado",
                "⚠️ **Cantidad excesiva detectada**\n\n"
                "El registro ingresado (`{magnitud_calorica} kcal`) supera el límite razonable para una sola ingesta.\n\n"
                "Por favor, ingresá las porciones individuales reales de tu plato."
            )

        tpl_exc = re.sub(r'\{magnitud_calorica(?::[^}]*)?\}', f"{magnitud_calorica:.0f}", str(tpl_exc)).replace('\\n', '\n')
        try:
            await msg_obj.edit_text(tpl_exc, parse_mode="Markdown")
        except Exception:
            await msg_obj.edit_text(tpl_exc.replace('*', '').replace('_', '').replace('`', ''))
        return

    fecha_auto, momento_auto = obtener_momento_y_fecha_auto()
    momento_informado = data_json.get("momento")
    momento = str(momento_informado).strip().capitalize() if momento_informado else momento_auto

    dia_informado = data_json.get("dia") or data_json.get("fecha")
    if dia_informado:
        dia_str = str(dia_informado).strip().lower()
        if dia_str == "hoy":
            fecha = obtener_ahora_arg().strftime("%Y-%m-%d")
        elif dia_str == "ayer":
            fecha = (obtener_ahora_arg() - timedelta(days=1)).strftime("%Y-%m-%d")
        else:
            fecha_parseada = parsear_fecha_flexible(dia_str)
            fecha = fecha_parseada if fecha_parseada else fecha_auto
    else:
        fecha = fecha_auto

    # --- FILTRO TOPE DIARIO DE 6000 KCAL CON CONSULTA SQL SUM DIRECTA ---
    if tipo != "Actividad" and user_id:
        def _sumar_calorias_dia_sql(uid, fec_str):
            conn, cur = _asegurar_tabla_y_conectar(f"User_{uid}", tipo_tabla="comida")
            try:
                cur.execute(
                    f'SELECT "Calorías (kcal)" FROM "User_{uid}" WHERE TRIM("Fecha") = %s',
                    (str(fec_str).strip(),)
                )
                return sum(v for (raw,) in cur.fetchall() if (v := parse_raw_val(raw)) > 0)
            finally:
                cur.close()
                conn.close()

        try:
            calorias_acumuladas = await asyncio.to_thread(_sumar_calorias_dia_sql, user_id, fecha)
            if (calorias_acumuladas + magnitud_calorica) > 6000:
                await asyncio.to_thread(notificar_abuso_admin, user_id, f"Superó tope 6.000 kcal ({magnitud_calorica:.0f} kcal a {calorias_acumuladas:.0f} kcal)")
                tpl_spam = traducciones.get(
                    "06_bot_limite_diario_spam",
                    "⛔ **Límite calórico diario excedido**\n\n"
                    "Ya llevás registradas `{calorias_acumuladas} kcal` consumidas para la fecha `{fecha}`. "
                    "Sumar este nuevo registro supera el límite de seguridad establecido de 6.000 kcal diarias.\n\n"
                    "Por favor, revisá tus ingresos previos con `/diario` o ajustá las cantidades."
                )
                tpl_spam = re.sub(r'\{calorias_acumuladas(?::[^}]*)?\}', f"{calorias_acumuladas:.0f}", str(tpl_spam))
                tpl_spam = re.sub(r'\{fecha(?::[^}]*)?\}', str(fecha), tpl_spam).replace('\\n', '\n')
                try:
                    await msg_obj.edit_text(tpl_spam, parse_mode="Markdown")
                except Exception:
                    await msg_obj.edit_text(tpl_spam.replace('*', '').replace('_', '').replace('`', ''))
                return
        except Exception as e:
            logger.error(f"Error al verificar tope diario anti-spam para {user_id}: {e}")

    if tipo == "Actividad":
        momento = "Actividad"
        for item in items:
            item["peso"] = 0
            if item.get("calorias", 0) > 0:
                item["calorias"] = -abs(item["calorias"])

    context.user_data['pending_items'] = items
    context.user_data['pending_fecha'] = fecha
    context.user_data['pending_momento'] = momento

    await render_confirmation_screen(msg_obj, context)

    
    
#               MANEJADORES INDEPENDIENTES Y EXCLUSIVOS PARA CADA GRUPO DE BOTONES (CERO COMPARTIDOS)
# ======================================================================================================================================

async def callback_handler_presion_foto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    user_id = query.from_user.id
    lang = obtener_idioma_usuario(user_id) or 'es'
    traducciones = obtener_traducciones_db(lang) or {}

    if data == "presion_guardar_directo":
        datos_presion = context.user_data.pop('pending_presion_foto', None)
        context.user_data.pop('awaiting_presion_nota', None)
        
        if datos_presion:
            alta = float(datos_presion.get("alta", 0))
            baja = float(datos_presion.get("baja", 0))
            pulsaciones = float(datos_presion.get("pulsaciones", 0))
            
            await asyncio.to_thread(guardar_presion_db, user_id, alta, baja, pulsaciones, nota="")
            
            lbl_pul = traducciones.get("06_bot_presi_lbl_pulsaciones", "Pulsaciones")
            pul_txt = f" | {lbl_pul}: `{pulsaciones:.0f} lpm`" if pulsaciones > 0 else ""
            
            msg_base = traducciones.get(
                "06_bot_presion_exito", 
                "✅ **¡Presión arterial registrada con éxito!**\n\n• Presión Alta: `{alta} mmHg`\n• Presión Baja: `{baja} mmHg`{pul_txt}"
            ).replace('\\n', '\n').replace("{alta:.0f}", "{alta}").replace("{baja:.0f}", "{baja}")
            
            txt_exito = msg_base.format(alta=f"{alta:.0f}", baja=f"{baja:.0f}", pul_txt=pul_txt)
            await query.edit_message_text(txt_exito, parse_mode="Markdown")
        else:
            txt_expirada = traducciones.get("06_bot_presion_expirada", "⚠️ Los datos temporales de la presión expiraron.")
            await query.edit_message_text(txt_expirada)

    elif data == "presion_pedir_nota":
        context.user_data['awaiting_presion_nota'] = True
        txt_pedir_nota = traducciones.get("06_bot_pedir_nota_presion", "✏️ Por favor, escribí la nota o detalle para este registro de presión (o escribí `/x` para anular):").replace('\\n', '\n')
        await query.message.reply_text(txt_pedir_nota, parse_mode="Markdown")
        try:
            await query.message.delete()
        except Exception:
            pass

    elif data == "cancelar_presion_foto":
        context.user_data.pop('pending_presion_foto', None)
        context.user_data.pop('awaiting_presion_nota', None)
        txt_canc = traducciones.get("06_bot_presion_cancelada", "❌ Registro de presión cancelado.")
        await query.edit_message_text(txt_canc)
                
        
#              INICIO                      FUNCIONES MANEJADORES MODULARIZADOS (NUEVOS)                   INICIO
# =====================================================================================================================================

async def _sub_manejar_texto_actividad(update, context, raw_text, chat_id):
    context.user_data.pop('awaiting_activity_text', None)
    try: await update.message.delete()
    except: pass
    
    user_id = update.effective_user.id
    lang = obtener_idioma_usuario(user_id) or 'es'
    traducciones = obtener_traducciones_db(lang) or {}
    
    txt_analizando = traducciones.get("06_bot_analizando_actividad_ia", "🤖 Analizando actividad con IA...")
    msg_analizando = await update.message.reply_text(txt_analizando)
    
    try:
        data = await analizar_con_ia(f"Calcula el gasto calórico de esta actividad física: {raw_text}", user_id)
        if str(data.get("tipo", "")).upper() != "ACTIVIDAD":
            data["tipo"] = "Actividad"
        await procesar_y_mostrar_confirmacion(data, msg_analizando, context)
    except Exception as e:
        txt_err = traducciones.get("06_bot_err_procesar_actividad", "❌ Error al procesar actividad: {e}").format(e=e)
        await msg_analizando.edit_text(txt_err)
              
async def _sub_manejar_fecha_personalizada_ingesta(update, context, raw_text, chat_id):
    user_id = update.effective_user.id
    lang = obtener_idioma_usuario(user_id) or 'es'
    traducciones = obtener_traducciones_db(lang) or {}

    fecha_parseada = parsear_fecha_flexible(raw_text)
    msg_solic = context.user_data.pop('msg_solicitud_fecha_id', None)
    if msg_solic:
        try: await context.bot.delete_message(chat_id=chat_id, message_id=msg_solic)
        except Exception: pass
    try: await update.message.delete()
    except Exception: pass

    if fecha_parseada:
        context.user_data.update({'pending_fecha': fecha_parseada, 'awaiting_custom_date': False})
        await render_confirmation_screen(update, context)
    else:
        txt_err_fec = traducciones.get('06_bot_error_fecha_inv', "⚠️ Formato de fecha inválido. Ingrese nuevamente (Ej: `2026-08-15` o `15/08`):")
        msg_err = await update.message.reply_text(txt_err_fec, parse_mode="Markdown")
        context.user_data['msg_solicitud_fecha_id'] = msg_err.message_id
        
async def _sub_manejar_edicion_item(update, context, raw_text, chat_id, desde_audio=False):
    item_index = context.user_data.get('editing_item_idx')
    items = context.user_data.get('pending_items', [])
    momento_actual = context.user_data.get('pending_momento', 'Comida')

    if not items or item_index is None or item_index < 0 or item_index >= len(items):
        context.user_data.pop('awaiting_edit_item_val', None)
        context.user_data.pop('editing_item_idx', None)
        return

    item_actual = items[item_index]
    es_plantilla = item_actual.get('es_plantilla', False)
    es_codigo_barras = item_actual.get('fuente') == "Open Food Facts"

    # Borramos el mensaje anterior de solicitud/error si existía
    msg_prev = context.user_data.pop('msg_solicitud_edit_id', None)
    if msg_prev:
        try: await context.bot.delete_message(chat_id=chat_id, message_id=msg_prev)
        except Exception: pass
    try: await update.message.delete()
    except Exception: pass

    es_solo_numero = False
    nuevo_valor = 0.0
    texto_limpio = re.sub(r'(?i)\s*(g|gr|gramos|ml|cc|kcal|cal)$', '', raw_text).strip()
    try:
        nuevo_valor = float(texto_limpio.replace(',', '.'))
        es_solo_numero = True
    except ValueError:
        pass

    user_id = update.effective_user.id
    lang = obtener_idioma_usuario(user_id) or 'es'
    traducciones = obtener_traducciones_db(lang) or {}
    def_comida_text = traducciones.get('06_bot_def_comida', 'Comida')

    async def _pedir_reingreso(texto_error):
        m_err = await context.bot.send_message(chat_id=chat_id, text=texto_error, parse_mode="Markdown")
        context.user_data['msg_solicitud_edit_id'] = m_err.message_id

    # --- 1. ACTIVIDAD FÍSICA (Solo número entre 100 y 1000 kcal) ---
    if momento_actual == 'Actividad':
        if not es_solo_numero:
            await _pedir_reingreso(traducciones.get(
                "06_bot_edit_act_invalido",
                "⚠️ **Valor inválido:** Ingresaste texto, pero para editar una actividad solo se acepta un **número de calorías** (entre `100` y `1000`).\n\n"
                "👉 Por favor, reingresá el valor (ej: `250`) o escribí `/x` para cancelar."
            ).replace("\\n", "\n"))
            return
        if not (100 <= nuevo_valor <= 1000):
            await _pedir_reingreso(traducciones.get(
                "06_bot_edit_act_rango",
                "⚠️ **Valor fuera de rango (`{valor} kcal`):** Las calorías de una actividad deben estar entre `100` y `1000 kcal`.\n\n"
                "👉 Por favor, reingresá un valor válido (ej: `250`) o escribí `/x` para cancelar."
            ).replace("\\n", "\n").format(valor=f"{nuevo_valor:.0f}"))
            return

        item_actual['calorias'] = -abs(nuevo_valor)
        item_actual['peso'] = 0
        item_actual['proteinas'] = 0
        item_actual['grasas'] = 0
        item_actual['carbohidratos'] = 0
        item_actual['fibras'] = 0

        context.user_data['pending_items'][item_index] = item_actual
        context.user_data.pop('awaiting_edit_item_val', None)
        context.user_data.pop('editing_item_idx', None)
        await render_confirmation_screen(update, context)
        return

    # --- 2. COMIDA PRECARGADA / PLANTILLA (Solo número de unidades > 0 y <= 2200 kcal) ---
    if es_plantilla:
        if not es_solo_numero or nuevo_valor <= 0:
            await _pedir_reingreso(traducciones.get(
                "06_bot_edit_plantilla_invalido",
                "⚠️ **Cantidad inválida:** Para una comida precargada debés ingresar un **número mayor a 0** indicando las unidades/porciones (ej: `1.5` o `2`).\n\n"
                "👉 Por favor, reingresá la cantidad o escribí `/x` para cancelar."
            ).replace("\\n", "\n"))
            return
        cal_result = item_actual.get('cal_base', 0) * nuevo_valor
        if cal_result > 2200:
            await _pedir_reingreso(traducciones.get(
                "06_bot_edit_plantilla_exceso",
                "⚠️ **Cantidad excesiva (`{calorias} kcal`):** El tope máximo permitido por ingesta es de `2.200 kcal`.\n\n"
                "👉 Por favor, reingresá una cantidad menor de unidades o escribí `/x` para cancelar."
            ).replace("\\n", "\n").format(calorias=f"{cal_result:.0f}"))
            return

        desc_base = item_actual.get('desc_base', def_comida_text)
        mult_str = f"{int(nuevo_valor)}" if nuevo_valor.is_integer() else f"{nuevo_valor}"
        descripcion_final = f"{desc_base} x {mult_str}"

        item_actual['alimento'] = descripcion_final
        item_actual['alimento_display'] = descripcion_final
        item_actual['peso'] = item_actual.get('peso_base', 0) * nuevo_valor
        item_actual['calorias'] = cal_result
        item_actual['proteinas'] = item_actual.get('prot_base', 0) * nuevo_valor
        item_actual['grasas'] = item_actual.get('gras_base', 0) * nuevo_valor
        item_actual['carbohidratos'] = item_actual.get('carb_base', 0) * nuevo_valor
        item_actual['fibras'] = item_actual.get('fibr_base', 0) * nuevo_valor

        context.user_data['pending_items'][item_index] = item_actual
        context.user_data.pop('awaiting_edit_item_val', None)
        context.user_data.pop('editing_item_idx', None)
        await render_confirmation_screen(update, context)
        return

    # --- 3. CÓDIGO DE BARRAS (Solo peso en gramos > 0 y <= 2200 kcal) ---
    if es_codigo_barras:
        if not es_solo_numero or nuevo_valor <= 0:
            await _pedir_reingreso(traducciones.get(
                "06_bot_edit_barra_invalido",
                "⚠️ **Peso inválido:** Para un producto de código de barras debés ingresar un **número mayor a 0** con el peso en gramos (ej: `150`).\n\n"
                "👉 Por favor, reingresá el peso en gramos o escribí `/x` para cancelar."
            ).replace("\\n", "\n"))
            return

    # --- 4. COMIDA NORMAL (Número de gramos o nueva descripción por IA) ---
    if es_solo_numero:
        if nuevo_valor <= 0:
            await _pedir_reingreso(traducciones.get(
                "06_bot_edit_peso_invalido",
                "⚠️ **Peso inválido:** El peso en gramos debe ser un número mayor a `0` (ej: `150`).\n\n"
                "👉 Por favor, reingresá el valor o escribí `/x` para cancelar."
            ).replace("\\n", "\n"))
            return

        peso_anterior = float(item_actual.get('peso', 1))
        if peso_anterior <= 0:
            peso_anterior = 1.0
        factor = nuevo_valor / peso_anterior
        cal_result = float(item_actual.get('calorias', 0)) * factor

        if cal_result > 2200:
            await _pedir_reingreso(traducciones.get(
                "06_bot_edit_peso_exceso",
                "⚠️ **Cantidad excesiva (`{calorias} kcal`):** Con `{peso} g` se supera el límite máximo permitido por ingesta (`2.200 kcal`).\n\n"
                "👉 Por favor, reingresá un peso menor en gramos o escribí `/x` para cancelar."
            ).replace("\\n", "\n").format(calorias=f"{cal_result:.0f}", peso=f"{nuevo_valor:.0f}"))
            return

        item_actual['peso'] = nuevo_valor
        item_actual['calorias'] = cal_result
        item_actual['proteinas'] = float(item_actual.get('proteinas', 0)) * factor
        item_actual['grasas'] = float(item_actual.get('grasas', 0)) * factor
        item_actual['carbohidratos'] = float(item_actual.get('carbohidratos', 0)) * factor
        item_actual['fibras'] = float(item_actual.get('fibras', 0)) * factor

        context.user_data['pending_items'][item_index] = item_actual
        context.user_data.pop('awaiting_edit_item_val', None)
        context.user_data.pop('editing_item_idx', None)
        await render_confirmation_screen(update, context)
    else:
        txt_reanalizando = traducciones.get("06_bot_reanalizando_desc_ia", "🤖 Re-analizando descripción con IA...")
        msg_analizando = await context.bot.send_message(chat_id=chat_id, text=txt_reanalizando)
        try:
            data = await analizar_con_ia(raw_text, user_id, msg_obj=msg_analizando, contar_limite=not desde_audio)
            tipo_res = str(data.get("tipo", "")).strip().upper()
            nuevos_items = data.get("items", [])

            if tipo_res == "LIMITE":
                context.user_data.pop('awaiting_edit_item_val', None)
                context.user_data.pop('editing_item_idx', None)
                return

            if tipo_res in ("RECHAZO", "ERROR_IA") or not nuevos_items:
                try: await msg_analizando.delete()
                except Exception: pass
                await _pedir_reingreso(traducciones.get(
                    "06_bot_edit_ia_no_interp",
                    "⚠️ **No se pudo interpretar el alimento ingresado:** Asegurate de escribir un alimento válido o un peso en gramos (ej: `150` o `200g de pollo a la plancha`).\n\n"
                    "👉 Reingresá el dato o escribí `/x` para cancelar."
                ).replace("\\n", "\n"))
                return

            nuevo_item = nuevos_items[0]
            cal_nueva = float(nuevo_item.get('calorias', 0))
            if cal_nueva > 2200:
                try: await msg_analizando.delete()
                except Exception: pass
                await _pedir_reingreso(traducciones.get(
                    "06_bot_edit_ia_exceso",
                    "⚠️ **Cantidad excesiva (`{calorias} kcal`):** El alimento ingresado supera el límite de `2.200 kcal` por ingesta.\n\n"
                    "👉 Reingresá una porción más pequeña o escribí `/x` para cancelar."
                ).replace("\\n", "\n").format(calorias=f"{cal_nueva:.0f}"))
                return

            item_actual['alimento'] = nuevo_item.get('alimento', raw_text)
            item_actual['alimento_display'] = nuevo_item.get('alimento', raw_text)
            item_actual['peso'] = float(nuevo_item.get('peso', 0))
            item_actual['calorias'] = cal_nueva
            item_actual['proteinas'] = float(nuevo_item.get('proteinas', 0))
            item_actual['grasas'] = float(nuevo_item.get('grasas', 0))
            item_actual['carbohidratos'] = float(nuevo_item.get('carbohidratos', 0))
            item_actual['fibras'] = float(nuevo_item.get('fibras', 0))
            context.user_data['pending_items'][item_index] = item_actual

            context.user_data.pop('awaiting_edit_item_val', None)
            context.user_data.pop('editing_item_idx', None)
            try: await msg_analizando.delete()
            except Exception: pass
            await render_confirmation_screen(update, context)

        except Exception as e:
            txt_err = traducciones.get("06_bot_err_reanalizar", "❌ Error al re-analizar: {e}").format(e=e)
            await msg_analizando.edit_text(txt_err)
            context.user_data.pop('awaiting_edit_item_val', None)
            context.user_data.pop('editing_item_idx', None)

async def _sub_manejar_plantilla_comida(update: Update, context: ContextTypes.DEFAULT_TYPE, raw_text, user_id):
    lang = obtener_idioma_usuario(user_id) or 'es'
    traducciones = obtener_traducciones_db(lang) or {}

    contenido = raw_text[1:].strip()
    # Separamos solo en la primera coma o espacio para tolerar decimales con coma (ej: *PIZZA, 1,5)
    partes = [p.strip() for p in contenido.split(',', 1)]
    nombre_plantilla = partes[0].upper()
    try:
        mult = float(partes[1].replace(',', '.')) if len(partes) > 1 and partes[1] else 1.0
    except ValueError:
        mult = 1.0

    plantillas = await asyncio.to_thread(obtener_comidas_usuario, user_id)
    plantilla = next((p for p in plantillas if str(p.get('Nombre', '')).strip().upper() == nombre_plantilla), None)

    if plantilla:
        p_b, c_b, pr_b, g_b, cb_b, f_b = plantilla.get('Peso', 0), plantilla.get('Calorias', 0), plantilla.get('Proteinas', 0), plantilla.get('Grasas', 0), plantilla.get('Carbohidratos', 0), plantilla.get('Fibras', 0)
        
        def_comida_text = traducciones.get('06_bot_def_comida', 'Comida')
        desc_limpia = (plantilla.get('Descripcion') or plantilla.get('Nombre', def_comida_text)).replace('§', '').strip()
        mult_str = f"{int(mult)}" if mult.is_integer() else f"{mult}"
        
        descripcion_final = f"{desc_limpia} x {mult_str}"
        
        item_gen = {
            "alimento": descripcion_final, 
            "alimento_display": descripcion_final,
            "peso": p_b * mult, 
            "calorias": c_b * mult, 
            "proteinas": pr_b * mult,
            "grasas": g_b * mult, 
            "carbohidratos": cb_b * mult, 
            "fibras": f_b * mult,
            # Etiquetas internas ocultas para edición:
            "es_plantilla": True,
            "desc_base": desc_limpia,
            "peso_base": p_b,
            "cal_base": c_b,
            "prot_base": pr_b,
            "gras_base": g_b,
            "carb_base": cb_b,
            "fibr_base": f_b
        }
        
        txt_proc = traducciones.get('06_bot_proc_comida', "⏳ Procesando comida predeterminada...")
        msg = await update.message.reply_text(txt_proc)
        await procesar_y_mostrar_confirmacion({"items": [item_gen], "tipo": "Comida"}, msg, context)
    else:
        mensaje_base = traducciones.get('06_bot_error_comida_no_enc')
        if not mensaje_base or not str(mensaje_base).strip():
            mensaje_base = "❌ No se encontró la comida `*{nombre}` en tu planilla `Comidas_{user_id}`."
            
        try:
            txt_err_noenc = mensaje_base.format(nombre=nombre_plantilla, user_id=user_id)
        except Exception:
            txt_err_noenc = f"❌ No se encontró la comida `*{nombre_plantilla}` en tu planilla `Comidas_{user_id}`."
            
        await update.message.reply_text(txt_err_noenc, parse_mode="Markdown")
        
def parsear_fecha_flexible(raw_text):
    txt = str(raw_text).replace('/', '-').replace('.', '-').strip()
    partes = txt.split('-')
    try:
        ahora = obtener_ahora_arg()
        if len(partes) == 3:
            if len(partes[0]) == 4: return f"{int(partes[0]):04d}-{int(partes[1]):02d}-{int(partes[2]):02d}"
            return f"{int(partes[2]):04d}-{int(partes[1]):02d}-{int(partes[0]):02d}"
        elif len(partes) == 2:
            return f"{ahora.year:04d}-{int(partes[1]):02d}-{int(partes[0]):02d}"
        elif len(partes) == 1 and partes[0].isdigit():
            return f"{ahora.year:04d}-{ahora.month:02d}-{int(partes[0]):02d}"
    except Exception: pass
    return None
    
async def _sub_manejar_voz_actividad(update, context, transcription, msg):
    user_id = update.effective_user.id
    lang = obtener_idioma_usuario(user_id) or 'es'
    traducciones = obtener_traducciones_db(lang) or {}

    context.user_data['awaiting_activity_voice'] = False
    perfil_biometrico = obtener_perfil_usuario(user_id)
    
    prompt_ia = f"El usuario realizó una actividad física descrita por voz. Transcripción: '{transcription}'. Calcula las calorías gastadas utilizando estrictamente su perfil biométrico: {perfil_biometrico}. Devolvé un JSON con los campos 'alimento' y 'calorias'."
    
    try:
        resultado_ia = await analizar_con_ia(prompt_ia, user_id, contar_limite=False)
    except Exception as e:
        txt_err = traducciones.get("06_bot_err_procesar_act_fisica", "❌ Error al procesar la actividad física: {e}").format(e=e)
        await msg.edit_text(txt_err)
        return

    items_ia = resultado_ia.get('items', [])
    kcal_estimadas = float(items_ia[0].get('calorias', 0)) if items_ia else 0.0
    desc = str(items_ia[0].get('alimento', transcription)) if items_ia else transcription
    
    item_actividad = {"alimento": desc, "peso": 0, "calorias": -abs(kcal_estimadas), "proteinas": 0, "grasas": 0, "carbohidratos": 0, "fibras": 0}
    context.user_data.update({'pending_items': [item_actividad], 'pending_fecha': obtener_ahora_arg().strftime("%Y-%m-%d"), 'pending_momento': 'Actividad'})

    try: await msg.delete()
    except: pass

    txt_act_aud = traducciones.get('06_bot_act_audio', "📋 Actividad analizada por audio:")
    msg_menu = await update.message.reply_text(txt_act_aud)
    context.user_data['last_menu_msg_id'] = msg_menu.message_id
    await render_confirmation_screen(msg_menu, context)

#                INICIO                                      FUNCIONES BOTONES                        FINAL
# ======================================================================================================================================

@requiere_registro
async def callback_btn_momento(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data['last_menu_msg_id'] = query.message.message_id
    context.user_data['pending_momento'] = query.data.replace("set_m_", "")
    await render_confirmation_screen(query, context)
     
@requiere_registro
async def callback_btn_editar_item(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    user_id = query.from_user.id
    lang = obtener_idioma_usuario(user_id) or 'es'
    traducciones = obtener_traducciones_db(lang) or {}
    
    # Aseguramos que quede guardado el ID del mensaje del menú principal
    context.user_data['last_menu_msg_id'] = query.message.message_id

    idx = int(data.replace("edit_item_", "")) - 1
    context.user_data.update({'awaiting_edit_item_val': True, 'editing_item_idx': idx})
    
    momento_actual = context.user_data.get('pending_momento', 'Comida')
    items = context.user_data.get('pending_items', [])
    
    es_codigo_barras = (0 <= idx < len(items) and items[idx].get('fuente') == "Open Food Facts")
    es_plantilla = (0 <= idx < len(items) and items[idx].get('es_plantilla') == True)

    if momento_actual == 'Actividad':
        txt_ed_kcal = traducciones.get('06_bot_edit_calorias', "✏️ Ingresá el nuevo valor de calorías para la actividad (ej: `220`):")
        msg_prompt = await query.message.reply_text(txt_ed_kcal, parse_mode="Markdown")
    elif es_codigo_barras:
        txt_ed_peso = traducciones.get('06_bot_edit_peso_gr', "⚖️ Ingresá el **nuevo peso en gramos** para este producto (ej: `150`):")
        msg_prompt = await query.message.reply_text(txt_ed_peso, parse_mode="Markdown")
    elif es_plantilla:
        txt_ed_plantilla = traducciones.get('06_bot_edit_unidades', "✏️ Ingresá la **nueva cantidad de unidades** (ej: `2` o `1.5`):")
        msg_prompt = await query.message.reply_text(txt_ed_plantilla, parse_mode="Markdown")
    else:
        txt_ed_gen = traducciones.get('06_bot_edit_desc_peso', "✏️ Ingresá la nueva descripción y/o peso para este alimento:")
        msg_prompt = await query.message.reply_text(txt_ed_gen)

    # Guardamos el ID de este cartelito para poder borrarlo apenas el usuario responda
    context.user_data['msg_solicitud_edit_id'] = msg_prompt.message_id
    
@requiere_registro
async def callback_btn_anular_item(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    user_id = query.from_user.id
    lang = obtener_idioma_usuario(user_id) or 'es'
    traducciones = obtener_traducciones_db(lang) or {}
    context.user_data['last_menu_msg_id'] = query.message.message_id

    idx = int(data.replace("del_item_", "")) - 1
    items = context.user_data.get('pending_items', [])
    if 0 <= idx < len(items):
        items.pop(idx)
    
    if not items:
        txt_all_del = traducciones.get('06_bot_all_del', "❌ Todos los ítems fueron eliminados.")
        await query.edit_message_text(txt_all_del)
        context.user_data.pop('last_menu_msg_id', None)
    else:
        await render_confirmation_screen(query, context)

@requiere_registro
async def callback_btn_cancelar_registro(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    lang = obtener_idioma_usuario(user_id) or 'es'
    traducciones = obtener_traducciones_db(lang) or {}

    context.user_data.pop('pending_items', None)
    context.user_data.pop('last_menu_msg_id', None)
    txt_canc = traducciones.get('06_bot_reg_canc', "🗑️ Registro cancelado.")
    await query.edit_message_text(txt_canc)

@requiere_registro
async def callback_btn_guardar_registro(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    lang = obtener_idioma_usuario(user_id) or 'es'
    traducciones = obtener_traducciones_db(lang) or {}
    
    items = context.user_data.get('pending_items', [])
    fecha = context.user_data.get('pending_fecha')
    momento = context.user_data.get('pending_momento')
    
    momento_display = traducciones.get(f'06_bot_momento_{momento.lower()}', momento) if momento else ""

    if items and fecha and momento:
        tipo_registro = "Actividad" if momento == "Actividad" else "Comida"
        await asyncio.to_thread(guardar_ingesta_db, user_id, items, fecha, momento, tipo=tipo_registro)

        # Limpiamos los datos pendientes inmediatamente después de guardar
        context.user_data.pop('pending_items', None)
        context.user_data.pop('last_menu_msg_id', None)

        if momento == "Actividad":
            plantilla = traducciones.get('06_bot_save_act_exito', "✅ **¡Actividad guardada exitosamente!**\n📅 `{fecha}`")
            try:
                txt_conf = plantilla.format(fecha=fecha).replace('\\n', '\n')
            except Exception:
                txt_conf = f"✅ **¡Actividad guardada exitosamente!**\n📅 `{fecha}`"
        else:
            plantilla = traducciones.get('06_bot_save_meal_exito', "✅ **¡Ingesta guardada exitosamente!**\n📅 `{fecha}` | `{momento_display}`")
            try:
                txt_conf = plantilla.format(fecha=fecha, momento_display=momento_display, momento=momento_display).replace('\\n', '\n')
            except Exception:
                txt_conf = f"✅ **¡Ingesta guardada exitosamente!**\n📅 `{fecha}` | `{momento_display}`"

        try:
            # Al editar el texto sin pasar reply_markup, borra los botones y muestra el aviso
            await query.edit_message_text(txt_conf, parse_mode="Markdown")
        except Exception:
            # Respaldo en texto plano por si algún símbolo rompe el Markdown
            await query.edit_message_text(txt_conf.replace('*', '').replace('`', ''))
    else:
        txt_nodat = traducciones.get('06_bot_no_data', "❌ No se encontraron datos para guardar.")
        await query.edit_message_text(txt_nodat)


# ======================================================================================================================================
#                    FINAL                 COMANDOS CONFIRMACION FUNCIONES BOTONES                     FINAL
# ======================================================================================================================================


