
import os
import io
import re
import pandas as pd
import logging
from telegram import Update, LabeledPrice
from telegram.ext import ContextTypes

# Importamos las herramientas de tu archivo central (bot8a.py)
from bot8a import _obtener_conexion_db, _asegurar_tabla_y_conectar, es_administrador, limpiar_cache_traducciones

logger = logging.getLogger(__name__)
_ESTADO_TEXT_VERIFICADO = False

# =============================================================================================================================================
#              INICIO                              FUNCIONES ADMINISTRADOR                           INICIO
# =============================================================================================================================================


# ---------------------------------------------------------------------------------------------------------------------------------------------
# COMANDO DE TELEGRAM: /bloquear y /desbloquear (Suspende o rehabilita permanentemente a un usuario abusivo)
# CÓMO SE USA EN TELEGRAM: /bloquear 123456789   o   /desbloquear 123456789
# ---------------------------------------------------------------------------------------------------------------------------------------------
async def cmd_bloquear_usuario(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not es_administrador(user_id):
        return

    if not context.args:
        await update.message.reply_text("⚠️ Uso: `/bloquear <user_id>` o `/desbloquear <user_id>`", parse_mode="Markdown")
        return

    target_id = str(context.args[0]).strip()
    comando = update.message.text.split()[0].lower()
    nuevo_estado = "0" if "desbloquear" in comando else "suspendido"

    global _ESTADO_TEXT_VERIFICADO
    conn, cur = None, None
    try:
        uid_c = target_id.split('.')[0].strip()
        conn, cur = _asegurar_tabla_y_conectar("Usuarios", tipo_tabla="usuarios")
        if not _ESTADO_TEXT_VERIFICADO:
            cur.execute('ALTER TABLE "Usuarios" ALTER COLUMN "Estado" TYPE TEXT;')
            _ESTADO_TEXT_VERIFICADO = True
        cur.execute('UPDATE "Usuarios" SET "Estado" = %s WHERE TRIM(SPLIT_PART("User ID", \'.\', 1)) = %s OR "User ID" = %s', (nuevo_estado, uid_c, f"{uid_c}.0"))
        afectados = cur.rowcount
        conn.commit()
        limpiar_cache_traducciones()

        if afectados > 0:
            accion = "rehabilitado (Estado = 0)" if nuevo_estado == "0" else "SUSPENDIDO permanentemente"
            await update.message.reply_text(f"✅ El usuario `{target_id}` fue **{accion}**.", parse_mode="Markdown")
        else:
            await update.message.reply_text(f"⚠️ No se encontró ningún usuario con el ID `{target_id}` en la tabla Usuarios.", parse_mode="Markdown")
    except Exception as e:
        if conn:
            try: conn.rollback()
            except Exception: pass
        await update.message.reply_text(f"❌ Error al cambiar estado del usuario: `{e}`", parse_mode="Markdown")
    finally:
        if cur:
            try: cur.close()
            except Exception: pass
        if conn:
            try: conn.close()
            except Exception: pass
        

# ---------------------------------------------------------------------------------------------------------------------------------------------
# COMANDO DE TELEGRAM: /desarmar (PASO 1 para traducir el Excel afuera sin romper variables)
# CÓMO SE USA EN TELEGRAM: /desarmar
# ¿QUÉ HACE?:
#   1. Lee el archivo 'multi.xlsx' que está en el servidor (debe tener columnas 'variables' y 'ES').
#   2. Busca todo lo que esté entre llaves {variable} o corchetes [variable] o comandos /COMANDO y lo reemplaza por códigos (__VAR_0001__, etc. COM_0001, etc.)
#   3. Te envía por Telegram un Excel llamado 'multi_desarmado.xlsx' con 2 pestañas:
#      - Pestaña 'traduccion': Lista para que la subas a Google Drive/Sheets y traduzcas con fórmulas GOOGLETRANSLATE.
#      - Pestaña 'diccionario_vars': Guarda qué significaba cada código __VAR_XXXX__ para poder rearmarlo después.
# ---------------------------------------------------------------------------------------------------------------------------------------------

async def cmd_desarmar_excel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if not es_administrador(user_id):
        return

    nombre_tabla = "multi"

    try:
        ruta_archivo = f"{nombre_tabla}.xlsx"
        if not os.path.exists(ruta_archivo):
            msg_no_enc = f"❌ No encuentro el archivo `{ruta_archivo}` en el servidor."
            await update.message.reply_text(msg_no_enc, parse_mode="Markdown")
            return

        df = pd.read_excel(ruta_archivo)
        df.columns = [str(c).strip() for c in df.columns]

        # Buscar nombres reales de columnas 'variables' y 'ES' sin importar mayúsculas/minúsculas
        col_vars = next((c for c in df.columns if c.lower() == 'variables'), None)
        col_es = next((c for c in df.columns if c.upper() == 'ES'), None)

        if not col_vars or not col_es:
            msg_cols = "❌ El archivo base debe tener columnas 'variables' y 'ES'."
            await update.message.reply_text(msg_cols, parse_mode="Markdown")
            return

        # Limpiar nombres de variables y dejar SOLO LA ÚLTIMA VERSIÓN si hay repetidas
        df[col_vars] = df[col_vars].astype(str).str.strip()
        df = df[df[col_vars].notna() & (df[col_vars] != "") & (df[col_vars].str.lower() != "nan")]
        df = df.drop_duplicates(subset=[col_vars], keep='last').reset_index(drop=True)

        # Diccionario maestro de comandos (Español -> Inglés)
        mapa_comandos_ingles = {
            "/alta": "/register", "/barra": "/barcode", "/borracomida": "/delmeal",
            "/comidas": "/meals", "/dia": "/day", "/eliminar": "/delete",
            "/get": "/get", "/inicio": "/start", "/ayuda": "/help",
            "/mes": "/month", "/planes": "/plans", "/perfil": "/profile",
            "/peso": "/weight", "/presi": "/pressure", "/receta": "/recipe",
            "/semana": "/week", "/x": "/exit", "/cancelar": "/cancel",
            "/pacientes": "/patients", "/informe": "/report", "/nota": "/note",
            "/valores": "/values", "/manual": "/manual", "/descargar": "/download",
            "/cargar": "/upload", "/subir": "/upload", "/desarmar": "/disassemble",
            "/armar": "/assemble", "/cobrar": "/charge",
            "/actividad": "/activity", "/menu": "/menu", "/h": "/h", "/soporte": "/support"
        }

        comandos_regex = '|'.join(map(re.escape, mapa_comandos_ingles.keys()))

        patron_ph = re.compile(rf'(\[[^\]\n]+\]|\{{[^}}\n]+\}}|(?:{comandos_regex})(?!\w))', flags=re.IGNORECASE)

        mapa_variables = {}
        mapa_inverso = {}
        contador_var = 1
        contador_com = 1
        textos_preparados = []

        def reemplazar_placeholder(match):
            nonlocal contador_var, contador_com
            ph = match.group(0)
            ph_lower = ph.lower() if ph.startswith('/') else ph
            
            if ph in mapa_inverso:
                return mapa_inverso[ph]
                
            if ph.startswith('/'):
                token = f"__COM_{contador_com:04d}__"
                val_en = mapa_comandos_ingles.get(ph_lower, ph)
                mapa_variables[token] = {"es": ph, "en": val_en, "tipo": "comando"}
                mapa_inverso[ph] = token
                contador_com += 1
            else:
                token = f"__VAR_{contador_var:04d}__"
                mapa_variables[token] = {"es": ph, "en": ph, "tipo": "variable"}
                mapa_inverso[ph] = token
                contador_var += 1
                
            return token

        for _, row in df.iterrows():
            texto_es = str(row[col_es]) if pd.notna(row[col_es]) else ""
            if not texto_es.strip() or texto_es.strip().lower() == 'nan':
                textos_preparados.append("")
                continue

            texto_modificado = patron_ph.sub(reemplazar_placeholder, texto_es)
            textos_preparados.append(texto_modificado)

        df_hoja1 = pd.DataFrame()
        df_hoja1['variables'] = df[col_vars]
        df_hoja1['ES'] = textos_preparados

        # Armamos el nuevo formato de la segunda pestaña del Excel
        lista_diccionario = [
            {"codigo": k, "valor_espanol": v["es"], "valor_ingles": v["en"], "tipo": v["tipo"]} 
            for k, v in mapa_variables.items()
        ]
        df_hoja2 = pd.DataFrame(lista_diccionario)

        nombre_salida = f"{nombre_tabla}_desarmado.xlsx"
        
        buffer_out = io.BytesIO()
        with pd.ExcelWriter(buffer_out, engine='openpyxl') as writer:
            df_hoja1.to_excel(writer, index=False, sheet_name='traduccion')
            df_hoja2.to_excel(writer, index=False, sheet_name='diccionario_vars')
        buffer_out.seek(0)

        msg_exito = (
            "✅ **¡Archivo desarmado detectando variables y comandos!**\n\n"
            "1. Subilo a Google Drive, agregale las columnas de idiomas que quieras (`EN`, `IT`, etc.) y traducilo.\n"
            "2. La segunda pestaña (`diccionario_vars`) ahora indexa y separa los comandos.\n"
            "3. Cuando termines, mandámelo con `/armar`."
        )

        await update.message.reply_document(
            document=buffer_out,
            filename=nombre_salida,
            caption=msg_exito,
            parse_mode="Markdown"
        )

    except Exception as e:
        logger.error(f"Error en desarmar Excel: {e}", exc_info=True)
        msg_err_gen = f"❌ Error: `{e}`"
        await update.message.reply_text(msg_err_gen, parse_mode="Markdown")

# ---------------------------------------------------------------------------------------------------------------------------------------------
# COMANDO DE TELEGRAM: /armar (Lee el Excel desarmado directamente del servidor, restaura variables y sube a Supabase)
# CÓMO SE USA EN TELEGRAM: /armar  (o /armar agregar)
# ¿QUÉ HACE?:
#   1. Busca el archivo 'multi_desarmado.xlsx' directamente en la carpeta del servidor.
#   2. Lee las solapas 'traduccion' y 'diccionario_vars'.
#   3. Reemplaza todos los códigos __VAR_XXXX__ por sus llaves o corchetes originales.
#   4. Si se pasa el argumento "agregar", inserta los registros sin borrar la tabla. 
#      Si no se pasa, borra y recrea la tabla por completo como antes.
# ---------------------------------------------------------------------------------------------------------------------------------------------

async def cmd_armar_excel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if not es_administrador(user_id):
        return

    # Verificar si el usuario escribió /armar agregar
    modo_agregar = False
    if context.args and len(context.args) > 0:
        if context.args[0].strip().lower() == "agregar":
            modo_agregar = True

    nombre_tabla = "multi"
    ruta_archivo = f"{nombre_tabla}_desarmado.xlsx"

    if not os.path.exists(ruta_archivo):
        msg_no_enc = f"❌ No encuentro el archivo `{ruta_archivo}` en el servidor. Asegurate de haber subido el archivo traducido al repositorio o carpeta del bot."
        await update.message.reply_text(msg_no_enc, parse_mode="Markdown")
        return

    msg_leyendo = "🔄 Leyendo del servidor, ensamblando traducciones y sincronizando Supabase..."
    mensaje_espera = await update.message.reply_text(msg_leyendo, parse_mode="Markdown")

    try:
        xls = pd.ExcelFile(ruta_archivo)
        sheets = xls.sheet_names

        if 'traduccion' not in sheets or 'diccionario_vars' not in sheets:
            msg_solapas = "❌ El archivo en el servidor no tiene las solapas requeridas ('traduccion' y 'diccionario_vars')."
            await mensaje_espera.edit_text(msg_solapas, parse_mode="Markdown")
            return

        df_trad = pd.read_excel(ruta_archivo, sheet_name='traduccion')
        df_dict = pd.read_excel(ruta_archivo, sheet_name='diccionario_vars')

        df_trad.columns = [str(c).strip() for c in df_trad.columns]
        df_dict.columns = [str(c).strip() for c in df_dict.columns]

        # Eliminar columna 'id' si vino heredada de una descarga previa de Supabase
        cols_id = [c for c in df_trad.columns if c.lower() == 'id']
        if cols_id:
            df_trad = df_trad.drop(columns=cols_id)

        # Identificar explícitamente la columna 'variables' y quedarnos SOLO CON LA ÚLTIMA si hay repetidas
        col_vars = next((c for c in df_trad.columns if c.lower() == 'variables'), df_trad.columns[0])
        df_trad[col_vars] = df_trad[col_vars].astype(str).str.strip()
        df_trad = df_trad[df_trad[col_vars].notna() & (df_trad[col_vars] != "") & (df_trad[col_vars].str.lower() != "nan")]
        df_trad = df_trad.drop_duplicates(subset=[col_vars], keep='last').reset_index(drop=True)

        # Separar el diccionario en dos mapas: uno para Español y otro para el resto (Inglés)
        mapa_restauracion_es = {}
        mapa_restauracion_otros = {}

        if not df_dict.empty and 'codigo' in df_dict.columns and 'valor_espanol' in df_dict.columns:
            for _, r_d in df_dict.iterrows():
                cod_str = str(r_d['codigo']).strip()
                val_es = str(r_d['valor_espanol'])
                # Si es una variable, repite el español; si es comando, usa el valor en inglés
                val_en = str(r_d.get('valor_ingles', val_es)) if pd.notna(r_d.get('valor_ingles')) else val_es
                
                import re
                m_num = re.search(r'(__(?:VAR|COM)_\d{4}__)', cod_str)
                if m_num:
                    token = m_num.group(1)
                    mapa_restauracion_es[token] = val_es
                    mapa_restauracion_otros[token] = val_en

        # Regex actualizada para capturar tanto VAR como COM
        patron_restaurar = re.compile(r'_\s*_\s*(VAR|COM)\s*_\s*(\d{4})\s*_\s*_', re.IGNORECASE)

        columnas_idiomas = [c for c in df_trad.columns if c.lower() != col_vars.lower()]

        for col in columnas_idiomas:
            nueva_columna = []
            es_espanol = (col.upper() == 'ES')
            
            for _, val in df_trad[col].items():
                texto = str(val) if pd.notna(val) else ""
                if not texto.strip() or texto.strip().lower() == 'nan':
                    nueva_columna.append("")
                    continue

                def restaurar_token(match):
                    # Reconstruye el token exacto, ej: __COM_0001__
                    tipo_token = match.group(1).upper()
                    num_id = match.group(2)
                    token = f"__{tipo_token}_{num_id}__"
                    
                    if es_espanol:
                        return mapa_restauracion_es.get(token, token)
                    else:
                        return mapa_restauracion_otros.get(token, token)

                texto = patron_restaurar.sub(restaurar_token, texto)
                texto = re.sub(r'\\\s+n', r'\\n', texto)

                nueva_columna.append(texto)
            
            df_trad[col] = nueva_columna

        # Guardar copia limpia localmente como 'multi.xlsx'
        ruta_archivo_local = f"{nombre_tabla}.xlsx"
        df_trad.to_excel(ruta_archivo_local, index=False)

        conn, cur = None, None
        try:
            conn = _obtener_conexion_db()
            cur = conn.cursor()
            if not modo_agregar:
                cur.execute(f'DROP TABLE IF EXISTS "{nombre_tabla}"')
                columnas_creacion = ', '.join([f'"{c}" TEXT' for c in df_trad.columns])
                cur.execute(f'CREATE TABLE "{nombre_tabla}" (id SERIAL PRIMARY KEY, {columnas_creacion})')

            columnas = list(df_trad.columns)
            cols_sql = ', '.join([f'"{c}"' for c in columnas])
            placeholders = ', '.join(['%s'] * len(columnas))
            query_insert = f'INSERT INTO "{nombre_tabla}" ({cols_sql}) VALUES ({placeholders})'

            filas_insertadas = 0
            for _, row in df_trad.iterrows():
                valores = [None if pd.isna(row[col]) else str(row[col]).strip() for col in columnas]
                cur.execute(query_insert, tuple(valores))
                filas_insertadas += 1

            conn.commit()
            limpiar_cache_traducciones()
        except Exception:
            if conn:
                try: conn.rollback()
                except Exception: pass
            raise
        finally:
            if cur:
                try: cur.close()
                except Exception: pass
            if conn:
                try: conn.close()
                except Exception: pass

        if modo_agregar:
            msg_exito = f"➕ **¡Bloque agregado con éxito!**\nSe añadieron {filas_insertadas} registros nuevos a la tabla `{nombre_tabla}` en Supabase sin borrar los anteriores."
        else:
            msg_exito = f"🏆 **¡Traducción aplicada con éxito!**\nLa tabla `{nombre_tabla}` fue completamente reemplazada en Supabase con {filas_insertadas} registros procesados desde el servidor."
        
        await mensaje_espera.edit_text(msg_exito, parse_mode="Markdown")

    except Exception as e:
        logger.error(f"Error armando Excel desde el servidor: {e}", exc_info=True)
        msg_err_armar = f"❌ Error al ensamblar: `{e}`"
        await mensaje_espera.edit_text(msg_err_armar, parse_mode="Markdown")

# ---------------------------------------------------------------------------------------------------------------------------------------------
# COMANDO DE TELEGRAM: /subir (Pasa un archivo .xlsx que ya esté en GitHub/Servidor directo a Supabase)
# CÓMO SE USA EN TELEGRAM: /subir multi   (o el nombre de cualquier archivo .xlsx que hayas subido a GitHub)
# ¿QUÉ HACE?: Busca el archivo '<nombre>.xlsx' en la carpeta del servidor, borra la tabla en Supabase
#             y la vuelve a crear cargando todas las filas tal cual están en ese Excel (sin traducir ni modificar nada).
# ---------------------------------------------------------------------------------------------------------------------------------------------
async def cmd_subir(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user_id = update.effective_user.id

    if not es_administrador(user_id):
        return
    
    if not context.args or len(context.args) == 0:
        msg_formato = "⚠️ Por favor, indica el nombre de la tabla a importar.\nEjemplo: `/subir multi`"
        await update.message.reply_text(msg_formato, parse_mode="Markdown")
        return

    nombre_tabla = context.args[0].strip()
    ruta_archivo = f"{nombre_tabla}.xlsx"

    if not os.path.exists(ruta_archivo):
        msg_no_enc = f"❌ No encontré el archivo `{ruta_archivo}` en el servidor. Asegurate de haberlo subido al repositorio de GitHub."
        await update.message.reply_text(msg_no_enc, parse_mode="Markdown")
        return

    msg_leyendo = f"🔄 Leyendo `{ruta_archivo}` del servidor y reescribiendo la tabla `{nombre_tabla}` en Supabase..."
    mensaje_espera = await update.message.reply_text(msg_leyendo, parse_mode="Markdown")

    try:
        df = pd.read_excel(ruta_archivo)

        if df.empty:
            msg_vacio = f"⚠️ El archivo `{ruta_archivo}` está vacío."
            await mensaje_espera.edit_text(msg_vacio, parse_mode="Markdown")
            return

        df.columns = [str(c).strip() for c in df.columns]

        conn, cur = None, None
        try:
            conn = _obtener_conexion_db()
            cur = conn.cursor()
            cur.execute(f'DROP TABLE IF EXISTS "{nombre_tabla}"')
            columnas_creacion = ', '.join([f'"{c}" TEXT' for c in df.columns])
            cur.execute(f'CREATE TABLE "{nombre_tabla}" (id SERIAL PRIMARY KEY, {columnas_creacion})')

            columnas = list(df.columns)
            cols_sql = ', '.join([f'"{c}"' for c in columnas])
            placeholders = ', '.join(['%s'] * len(columnas))
            query_insert = f'INSERT INTO "{nombre_tabla}" ({cols_sql}) VALUES ({placeholders})'

            filas_insertadas = 0
            for _, row in df.iterrows():
                valores = [None if pd.isna(row[col]) else str(row[col]).strip() for col in columnas]
                cur.execute(query_insert, tuple(valores))
                filas_insertadas += 1

            conn.commit()
            limpiar_cache_traducciones()
        except Exception:
            if conn:
                try: conn.rollback()
                except Exception: pass
            raise
        finally:
            if cur:
                try: cur.close()
                except Exception: pass
            if conn:
                try: conn.close()
                except Exception: pass

        msg_exito = f"✅ ¡Éxito! La tabla `{nombre_tabla}` fue leída del servidor y sincronizada en Supabase con {filas_insertadas} registros."
        await mensaje_espera.edit_text(msg_exito, parse_mode="Markdown")

    except Exception as e:
        logger.error(f"Error al importar la tabla {nombre_tabla} desde el servidor: {e}", exc_info=True)
        msg_err = f"❌ Error al importar la tabla: `{e}`"
        await mensaje_espera.edit_text(msg_err, parse_mode="Markdown")

# ---------------------------------------------------------------------------------------------------------------------------------------------
# COMANDO DE TELEGRAM: /descargar (Descarga cualquier tabla de Supabase a un archivo Excel)
# CÓMO SE USA EN TELEGRAM: /descargar multi   o   /descargar Usuarios
# ¿QUÉ HACE?: Consulta la tabla en vivo en Supabase, arma un archivo .xlsx en memoria y te lo envía por Telegram
#             para que lo tengas de backup o lo puedas revisar en tu PC. (Excluye la columna 'id' para evitar conflictos al re-importar)
# ---------------------------------------------------------------------------------------------------------------------------------------------
async def cmd_descargar(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user_id = update.effective_user.id

    if not es_administrador(user_id):
        return
    
    if not context.args or len(context.args) == 0:
        msg_formato = "⚠️ Por favor, indica el nombre de la tabla que deseas descargar.\nEjemplo: `/descargar textos_bot` o `/descargar Usuarios`"
        await update.message.reply_text(msg_formato, parse_mode="Markdown")
        return

    nombre_tabla = context.args[0].strip()
    msg_consultando = f"⏳ Consultando y preparando la tabla `{nombre_tabla}`..."
    mensaje_espera = await update.message.reply_text(msg_consultando, parse_mode="Markdown")

    conn, cur = None, None
    try:
        conn = _obtener_conexion_db()
        cur = conn.cursor()
        query = f'SELECT * FROM "{nombre_tabla}"'
        df = pd.read_sql(query, conn)

        if df.empty:
            msg_vacia = f"⚠️ La tabla `{nombre_tabla}` existe pero está vacía."
            await mensaje_espera.edit_text(msg_vacia, parse_mode="Markdown")
            return

        # ================= NUEVO: EXCLUIR LA COLUMNA 'id' =================
        # Buscamos y eliminamos cualquier columna que se llame 'id' (ignorando mayúsculas/minúsculas)
        cols_id = [c for c in df.columns if str(c).strip().lower() == 'id']
        if cols_id:
            df = df.drop(columns=cols_id)
        # =================================================================

        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name=nombre_tabla[:31])
        buffer.seek(0)

        filename = f"{nombre_tabla}.xlsx"
        
        msg_exito = f"✅ Aquí tienes el respaldo de la tabla *{nombre_tabla}* ({len(df)} registros)."
        await update.message.reply_document(
            document=buffer,
            filename=filename,
            caption=msg_exito,
            parse_mode="Markdown"
        )
        
        try:
            await mensaje_espera.delete()
        except Exception:
            pass

    except Exception as e:
        logger.error(f"Error al descargar la tabla {nombre_tabla} para el usuario {user_id}: {e}", exc_info=True)
        msg_err = f"❌ No se pudo descargar la tabla `{nombre_tabla}`.\nError: `{e}`"
        await mensaje_espera.edit_text(msg_err, parse_mode="Markdown")
    finally:
        if cur:
            try: cur.close()
            except Exception: pass
        if conn:
            try: conn.close()
            except Exception: pass
        
# =========================================================================================================================================
#              FINAL                             FUNCIONES ADMINISTRADOR                                  FINAL
# ==========================================================================================================================================


async def _usuario_existe_saldo(target_uid: str) -> bool:
    conn, cur = _asegurar_tabla_y_conectar("Usuarios", tipo_tabla="usuarios")
    try:
        cur.execute(
            'SELECT "User ID" FROM "Usuarios" WHERE TRIM(SPLIT_PART("User ID", \'.\', 1)) = %s OR "User ID" = %s LIMIT 1',
            (target_uid, f"{target_uid}.0")
        )
        return cur.fetchone() is not None
    finally:
        cur.close()
        conn.close()


async def _acreditar_saldo_directo(target_uid: str, monto: int) -> int:
    conn, cur = _asegurar_tabla_y_conectar("Usuarios", tipo_tabla="usuarios")
    try:
        cur.execute(
            'UPDATE "Usuarios" SET "saldo_estrellas" = COALESCE("saldo_estrellas", 0) + %s WHERE TRIM(SPLIT_PART("User ID", \'.\', 1)) = %s OR "User ID" = %s RETURNING "saldo_estrellas"',
            (int(monto), target_uid, f"{target_uid}.0")
        )
        row = cur.fetchone()
        conn.commit()
        return int(row[0]) if row and row[0] is not None else int(monto)
    finally:
        cur.close()
        conn.close()


async def _aplicar_monto_saldo(context: ContextTypes.DEFAULT_TYPE, msg_obj, target_uid: str, texto_monto: str):
    limpio = texto_monto.strip().replace(" ", "")
    es_credito_directo = limpio.startswith("+")
    try:
        valor = int(limpio)
        if valor <= 0:
            raise ValueError()
    except ValueError:
        await msg_obj.reply_text(
            "⚠️ Ingresá un número entero mayor a 0 (ej: `100` para factura o `+100` para acreditar saldo directo).",
            parse_mode="Markdown"
        )
        return False

    if es_credito_directo:
        nuevo_saldo = await _acreditar_saldo_directo(target_uid, valor)
        await msg_obj.reply_text(
            f"✅ Se acreditaron `+{valor}` estrellas de saldo a favor al usuario `{target_uid}`.\n💰 Saldo actual: `{nuevo_saldo}`.",
            parse_mode="Markdown"
        )
        try:
            await context.bot.send_message(
                chat_id=int(target_uid),
                text=f"⭐ Se acreditaron `+{valor}` estrellas de saldo a favor en tu cuenta.",
                parse_mode="Markdown"
            )
        except Exception:
            pass
        return True

    precios = [LabeledPrice(f"Factura ({valor} Estrellas)", valor)]
    await context.bot.send_invoice(
        chat_id=int(target_uid),
        title=f"Factura ({valor} Estrellas)",
        description=f"Solicitud de pago por {valor} estrellas.",
        payload=f"pago_manual_{target_uid}",
        provider_token="",
        currency="XTR",
        prices=precios,
        start_parameter="saldo_manual"
    )
    await msg_obj.reply_text(
        f"✅ Factura por `{valor}` estrellas enviada al usuario `{target_uid}`.",
        parse_mode="Markdown"
    )
    return True


async def cmd_saldo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not es_administrador(update.effective_user.id):
        return

    if not context.args or not context.args[0].strip():
        context.user_data["esperando_usuario_saldo"] = True
        await update.message.reply_text("👤 Ingresá el número de usuario:")
        return

    target_uid = context.args[0].strip().split(".")[0]
    try:
        existe = await _usuario_existe_saldo(target_uid)
    except Exception as e:
        logger.error(f"Error verificando usuario en /saldo: {e}")
        await update.message.reply_text(f"❌ Error al consultar usuario: `{e}`", parse_mode="Markdown")
        return

    if not existe:
        await update.message.reply_text("⚠️ No está el número de usuario.")
        return

    if len(context.args) >= 2:
        try:
            await _aplicar_monto_saldo(context, update.message, target_uid, context.args[1])
            return
        except Exception as e:
            logger.error(f"Error aplicando monto directo en /saldo: {e}")
            await update.message.reply_text(f"❌ Error: `{e}`", parse_mode="Markdown")
            return

    context.user_data["esperando_estrellas_saldo_para"] = target_uid
    await update.message.reply_text(
        f"✅ Usuario `{target_uid}` encontrado. ¿Cuántas estrellas querés enviarle? (ej: `100` factura, `+100` saldo a favor)",
        parse_mode="Markdown"
    )


async def procesar_paso_saldo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    raw_text = (update.message.text or "").strip()

    if context.user_data.get("esperando_usuario_saldo"):
        context.user_data.pop("esperando_usuario_saldo", None)
        context.args = [raw_text]
        await cmd_saldo(update, context)
        return True

    target_uid = context.user_data.get("esperando_estrellas_saldo_para")
    if not target_uid:
        return False

    try:
        ok = await _aplicar_monto_saldo(context, update.message, target_uid, raw_text)
        if ok:
            context.user_data.pop("esperando_estrellas_saldo_para", None)
    except Exception as e:
        context.user_data.pop("esperando_estrellas_saldo_para", None)
        logger.error(f"Error en procesar_paso_saldo para {target_uid}: {e}")
        await update.message.reply_text(f"❌ Error: `{e}`", parse_mode="Markdown")
    return True
