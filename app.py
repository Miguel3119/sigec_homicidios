import datetime
import os
import re
import sqlite3
import uuid
from datetime import datetime as dt, timedelta, timezone
import pandas as pd
import plotly.express as px
import streamlit as st

# Importaciones de tu arquitectura
from database import SessionLocal, engine
import models

# Crear automáticamente las tablas en la base de datos si no existen
models.Base.metadata.create_all(bind=engine)
try:
    from auth import verify_password
except ImportError as e:
    st.warning(f"Aviso al importar auth: {e}")

# Zona horaria Colombia (UTC-5) para bitácora de auditoría
ZONA_COLOMBIA = timezone(timedelta(hours=-5))


def registrar_auditoria(
    accion: str,
    detalle: str = "",
    nunc_afectado: str = "N/A",
    usuario_override: str = None,
    rol_override: str = None,
):
    """Registra trazabilidad de ingresos, registros, ediciones, cargas masivas y descargas."""
    try:
        db = SessionLocal()
        ahora_col = dt.now(ZONA_COLOMBIA).strftime("%Y-%m-%d %H:%M:%S")
        usuario_log = (
            usuario_override
            or st.session_state.get("usuario_actual")
            or "ANONIMO"
        )
        rol_log = (
            rol_override
            or st.session_state.get("rol_usuario")
            or "SIN_ROL"
        )

        nuevo_log = models.AuditoriaLog(
            fecha_hora=ahora_col,
            usuario=str(usuario_log),
            rol=str(rol_log),
            accion=accion,
            nunc_afectado=str(nunc_afectado or "N/A"),
            detalle=str(detalle),
        )
        db.add(nuevo_log)
        db.commit()
    except Exception as e:
        if "db" in locals():
            db.rollback()
        print(f"Error guardando auditoría: {e}")
    finally:
        if "db" in locals():
            db.close()


# Configuración inicial de la página
st.set_page_config(
    page_title="SIGEC - Sistema de Registro de Homicidios", layout="wide"
)

# Crear directorio seguro para fotos si no existe
CARPETA_FOTOS = os.path.join("static", "fotos_indiciados")
if not os.path.exists(CARPETA_FOTOS):
    os.makedirs(CARPETA_FOTOS)

# Inicializar variables de sesión
if "autenticado" not in st.session_state:
    st.session_state["autenticado"] = False
if "usuario_actual" not in st.session_state:
    st.session_state["usuario_actual"] = None
if "rol_usuario" not in st.session_state:
    st.session_state["rol_usuario"] = None
if "df_homicidios" not in st.session_state:
    try:
        db = SessionLocal()
        registros_db = db.query(models.Homicidio).all()
        if registros_db:
            lista_datos = []
            for r in registros_db:
                lista_datos.append({
                    "Nro": r.id,
                    "Extemporaneo": r.extemporaneo,
                    "Num Victimas": r.num_victimas,
                    "Num Casos": r.num_casos,
                    "Fecha Hechos": r.fecha_hechos,
                    "Mes": r.mes,
                    "Hora": r.hora,
                    "Distrito": r.distrito,
                    "Municipio": r.municipio,
                    "Vereda": r.vereda,
                    "Barrio": r.barrio,
                    "Zona": r.zona,
                    "Tipo Lugar": r.tipo_lugar,
                    "Latitud": r.coordenada_lat,
                    "Longitud": r.coordenada_lng,
                    "Consecutivo SIEDCO": r.consecutivo_siedco,
                    "Semana": r.semana,
                    "Turno Vigilancia": r.turno_vigilancia,
                    "Dia": r.dia,
                    "Modalidad": r.modalidad,
                    "Causa": r.causa,
                    "Arma Utilizada": r.arma_utilizada,
                    "Actor Criminal": r.actor_criminal,
                    "Connotacion Victima": r.connotacion_victima,
                    "Sexo": r.sexo,
                    "Victima": r.victima_nombre,
                    "Tipo Doc Victima": r.tipo_doc_victima,
                    "Num Doc Victima": r.num_doc_victima,
                    "Pais Origen": r.pais_origen,
                    "Edad": r.edad_victima,
                    "Alias Victima": r.alias_victima,
                    "Ocupacion": r.ocupacion,
                    "Anotaciones en SPOA como indiciado": r.anotaciones_spoa,
                    "Grupo Pertenece": r.grupo_pertenecia,
                    "Noticia Criminal": r.nunc,
                    "Fiscalia": r.fiscalia,
                    "Inv Asignado": r.investigador_asignado,
                    "Estado Caso": r.estado_caso,
                    "Avance Investigacion": r.avance_investigacion,
                    "Policia Judicial": r.policia_judicial,
                    "organismo_judicializa": r.organismo_captura,
                    "medida_aseguramiento": r.medida_aseguramiento,
                    "Sintesis": r.sintesis_hechos,
                    "Indiciados Resumen": r.indiciado_nombre,
                    "Ruta Fotografia": r.ruta_foto_indiciado,
                    "Total O.C Obtenidas": r.total_oc_obtenidas,
                    "O.C Pendientes Materializar": r.oc_pendientes,
                    "Capturados Flagrancia": r.capturados_flagrancia,
                    "Capturados O.C Materializadas": r.capturados_oc,
                    "EMP Recolectados": r.emp_recolectados,
                    "Evidencia INML Necropsia": r.evidencia_inml,
                    "Caso Evidencia Balistica": r.evidencia_balistica,
                    "Tipo Evidencia Balistica": r.tipo_evidencia_balistica,
                    "Balistica Apta Cotejo": r.balistica_apta_cotejo,
                    "Nro OPJ": r.num_opj,
                    "Fecha Asignacion": r.fecha_asignacion_gepol,
                    "Dias Plazo": r.dias_gepol,
                    "Fecha Vencimiento": r.fecha_vencimiento_gepol,
                    "Fecha Inf Final": r.fecha_informe_final,
                    "Fecha Captura": r.fecha_captura,
                    "Observaciones": r.observacion,
                })
            st.session_state["df_homicidios"] = pd.DataFrame(lista_datos)
        else:
            st.session_state["df_homicidios"] = pd.DataFrame()
    except Exception as e:
        print(f"Error al cargar desde BD: {e}")
        st.session_state["df_homicidios"] = pd.DataFrame()
    finally:
        if "db" in locals():
            db.close()

if "contador_nro" not in st.session_state:
    try:
        db_cnt = SessionLocal()
        total_existentes = db_cnt.query(models.Homicidio).count()
        st.session_state["contador_nro"] = total_existentes + 1
        db_cnt.close()
    except Exception:
        st.session_state["contador_nro"] = 1

if "form_key_suffix" not in st.session_state:
    st.session_state["form_key_suffix"] = 0


# Función de autenticación con control de roles
def autenticar_usuario(username_input, password_input):
    u = (username_input or "").strip().lower()
    p = (password_input or "").strip()

    # Reglas explícitas de roles por usuario
    if u == "orlando.luna" and p == "3119":
        return "IT. ORLANDO MIGUEL LUNA DELGADO", "Administrador del Sistema"
    if u == "oscar.ortiz" and p == "1234":
        return "oscar.ortiz", "lector"
    if u == "carlos.villada" and p == "1234":
        return "carlos.villada", "editor"
    if u == "mauricio.otalora" and p == "1234":
        return "IJ. MAURICIO OTALORA MANRIQUE", "editor"

    try:
        db = SessionLocal()
        try:
            user_db = (
                db.query(models.User)
                .filter(models.User.username == u)
                .first()
            )
            if user_db and verify_password(p, user_db.hashed_password):
                rol_db = getattr(user_db, "role", "editor")
                if u == "oscar.ortiz":
                    rol_db = "lector"
                elif u == "carlos.villada":
                    rol_db = "editor"
                elif u == "orlando.luna":
                    rol_db = "Administrador del Sistema"
                return user_db.username, rol_db
            return None, None
        finally:
            db.close()
    except Exception:
        return None, None


# ==========================================
# 0. CONTROL DE ACCESO (LOGIN)
# ==========================================
if not st.session_state["autenticado"]:
    st.title("🔒 Control de Acceso: SIGEC-H")
    st.subheader("Ingrese sus credenciales de usuario")
    with st.form("form_login"):
        user_in = st.text_input(
            "Usuario:", placeholder="Ej: oscar.ortiz / carlos.villada / orlando.luna"
        ).strip()
        pass_in = st.text_input("Contraseña:", type="password").strip()
        btn_login = st.form_submit_button("Ingresar", type="primary")
        if btn_login:
            usuario_valido, rol = autenticar_usuario(user_in, pass_in)
            if usuario_valido:
                st.session_state["autenticado"] = True
                st.session_state["usuario_actual"] = usuario_valido
                st.session_state["rol_usuario"] = rol
                registrar_auditoria(
                    "LOGIN",
                    f"Inicio de sesión exitoso (usuario ingresado: {user_in})",
                    usuario_override=usuario_valido,
                    rol_override=rol,
                )
                st.success(f"Acceso concedido como {rol.upper()}.")
                st.rerun()
            else:
                registrar_auditoria(
                    "LOGIN_FALLIDO",
                    f"Intento fallido de inicio de sesión con usuario: '{user_in}'",
                    usuario_override=user_in or "DESCONOCIDO",
                    rol_override="N/A",
                )
                st.error("❌ Usuario o contraseña incorrectos.")
    st.stop()

# =================================================================
# BARRA LATERAL (MENÚ SEGÚN ROL)
# =================================================================
rol_actual = str(st.session_state["rol_usuario"] or "").strip().lower()
es_lector = rol_actual == "lector"
es_admin = "administrador" in rol_actual

with st.sidebar:
    st.title("📌 Menú SIGEC-H")
    st.write(f"👤 Usuario: {st.session_state['usuario_actual']}")
    st.write(f"🔑 Rol: {st.session_state['rol_usuario'].upper()}")

    if es_lector:
        opciones_menu = ["📊 Consultas y Estadísticas"]
    else:
        opciones_menu = [
            "📋 Formulario de Registro",
            "✏️ Editar / Modificar Caso",
            "📂 Carga Masiva (Excel/CSV)",
            "📊 Consultas y Estadísticas",
        ]
        if es_admin:
            opciones_menu.append("🛡️ Auditoría y Trazabilidad")

    opcion_menu = st.radio("Seleccione un módulo:", opciones_menu)
    st.markdown("---")

    if st.button("🚪 Cerrar Sesión", use_container_width=True):
        registrar_auditoria("LOGOUT", "Cierre de sesión voluntario")
        st.session_state["autenticado"] = False
        st.session_state["usuario_actual"] = None
        st.session_state["rol_usuario"] = None
        st.rerun()

# ==========================================
# ESTRUCTURAS DE DATOS Y LISTAS DEPENDIENTES
# ==========================================
DISTRITOS_MUNICIPIOS = {
    "DISTRITO UNO BARAYA": ["BARAYA", "COLOMBIA", "TELLO", "VILLAVIEJA"],
    "DISTRITO DOS CAMPOALEGRE": ["ALGECIRAS", "CAMPOALEGRE", "HOBO"],
    "DISTRITO TRES GARZÓN": ["AGRADO", "GARZÓN", "GIGANTE", "PITAL", "TARQUI"],
    "DISTRITO CUATRO GUADALUPE": [
        "ACEVEDO",
        "ALTAMIRA",
        "ELIAS",
        "GUADALUPE",
        "SUAZA",
        "TIMANÁ",
    ],
    "DISTRITO CINCO PITALITO": [
        "ISNOS",
        "OPORAPA",
        "PALESTINA",
        "PITALITO",
        "SAN AGUSTÍN",
        "SALADOBLANCO",
    ],
    "DISTRITO SEIS LA PLATA": [
        "NATAGA",
        "LA ARGENTINA",
        "LA PLATA",
        "TESALIA",
        "PAICOL",
    ],
    "DISTRITO SIETE YAGUARÁ": ["IQUIRA", "SANTA MARÍA", "TERUEL", "YAGUARÁ"],
}

TODOS_MUNICIPIOS = sorted(
    {m for lista in DISTRITOS_MUNICIPIOS.values() for m in lista}
)

MODALIDAD_CAUSAS = {
    "ACTO TERRORISTA": [
        "A LIDERES COMUNALES DENTRO DEL PROCESO DE RESTITUCIÓN DE TIERRAS",
        "A VÍCTIMA SOLICITANTE O INTERVINIENTE DENTRI DEL PROCESO DE RESTITUCIÓN DE TIERRAS",
        "DIRIGIDO A FUERZA PÚBLICA",
        "DIRIGIDO A POBLACIÓN CIVIL",
        "POR MOTIVOS DE RAZA",
        "POR MOTIVOS ECONÓMICOS",
        "POR MOTIVOS POLÍTICOS",
        "POR MOTIVOS RELIGIOSOS",
        "POR NACIONALIDAD",
        "POR PERTENECER A GRUPOS SOCIALES",
        "POR PERTENECER A GRUPOS VULNERABLES",
    ],
    "ATACADOS_POR_GAO_O_GAO_R": [
        "A LIDERES COMUNALES DENTRO DEL PROCESO DE RESTITUCIÓN DE TIERRAS",
        "AJUSTE ILEGAL DE CUENTAS",
        "A VÍCTIMA SOLICITANTE O INTERVINIENTE DENTRI DEL PROCESO DE RESTITUCIÓN DE TIERRAS",
        "POR ESTAR CERCA DE INSTALACIONES MILITARES, POLICIVAS, GUBERNAMENTALES",
        "POR MOTIVOS ECONÓMICOS",
        "POR MOTIVOS POLÍTICOS",
        "POR ORIENTACIÓN SEXUAL",
        "POR PERTENECER A GRUPOS SOCIALES",
        "POR PERTENECER A POBLACIÓN VULNERABLE",
        "POR SER AUXILIADORES DE LA FUERZA PÚBLICA",
        "POR SER MIEMBROS DE ENTIDADES GUBERNAMENTALES Y PRIVADAS (EMP PETROLEO, MINERAS, ETC)",
        "POR SER MIEMBROS DE LA FISCALÍA GENERAL",
        "POR SER MIEMBRO DE LA FUERZA NAVAL",
        "POR SER MIEMBRO DE LA POLICIA NACIONAL",
        "POR SER MIEMBRO DE LA RAMA JUDICIAL",
        "POR SER MIEMBRO DEL CUERPO TECNICO DE INVESTIGACIÓN",
        "POR SER MIEMBRO DEL EJECITO NACIONAL",
    ],
    "ATRACO": [
        "A ESTABLECIMIENTOS",
        "A PERSONAS",
        "A RESIDENCIAS",
        "A VEHICULOS",
        "FLETEO",
        "PASEO MILLONARIO",
        "POR EVITAR HURTO",
        "POR HURTO A CELULARES",
        "POR HURTAR",
    ],
    "EN ESCENARIOS DE ENFRETAMIENTO": [
        "ENFRENTAMIENTO ENTRE CRIMEN ORGANIZADO",
        "ENFRENTAMIENTO ENTRE DELINCUENCIA COMÚN",
    ],
    "ENTRE ACTORES DELICTIVOS": [
        "ENFRENTAMIENTO ENTRE SUBVERSIÓN",
        "ENFRENTAMIENTO ENTRE SUBVERSION-CRIMEN ORGANIZADO",
    ],
    "EN SECUESTRO": [
        "POR SECUESTRO",
        "POR HOMICIDIO",
        "POR HURTAR",
        "POR LA COMISIÓN DE OTROS DELITOS",
        "POR MOTIVOS DE RAZA",
        "POR MOTIVOS RELIGIOSOS",
    ],
    "LINCHAMIENTO": [
        "POR NACIONALIDAD",
        "POR ORIENTACIÓN SEXUAL",
        "POR PERTENECER A POBLACIÓN VULNERABLE",
        "POR RAZÓN POLÍTICA",
        "POR VIOLENCIA SEXUAL",
    ],
    "PROTESTA SOCIAL": [
        "ASONADA",
        "BLOQUEOS",
        "MANIFESTACIONES",
        "MARCHAS",
        "AGRARIO",
        "PARO",
        "PARO CAMIONERO",
        "PARO MINERO",
        "POR AMOTINAMIENTO EN CENTRO DE RECLUSIO",
    ],
    "RIÑA": [
        "CELOS",
        "CONFLICTO VECINAL",
        "ENFRENTAMIENTO ENTRE BARRAS FUTBOLERAS",
        "HERENCIAS",
        "INTOLERANCIA SOCIAL",
        "POR MOTIVOS ECONÓMICOS",
        "RIÑA ENTRE COMPAÑEROS PERMANENTES",
        "RIÑA ENTRE ESPOSOS",
        "RIÑA ENTRE HERMANOS",
        "RINAS ENTRE HIJO - PADRE",
    ],
    "SICARIATO": [
        "AJUSTE ILEGAL DE CUENTAS",
        "A LÍDERES COMUNALES DENTRO DEL PROCESO DE RESTITUCIÓN DE TIERRAS",
        "A VÍCTIMA SOLICITANTE O INTERVINIENTE DENTRI DEL PROCESO DE RESTITUCIÓN DE TIERRAS",
        "ELIMINAR TESTIGOS",
        "HERENCIAS",
        "MICROTRÁFICO",
        "PLAN PISTOLA",
        "POR CONTINUACIÓN DE LESIÓN EN CENTRO HOSPITALARIO",
        "POR MOTIVOS DE RAZA",
        "POR MOTIVOS POLÍTICOS",
        "POR MOTIVOS RELIGIOSOS",
        "POR NACIONALIDAD",
        "POR ORIENTACIÓN SEXUAL",
        "POR PERTENECER A GRUPOS SOCIALES",
        "POR PERTENECER A POBLACIÓN VULNERABLE",
        "POR RAZÓN DEL CARGO",
        "POR SITUACIÓN PSICOLÓGICA O DISCAPACIDAD",
        "VENGANZA",
        "INTIMIDACIÓN",
    ],
    "SIGNOS VIOLENCIA FÍSICA (TORTURA)": [
        "A LÍDERES COMUNALES DENTRO DEL PROCESO DE RESTITUCIÓN DE TIERRAS",
        "A VÍCTIMA SOLICITANTE O INTERVINIENTE DENTRI DEL PROCESO DE RESTITUCIÓN DE TIERRAS",
        "POR ENVIAR MENSAJES A OTROS",
        "POR MOTIVOS DE RAZA",
        "POR MOTIVOS ECONÓMICOS",
        "POR MOTIVOS POLÍTICOS",
        "POR MOTIVOS RELIGIOSOS",
        "POR ORIENTACIÓN SEXUAL",
        "POR PERTENECER A GRUPOS SOCIALES",
        "POR PERTENECER A POBLACIÓN VULNERABLE",
        "RETALIACIONES",
        "SEVICIA",
    ],
    "VIOLENCIA DOMESTICA (INTRAFAMILIAR)": [
        "EN CONTEXTO DE VIOLENCIA ECONÓMICA",
        "EN CONTEXTO DE VIOLENCIA FÍSICA",
        "EN CONTEXTO DE VIOLENCIA PSICLÓGICA",
        "EN ENFRENTAMIENTO ENTRE COMPAÑEROS PERMANENTES",
        "EN ENFRENTAMIENTO ENTRE ESPOSOS",
    ],
    "VIOLENCIA SEXUAL": [
        "POR ACCESO/ACTO CARNAL ABUSIVO CON MENOR DE 14 AÑOS",
        "POR ACTO SEXUAL VIOLENTO",
        "POR EXPLOTACIÓN SEXUAL",
        "POR MOTIVOS DE RAZA",
        "POR MOTIVOS ECONÓMICOS",
        "POR MOTIVOS POLÍTICOS",
        "POR MOTIVOS RELIGIOSOS",
        "POR NACIONALIDAD",
        "POR ORIENTACIÓN SEXUAL",
        "POR PERTENECER A GRUPOS SOCIALES",
        "POR PERTENECER A POBLACIÓN VULNERABLE",
        "POR SITUACIÓN PSICOLÓGICA O DISCAPACIDAD",
        "POR VIOLACIÓN O ACCESO CARNAL VIOLENTO",
    ],
    "POR ESTABLECER": ["POR ESTABLECER"],
}

TODAS_CAUSAS = sorted(
    {c for lista in MODALIDAD_CAUSAS.values() for c in lista}
)

PAISES = ["COLOMBIA", "VENEZUELA", "ECUADOR", "PERÚ", "BRASIL", "OTRO"]
OCUPACIONES = [
    "Independiente",
    "Comerciante",
    "Agricultor",
    "Empleado",
    "Desempleado",
    "Oficios varios",
    "OTRO",
]
INVESTIGADORES = [
    "IT. JOHANY ANTONIO ANDRADE BURITICA",
    "IT. FERNANDO GARCIA CORDOBA",
    "IT. YEISON BERMEO ALVAREZ",
    "SI. WILSON ALEXANDER ALVAREZ CARMONA",
    "SI ALBEIRO ORJUELA TORRES",
    "OTROS INVESTIGADORES",
]


def _parse_fecha(val):
    if not val:
        return None
    if isinstance(val, datetime.date) and not isinstance(val, datetime.datetime):
        return val
    try:
        parsed = pd.to_datetime(val, errors="coerce")
        if pd.notnull(parsed):
            return parsed.date()
    except Exception:
        pass
    return None


def _parse_hora(val):
    if not val:
        return None
    if isinstance(val, datetime.time):
        return val
    try:
        parsed = pd.to_datetime(str(val), errors="coerce")
        if pd.notnull(parsed):
            return parsed.time()
    except Exception:
        pass
    return None


def _idx_o_cero(opciones, valor):
    if valor in opciones:
        return opciones.index(valor)
    return 0


# ==========================================
# MÓDULO 1: FORMULARIO COMPLETO DE REGISTRO
# ==========================================
if opcion_menu == "📋 Formulario de Registro":
    if es_lector:
        st.error("⛔ Su rol de consulta no permite registrar casos.")
        st.stop()

    st.title("📋 Formulario de Registro de Homicidios")
    nro_sistema = st.session_state["contador_nro"]
    sufijo_k = st.session_state["form_key_suffix"]

    st.info(f"📌 Nro. de Registro Consecutivo (Automático): `{nro_sistema}`")
    if "mensaje_exito" in st.session_state:
        st.success(st.session_state.pop("mensaje_exito"))

    st.subheader("1. Ubicación, Fecha y Tiempo")
    c1, c2, c3 = st.columns(3)
    with c1:
        extemporaneo = st.selectbox(
            "Extemporáneo:",
            ["NO APLICA", "DECESO HOSPITALARIO", "MESA DE VALIDACIÓN"],
            index=None,
            placeholder="Seleccione opción...",
            key=f"extemporaneo_{sufijo_k}",
        )
        num_casos = st.number_input(
            "Número de Casos:",
            min_value=1,
            step=1,
            value=None,
            placeholder="Ej: 1",
            key=f"num_casos_{sufijo_k}",
        )
        num_victimas_cabecera = st.number_input(
            "Número de Víctimas:",
            min_value=1,
            step=1,
            value=None,
            placeholder="Ej: 1",
            key
