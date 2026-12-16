import datetime
import os
import re
import sqlite3
import uuid
from datetime import datetime as dt, timedelta, timezone
import pandas as pd
import plotly.express as px
import streamlit as st
import requests

# Importaciones de tu arquitectura
from database import SessionLocal, engine
import models
from seed_users import asegurar_usuarios_iniciales
asegurar_usuarios_iniciales()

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
    ahora_col = dt.now(ZONA_COLOMBIA).strftime("%Y-%m-%d %H:%M:%S")
    usuario_log = usuario_override or st.session_state.get("usuario_actual") or "ANONIMO"
    rol_log = rol_override or st.session_state.get("rol_usuario") or "SIN_ROL" 
    detalle_completo = f"{detalle} | NUNC: {nunc_afectado}" if nunc_afectado else str(detalle)

    conn = sqlite3.connect("sigec_homicidios.db")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS auditoria_logs (
            id INTEGER PRIMARY KEY  AUTOINCREMENT,
            fecha_hora TEXT,
            usuario TEXT,
            rol TEXT,
            accion TEXT,
            modulo TEXT,
            detalle TEXT
        )
        """
    )
    try:
        conn.execute("ALTER TABLE auditoria_logs ADD COLUMN modulo TEXT")
    except sqlite3.OperationalError:
        pass
    
    conn.execute(
        """
        INSERT INTO auditoria_logs (fecha_hora, usuario, rol, accion, modulo, detalle)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (  
           ahora_col,
            str(usuario_log),
            str(rol_log),
            str(accion),
            "SIGEC",
            detalle_completo,
        ),
    )
    conn.commit()
    conn.close()
    
# Configuración inicial de la página
st.set_page_config(
    page_title="SIGEC - Sistema de Registro de Homicidios", layout="wide"
)

st.markdown(
    """
    <style>
     /* Fondo general suave y limpio */
     .stApp {
       background: linear-gradient(180deg, #f4f7fb 0%, #eef2f7 100%);
     }
     /* Barra lateral con tono oscuro institucional */
     [data-testid="stSidebar"] {
       background-color: #0f2537;
     }
     [data-testid="stSidebar"] * {
       color: #f1f5f9 !important;
     }
     /* Tarjetas / contenedores de formularios */
     [data-testid="stForm"] {
       background-color: #ffffff;
       border: 1px solid #dbe4ee;
       border-radius: 12px;
       padding: 1.25rem;
       box-shadow: 0 4px 14px rgba(15, 37, 55, 0.05);
     }
     /* Botones principales */
     .stButton > button,
     [data-testid="stFormSubmitButton"] > button {
        background-color: #134e6f;
        color: #ffffff;
        border: none;
        border-radius: 8px;
        font-weight: 600;
        padding: 0.5rem 1.1rem;
     }
     .stButton > button:hover,
     [data-testid="stFormSubmitButton"] > button:hover {
       background-color: #0c354c;
       color: #ffffff;
     }
    </style>
    """,
    unsafe_allow_html=True,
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
    identificador = (username_input or "").strip().lower()
    password = (password_input or "").strip()

    if not identificador or not password:
        return None, None

    try:
        db = SessionLocal()
        try:
            usuario_db = (
                db.query(models.Usuario)
                .filter(models.Usuario.correo == identificador)
                .first()
            )
            if usuario_db and verify_password(password, usuario_db.password_hash):
                rol_asignado = str(usuario_db.rol or "lector").strip()

                # Reglas explícitas de roles por usuario
                if identificador == {"oscar.ortiz", "visitante"}:
                    rol_asignado = "lector"
                elif identificador in {"carlos.villada", "mauricio.otalora"}:
                    rol_asignado = "editor"
                elif identificador == "orlando.luna":
                    rol_asignado = "Administrador del Sistema"
                elif identificador in { 
                    "ubic.pitalito",
                    "ubic.baraya",
                    "ubic.campoalegre",
                    "ubic.garzon",
                    "comision,guadalupe",
                    "ubic.la_plata",
                    "comision.yaguara",
                }:
                    rol_asignado = "investigador_emp"

                nombre_base = (usuario_db.nombre_completo or usuario_db.correo).strip()
                correo_funcionario = (usuario_db.correo or "").strip()
                etiqueta_funcionario = (
                    f"{nombre_base} ({correo_funcionario})"
                    if correo_funcionario
                    else nombre_base
                )
                return etiqueta_funcionario, rol_asignado

            return None, None
        finally:
            db.close()
    except Exception as e:
        print(f"Error en autenticación: {e}")
        return None, None

# ==========================================
# 0. CONTROL DE ACCESO (LOGIN)
# ==========================================

JURISDICCION_POR_USUARIO = {
    "ubic.pitalito": [
        "ISNOS",
        "OPORAPA",
        "PALESTINA",
        "PITALITO",
        "SAN AGUSTIN",
        "SALADOBLANCO",
    ],
    "ubic.baraya": [
        "BARAYA",
        "COLOMBIA",
        "TELLO",
        "VILLAVIEJA",
    ],
    "ubic.campoalegre": [
        "ALGECIRAS",
        "CAMPOALEGRE",
        "HOBO",
    ],
    "ubic.garzon": [
        "AGRADO",
        "GARZÓN",
        "GIGANTE",
        "PITAL",
        "TARQUI",
    ],
    "comision.guadalupe": [
        "ACEVEDO",
        "ALTAMIRA",
        "ELIAS",
        "GUADALUPE",
        "SUAZA",
        "TIMANÁ",
    ],
    "ubic.la_plata": [
        "NATAGA",
        "LA ARGENTINA",
        "LA PLATA",
        "TESALIA",
        "PAICOL",
    ],
      "comision.yaguara": [
        "IQUIRA",
        "SANTA MARÍA",
        "TERUEL",
        "YAGUARÁ",
    ],
}
if not st.session_state["autenticado"]:
    st.title("🔒 Control de Acceso: SIGEC-H")
    st.subheader("Ingrese sus credenciales de usuario")
    with st.form("form_login"):
        user_in = st.text_input(
            "Usuario:", placeholder="Ej: oscar.ortiz / carlos.villada / orlando.luna / mauricio.otalota / visitante"
        ).strip()
        pass_in = st.text_input("Contraseña:", type="password").strip()
        btn_login = st.form_submit_button("Ingresar", type="primary")
        if btn_login:
            usuario_valido, rol = autenticar_usuario(user_in, pass_in)
            if usuario_valido:
                st.session_state["autenticado"] = True
                st.session_state["usuario_actual"] = usuario_valido
                st.session_state["rol_usuario"] = rol
                st.session_state["municipios_jurisdiccion"] = JURISDICCION_POR_USUARIO.get(
                    user_in.strip().lower(),[]
                )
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

    rol_actual = st.session_state.get("rol_usuario")
    if rol_actual == "investigador_emp":
        opciones_menu = ["Editar / Modificar Caso"]
    elif es_lector:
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
        st.session_state["municipios_juridiccion"] = []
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
            key=f"num_victimas_form_{sufijo_k}",
        )
        fecha_hechos = st.date_input(
            "Fecha de los hechos:", value=None, key=f"fecha_hechos_{sufijo_k}"
        )
        mes = st.selectbox(
            "Mes:",
            [
                "ENERO",
                "FEBRERO",
                "MARZO",
                "ABRIL",
                "MAYO",
                "JUNIO",
                "JULIO",
                "AGOSTO",
                "SEPTIEMBRE",
                "OCTUBRE",
                "NOVIEMBRE",
                "DICIEMBRE",
            ],
            index=None,
            placeholder="Seleccione mes...",
            key=f"mes_{sufijo_k}",
        )
    with c2:
        hora_hechos = st.time_input(
            "Hora de los hechos:", value=None, key=f"hora_hechos_{sufijo_k}"
        )
        distrito = st.selectbox(
            "Distrito:",
            list(DISTRITOS_MUNICIPIOS.keys()),
            index=None,
            placeholder="Seleccione distrito...",
            key=f"distrito_{sufijo_k}",
        )
        opciones_mun = DISTRITOS_MUNICIPIOS[distrito] if distrito else []
        municipio = st.selectbox(
            "Municipio:",
            opciones_mun,
            index=None,
            placeholder="Seleccione municipio...",
            key=f"municipio_{sufijo_k}",
        )
        vereda = st.text_input(
            "Vereda:",
            placeholder="Ej: El Caguán (si aplica)",
            key=f"vereda_{sufijo_k}",
        )
        barrio = st.text_input(
            "Barrio:", placeholder="Ej: Las Granjas", key=f"barrio_{sufijo_k}"
        )
    with c3:
        zona = st.selectbox(
            "Zona R-U:",
            ["RURAL", "URBANA"],
            index=None,
            placeholder="Seleccione zona...",
            key=f"zona_{sufijo_k}",
        )
        tipo_lugar = st.selectbox(
            "Tipo Lugar:",
            [
                "ESTABLECIMIENTO PÚBLICO",
                "VÍA PÚBLICA - TERCIARIA",
                "LOTE BALDIO",
                "VIVIENDA",
                "PARQUE",
                "VÍA - RUTA 45",
                "BODEGA",
                "RIO",
                "ZONA DESPOBLADA",
                "VÍA PÚBLICA",
                "VIVIENDA - FINCA",
            ],
            index=None,
            placeholder="Seleccione lugar...",
            key=f"tipo_lugar_{sufijo_k}",
        )
        st.markdown(
            "💡 **Coordenadas:** Ingrese únicamente valores numéricos decimales. Ejemplo: Latitud `4.532100`, Longitud `-75.678900`."
        )
        latitud = st.number_input(
            "Coordenadas (Latitud Decimal):",
            format="%.6f",
            value=None,
            placeholder="Ej: 4.532100",
            key=f"latitud_{sufijo_k}",
        )
        longitud = st.number_input(
            "Coordenadas (Longitud Decimal):",
            format="%.6f",
            value=None,
            placeholder="Ej: -75.678900",
            key=f"longitud_{sufijo_k}",
        )
        consecutivo_siedco = st.number_input(
            "Consecutivo SIEDCO (Solo números):",
            min_value=0,
            step=1,
            value=None,
            placeholder="Ej: 102938",
            key=f"consecutivo_siedco_{sufijo_k}",
        )

    c1_2, c2_2, c3_2 = st.columns(3)
    with c1_2:
        semana = st.text_input(
            "Semana (Solo números):",
            placeholder="Ej: 34",
            key=f"semana_{sufijo_k}",
        )
        if semana and not semana.isdigit():
            st.caption("⚠️ Ingrese únicamente números en el campo Semana.")
    with c2_2:
        turno_vigilancia = st.selectbox(
            "Turno de vigilancia:",
            ["PRIMERO", "SEGUNDO", "TERCERO", "CUARTO - 1"],
            index=None,
            placeholder="Seleccione turno...",
            key=f"turno_vigilancia_{sufijo_k}",
        )
    with c3_2:
        dia_semana = st.selectbox(
            "Día:",
            [
                "LUNES",
                "MARTES",
                "MIÉRCOLES",
                "JUEVES",
                "VIERNES",
                "SÁBADO",
                "DOMINGO",
            ],
            index=None,
            placeholder="Seleccione día...",
            key=f"dia_semana_{sufijo_k}",
        )

    st.markdown("---")
    st.subheader("2. Modalidad, Causa y Arma")
    col_m1, col_m2 = st.columns(2)
    with col_m1:
        modalidad = st.selectbox(
            "Modalidad:",
            list(MODALIDAD_CAUSAS.keys()),
            index=None,
            placeholder="Seleccione modalidad...",
            key=f"modalidad_{sufijo_k}",
        )
        opciones_causas = MODALIDAD_CAUSAS[modalidad] if modalidad else []
        causa = st.selectbox(
            "Causa:",
            opciones_causas,
            index=None,
            placeholder="Seleccione causa...",
            key=f"causa_{sufijo_k}",
        )
    with col_m2:
        arma_utilizada = st.selectbox(
            "Arma Utilizada:",
            [
                "ARMA DE FUEGO",
                "CORTOPUNZANTE",
                "CORTOCONTUNDENTE",
                "CONTUNDENTE",
                "EXPLOSIVOS",
                "POR ESTABLECER",
            ],
            index=None,
            placeholder="Seleccione arma...",
            key=f"arma_utilizada_{sufijo_k}",
        )

    st.markdown("---")
    st.subheader("🩸 Registro de Víctimas")
    num_victimas = st.number_input(
        "¿Cuántas víctimas están vinculadas a este caso?",
        min_value=1,
        max_value=10,
        value=int(num_victimas_cabecera) if num_victimas_cabecera else 1,
        step=1,
        key=f"num_victimas_{sufijo_k}",
    )

    datos_victimas_lista = []
    for v in range(int(num_victimas or 1)):
        titulo_victima = f"👤 Datos de la Víctima #{v+1}" + (
            " (Principal)" if v == 0 else ""
        )
        with st.expander(titulo_victima, expanded=(v == 0)):
            cv1, cv2, cv3 = st.columns(3)
            with cv1:
                v_nombre = st.text_input(
                    "Nombre Completo:",
                    placeholder="Ej: Pedro José Pérez",
                    key=f"v_nom_{v}_{sufijo_k}",
                )
                v_sexo = st.selectbox(
                    "Sexo:",
                    ["MASCULINO", "FEMENINO", "DIVERSO"],
                    index=None,
                    placeholder="Seleccione...",
                    key=f"v_sex_{v}_{sufijo_k}",
                )
                v_actor = st.selectbox(
                    "Actor Criminal:",
                    ["SI", "NO"],
                    index=None,
                    placeholder="Seleccione...",
                    key=f"v_act_{v}_{sufijo_k}",
                )
                v_connotacion = st.selectbox(
                    "Connotación y Calidad:",
                    [
                        "CAMPESINO",
                        "CONSUMIDOR SPA",
                        "DEFENSOR DDHH",
                        "LIDER SOCIAL",
                        "NO APLICA",
                        "OTRO",
                    ],
                    index=None,
                    placeholder="Seleccione...",
                    key=f"v_con_{v}_{sufijo_k}",
                )
            with cv2:
                v_tipo_doc = st.selectbox(
                    "Tipo Documento:",
                    ["SIN IDENTIFICAR", "CC", "CE", "PA", "TI", "PEP", "PPT"],
                    index=None,
                    placeholder="Seleccione...",
                    key=f"v_tdoc_{v}_{sufijo_k}",
                )
                v_num_doc = st.text_input(
                    "Número Documento (Solo números):",
                    placeholder="Ej: 1075123456",
                    key=f"v_ndoc_{v}_{sufijo_k}",
                )
                if v_num_doc and not v_num_doc.isdigit():
                    st.caption("⚠️ Ingrese únicamente dígitos numéricos.")

                v_pais = st.selectbox(
                    "País de Origen:",
                    PAISES,
                    index=None,
                    placeholder="Seleccione...",
                    key=f"v_pais_{v}_{sufijo_k}",
                )
                v_edad = st.number_input(
                    "Edad (Años):",
                    min_value=0,
                    max_value=120,
                    step=1,
                    value=None,
                    placeholder="Ej: 35",
                    key=f"v_edad_{v}_{sufijo_k}",
                )
            with cv3:
                v_alias = st.text_input(
                    "Alias Víctima:",
                    placeholder="Ej: El Caleño (si aplica)",
                    key=f"v_alias_{v}_{sufijo_k}",
                )
                v_ocupacion = st.selectbox(
                    "Ocupación:",
                    OCUPACIONES,
                    index=None,
                    placeholder="Seleccione...",
                    key=f"v_ocup_{v}_{sufijo_k}",
                )
                v_spoa = st.selectbox(
                    "Anotaciones SPOA:",
                    ["SI", "NO"],
                    index=None,
                    placeholder="Seleccione...",
                    key=f"v_spoa_{v}_{sufijo_k}",
                )
                v_grupo = st.selectbox(
                    "Grupo Pertenece:",
                    ["NO APLICA", "GAO-R", "GDCO", "GDO", "OTRO"],
                    index=None,
                    placeholder="Seleccione...",
                    key=f"v_grup_{v}_{sufijo_k}",
                )

            datos_victimas_lista.append(
                {
                    "nombre": v_nombre or "SIN DATO",
                    "tipo_doc": v_tipo_doc or "SIN DATO",
                    "num_doc": v_num_doc or "SIN DATO",
                    "alias": v_alias or "SIN ALIAS",
                    "sexo": v_sexo or "POR ESTABLECER",
                    "edad": v_edad or 0,
                    "pais": v_pais or "COLOMBIA",
                    "ocupacion": v_ocupacion or "OTRO",
                    "actor": v_actor or "NO",
                    "connotacion": v_connotacion or "NO APLICA",
                    "spoa": v_spoa or "NO",
                    "grupo": v_grupo or "NO APLICA",
                }
            )

    st.markdown("---")
    st.subheader("4. Datos de la Investigación")
    ci1, ci2 = st.columns(2)
    with ci1:
        caso_priorizado = st.selectbox(
            "Caso priorizado FGN:",
            ["SI", "NO"],
            index=None,
            placeholder="Seleccione...",
            key=f"caso_priorizado_{sufijo_k}",
        )
        noticia_criminal = st.text_input(
            "Noticia Criminal (Solo 21 números):",
            placeholder="Ej: 410016000582202600123",
            max_chars=21,
            key=f"noticia_criminal_{sufijo_k}",
        )
        if noticia_criminal and not noticia_criminal.isdigit():
            st.caption(
                "⚠️ La Noticia Criminal debe contener únicamente números."
            )

        fiscalia = st.text_input(
            "FISCALIA:",
            placeholder="Ej: FISCALÍA 12 SECCIONAL NEIVA",
            key=f"fiscalia_{sufijo_k}",
        )

        inv_seleccionado = st.selectbox(
            "Investigador Asignado:",
            INVESTIGADORES,
            index=None,
            placeholder="Seleccione investigador...",
            key=f"inv_seleccionado_{sufijo_k}",
        )

        if inv_seleccionado == "OTROS INVESTIGADORES":
            inv_asignado = st.text_input(
                "Escriba el nombre del investigador:",
                placeholder="Ej: IT. PEDRO PÉREZ",
                key=f"inv_otro_{sufijo_k}",
            )
        else:
            inv_asignado = inv_seleccionado

        estado_caso = st.selectbox(
            "Estado del caso:",
            ["ESCLARECIDO", "EN AVERIGUACION"],
            index=None,
            placeholder="Seleccione estado...",
            key=f"estado_caso_{sufijo_k}",
        )
    with ci2:
        avance_investigacion = st.selectbox(
            "Avance Investigación:",
            [
                "RESUELTO",
                "SIN AVANCE",
                "SOLICITUD O. CAPT",
                "FLAGRANCIA SIJIN",
                "FLGRANCIA MESOPT",
                "SIN CAPTURA",
                "VOCACION DE EXITO",
                "IMPUTACIÓN",
                "PRECLUSIÓN POR MUERTE DEL INDICIADO",
            ],
            index=None,
            placeholder="Seleccione avance...",
            key=f"avance_investigacion_{sufijo_k}",
        )
        policia_judicial = st.selectbox(
            "Policía Judicial:",
            ["SIJIN", "CTI", "GAULA", "SETRA", "SEPRO"],
            index=None,
            placeholder="Seleccione institución...",
            key=f"policia_judicial_{sufijo_k}",
        )
        organismo_judicializa = st.selectbox(
            "Organismo que judicializa:",
            ["NO APLICA", "SIJIN", "CTI", "MESOPT", "SIJIN-CTI", "CTI-SIJIN"],
            index=None,
            placeholder="Seleccione...",
            key=f"organismo_judicializa_{sufijo_k}",
        )
        medida_aseguramiento = st.selectbox(
            "Medida de aseguramiento:",
            [
                "NO APLICA",
                "INTRAMURAL",
                "DOMICILIARIA",
                "LIBERTAD",
                "PENDIENTE POR MEDIDA",
            ],
            index=None,
            placeholder="Seleccione medida...",
            key=f"medida_aseguramiento_{sufijo_k}",
        )
    sintesis = st.text_area(
        "Síntesis del caso:",
        placeholder="Describa brevemente las circunstancias de modo, tiempo y lugar...",
        key=f"sintesis_{sufijo_k}",
    )

    st.markdown("---")
    st.subheader("👥 Registro de Indiciados / Agresores")
    num_indiciados = st.number_input(
        "¿Cuántos indiciados/implicados están vinculados a este caso?",
        min_value=1,
        max_value=10,
        value=1,
        step=1,
        key=f"num_indiciados_{sufijo_k}",
    )

    datos_indiciados_lista = []
    foto_rutas_lista = []

    for i in range(int(num_indiciados or 1)):
        with st.expander(
            f"📌 Datos del Indiciado #{i+1}", expanded=(i == 0)
        ):
            col1, col2, col3 = st.columns(3)
            with col1:
                nombre_ind = st.text_input(
                    "Nombre Completo:",
                    placeholder="Ej: Juan Carlos Pérez",
                    key=f"nombre_ind_{i}_{sufijo_k}",
                )
                alias_ind = st.text_input(
                    "Alias / Apodo:",
                    placeholder="Ej: El Chino",
                    key=f"alias_ind_{i}_{sufijo_k}",
                )
                tipo_doc_ind = st.selectbox(
                    "Tipo Documento:",
                    ["SIN IDENTIFICAR", "CC", "CE", "PA", "TI", "PEP", "PPT"],
                    index=None,
                    placeholder="Seleccione...",
                    key=f"tdoc_ind_{i}_{sufijo_k}",
                )
            with col2:
                num_doc_ind = st.text_input(
                    "Número Documento (Solo números):",
                    placeholder="Ej: 12345678",
                    key=f"ndoc_ind_{i}_{sufijo_k}",
                )
                if num_doc_ind and not num_doc_ind.isdigit():
                    st.caption("⚠️ Ingrese solo números.")

                edad_ind = st.number_input(
                    "Edad (Años):",
                    min_value=0,
                    max_value=120,
                    value=None,
                    placeholder="Ej: 28",
                    key=f"edad_ind_{i}_{sufijo_k}",
                )
                sexo_ind = st.selectbox(
                    "Sexo:",
                    ["MASCULINO", "FEMENINO", "POR ESTABLECER"],
                    index=None,
                    placeholder="Seleccione...",
                    key=f"sexo_ind_{i}_{sufijo_k}",
                )
            with col3:
                capturado = st.selectbox(
                    "¿Capturado?:",
                    ["SI", "NO", "POR ESTABLECER"],
                    index=None,
                    placeholder="Seleccione...",
                    key=f"cap_ind_{i}_{sufijo_k}",
                )
                alias_org = st.text_input(
                    "Estructura / Banda:",
                    placeholder="Ej: Los Flacos / Ninguna",
                    key=f"org_ind_{i}_{sufijo_k}",
                )
                foto_ind = st.file_uploader(
                    f"📷 Fotografía Indiciado #{i+1}:",
                    type=["jpg", "jpeg", "png"],
                    key=f"foto_ind_{i}_{sufijo_k}",
                )

            ruta_foto = "SIN FOTO"
            if foto_ind is not None:
                ext = os.path.splitext(foto_ind.name)[1].lower() or ".jpg"
                nombre_foto = f"indiciado_{nro_sistema}_{i+1}_{uuid.uuid4().hex[:8]}{ext}"
                mime = foto_ind.type or "image/jpeg"
                url_base = st.secrets.get("SUPABASE_URL", os.getenv("SUPABASE_URL", "")).rstrip("/")
                api_key = st.secrets.get("SUPABASE_KEY", os.getenv("SUPABASE_KEY", ""))
                bucket = st.secrets.get("SUPABASE_BUCKET", os.getenv("SUPABASE_BUCKET", "fotos-homicidios"))
                endpoint = f"{url_base}/storage/v1/object/{bucket}/{nombre_foto}"
                headers = {
                    "Authorization": f"Bearer {api_key}",
                    "apikey": api_key,
                    "Content-Type": mime,
                    "x-upsert": "true",
                }
                resp = requests.post(endpoint, headers=headers, data=foto_ind.getvalue(), timeout=20)
                if resp.status_code not in (200, 201):
                    raise RuntimeError(f"Error al subir foto ({resp.status_code}): {resp.text}")
                ruta_foto = f"{bucket}/{nombre_foto}"

            foto_rutas_lista.append(ruta_foto)

            info_ind = (
                f"[{i+1}] {nombre_ind or 'DESCONOCIDO'} (Alias: {alias_ind or 'S/A'}, "
                f"Doc: {tipo_doc_ind or 'S/D'} {num_doc_ind or ''}, {edad_ind or 'S/E'} años, "
                f"Capturado: {capturado or 'NO'}, Banda: {alias_org or 'NINGUNA'})"
            )
            datos_indiciados_lista.append(info_ind)

    # ==========================================
    # 5. RESULTADOS OPERATIVOS Y EVIDENCIAS
    # ==========================================
    st.markdown("---")
    st.subheader("5. Resultados Operativos y Evidencias (EMP)")

    c1, c2 = st.columns(2)
    with c1:
        total_oc_obtenidas = st.number_input(
            "Total O.C Obtenidas (Solo números):",
            min_value=0,
            step=1,
            value=None,
            placeholder="Ej: 2",
            key=f"total_oc_{sufijo_k}",
        )
        oc_pendientes = st.number_input(
            "O.C pendientes por materializar (Solo números):",
            min_value=0,
            step=1,
            value=None,
            placeholder="Ej: 1",
            key=f"oc_pendientes_{sufijo_k}",
        )
        capturados_flagrancia = st.number_input(
            "Personas Capturadas en Flagrancia (Solo números):",
            min_value=0,
            step=1,
            value=None,
            placeholder="Ej: 0",
            key=f"cap_flagrancia_{sufijo_k}",
        )
        capturados_oc = st.number_input(
            "Personas Capturadas - O.C Materializadas (Solo números):",
            min_value=0,
            step=1,
            value=None,
            placeholder="Ej: 1",
            key=f"cap_oc_{sufijo_k}",
        )

    with c2:
        emp_recolectados = st.text_area(
            "EMP Recolectados en el lugar de los hechos:",
            placeholder="Ej: Vainilla cal. 9mm marca Indumil, prendas con lago hemático...",
            key=f"emp_recolectados_{sufijo_k}",
        )
        evidencia_inml = st.text_area(
            "Evidencia recolectada por INML - Necropsia:",
            placeholder="Ej: Proyectil extraído del tórax...",
            key=f"evidencia_inml_{sufijo_k}",
        )
        evidencia_balistica = st.selectbox(
            "Caso con evidencia balística:",
            ["NO APLICA", "SI", "NO"],
            index=None,
            placeholder="Seleccione...",
            key=f"evidencia_balistica_{sufijo_k}",
        )
        tipo_evidencia_balistica = st.selectbox(
            "Tipo de evidencia balística:",
            [
                "NO APLICA",
                "VAINILLAS",
                "ARMA DE FUEGO",
                "PROYECTILES",
                "MUNICIÓN",
                "ENCAMISADOS",
                "FRAGMENTOS",
            ],
            index=None,
            placeholder="Seleccione...",
            key=f"tipo_evidencia_balistica_{sufijo_k}",
        )
        balistica_apta_cotejo = st.selectbox(
            "Evidencia balística apta para cotejo:",
            ["NO APLICA", "SI", "NO"],
            index=None,
            placeholder="Seleccione...",
            key=f"balistica_apta_cotejo_{sufijo_k}",
        )

    # ==========================================
    # 6. GEPOL - SOLICITUD INSERCIÓN SUCOBA
    # ==========================================
    st.markdown("---")
    st.subheader("6. GEPOL - Solicitud Inserción SUCOBA")

    cg1, cg2 = st.columns(2)
    with cg1:
        nro_opj = st.text_input(
            "NRO OPJ:", placeholder="Ej: OPJ-2026-0891", key=f"nro_opj_{sufijo_k}"
        )
        fecha_asignacion = st.date_input(
            "FECHA ASIGNACION:", value=None, key=f"fecha_asignacion_{sufijo_k}"
        )
        dias_plazo = st.number_input(
            "DÍAS (Plazo de asignación - Solo números):",
            min_value=0,
            step=1,
            value=None,
            placeholder="Ej: 30",
            key=f"dias_plazo_{sufijo_k}",
        )

    with cg2:
        if fecha_asignacion and dias_plazo:
            fecha_vencimiento = fecha_asignacion + timedelta(
                days=int(dias_plazo)
            )
            st.date_input(
                "FECHA VENCIMIENTO (Calculada):",
                value=fecha_vencimiento,
                disabled=True,
                key=f"fecha_vencimiento_{sufijo_k}",
            )

            hoy = dt.today().date()
            dias_restantes = (fecha_vencimiento - hoy).days

            if dias_restantes < 0:
                st.error(
                    f"🚨 **¡CASO VENCIDO!** Se venció hace {abs(dias_restantes)} día(s)."
                )
            elif dias_restantes <= 3:
                st.warning(
                    f"⚠️ **¡ALERTA PRÓXIMO A VENCER!** Quedan solo {dias_restantes} día(s)."
                )
            else:
                st.success(
                    f"✅ **TIEMPO VIGENTE:** Quedan {dias_restantes} día(s) para el vencimiento."
                )
        else:
            st.info(
                "Ingrese la **Fecha de Asignación** y los **Días de Plazo** para calcular el vencimiento."
            )
            fecha_vencimiento = None

    # ==========================================
    # 7. GEPOL - INFORMACIÓN FINAL Y OBSERVACIONES
    # ==========================================
    st.markdown("---")
    st.subheader("7. GEPOL INF. FINAL Y OBSERVACIONES")

    cf1, cf2 = st.columns(2)
    with cf1:
        fecha_inf_final = st.date_input(
            "FECHA INF. FINAL:", value=None, key=f"fecha_inf_final_{sufijo_k}"
        )
        fecha_captura = st.date_input(
            "FECHA CAPTURA:", value=None, key=f"fecha_captura_{sufijo_k}"
        )

    with cf2:
        observaciones = st.text_area(
            "OBSERVACIONES:",
            placeholder="Notas adicionales o novedades del proceso...",
            height=120,
            key=f"observaciones_{sufijo_k}",
        )

    st.markdown("---")
    if st.button("💾 Guardar Registro de Caso", type="primary"):
        errores = []
        if fecha_hechos is None:
            errores.append(
                "Debe seleccionar la **Fecha de los Hechos** (Sección 1)."
            )
        nc_limpia = (noticia_criminal or "").strip()
        if not nc_limpia or not nc_limpia.isdigit():
            errores.append(
                "Debe ingresar una **Noticia Criminal** válida conteniendo únicamente números (Sección 4)."
            )

        if errores:
            st.error(
                "❌ **NO SE PUDO GUARDAR EL REGISTRO.** Por favor verifique los siguientes errores:"
            )
            for err in errores:
                st.write(f"- {err}")
        else:
            victimas_resumen = " | ".join(
                [
                    f"[{idx+1}] {v['nombre']} (Doc: {v['tipo_doc']} {v['num_doc']}, Alias: {v['alias']}, Edad: {v['edad']})"
                    for idx, v in enumerate(datos_victimas_lista)
                ]
            )
            indiciados_resumen = " | ".join(datos_indiciados_lista)
            fotos_resumen = " | ".join(foto_rutas_lista)

            v_principal = (
                datos_victimas_lista[0]
                if datos_victimas_lista
                else {
                    "nombre": "SIN DATO",
                    "tipo_doc": "SIN DATO",
                    "num_doc": "SIN DATO",
                    "alias": "SIN ALIAS",
                    "sexo": "POR ESTABLECER",
                    "edad": 0,
                    "pais": "COLOMBIA",
                    "ocupacion": "OTRO",
                    "actor": "NO",
                    "connotacion": "NO APLICA",
                    "spoa": "NO",
                    "grupo": "NO APLICA",
                }
            )

            db_guardado_exitoso = False
            try:
                db = SessionLocal()
                nuevo_homicidio = models.Homicidio(
                    extemporaneo=extemporaneo or "NO APLICA",
                    num_victimas=int(num_victimas or 1),
                    num_casos=int(num_casos or 1),
                    fecha_hechos=str(fecha_hechos) if fecha_hechos else None,
                    mes=mes or "",
                    hora=str(hora_hechos) if hora_hechos else None,
                    distrito=distrito or "",
                    municipio=municipio or "",
                    vereda=vereda or "",
                    barrio=barrio or "",
                    zona=zona or "",
                    tipo_lugar=tipo_lugar or "",
                    coordenada_lat=float(latitud or 0.0),
                    coordenada_lng=float(longitud or 0.0),
                    consecutivo_siedco=str(consecutivo_siedco or "0"),
                    semana=str(semana or ""),
                    turno_vigilancia=turno_vigilancia or "",
                    dia=dia_semana or "",
                    modalidad=modalidad or "",
                    causa=causa or "",
                    arma_utilizada=arma_utilizada or "",
                    actor_criminal=v_principal["actor"],
                    connotacion_victima=v_principal["connotacion"],
                    sexo=v_principal["sexo"],
                    victima_nombre=v_principal["nombre"],
                    tipo_doc_victima=v_principal["tipo_doc"],
                    num_doc_victima=v_principal["num_doc"],
                    pais_origen=v_principal["pais"],
                    edad_victima=int(v_principal["edad"] or 0),
                    alias_victima=v_principal["alias"],
                    ocupacion=v_principal["ocupacion"],
                    anotaciones_spoa=v_principal["spoa"],
                    grupo_pertenecia=v_principal["grupo"],
                    nunc=nc_limpia,
                    fiscalia=fiscalia or "",
                    investigador_asignado=inv_asignado or "",
                    estado_caso=estado_caso or "EN AVERIGUACION",
                    avance_investigacion=avance_investigacion or "SIN AVANCE",
                    policia_judicial=policia_judicial or "",
                    organismo_captura=organismo_judicializa or "NO APLICA",
                    medida_aseguramiento=medida_aseguramiento or "NO APLICA",
                    sintesis_hechos=sintesis or "",
                    indiciado_nombre=indiciados_resumen,
                    ruta_foto_indiciado=fotos_resumen,
                    total_oc_obtenidas=int(total_oc_obtenidas or 0),
                    oc_pendientes=int(oc_pendientes or 0),
                    capturados_flagrancia=int(capturados_flagrancia or 0),
                    capturados_oc=int(capturados_oc or 0),
                    emp_recolectados=emp_recolectados or "",
                    evidencia_inml=evidencia_inml or "",
                    evidencia_balistica=evidencia_balistica or "NO APLICA",
                    tipo_evidencia_balistica=tipo_evidencia_balistica or "NO APLICA",
                    balistica_apta_cotejo=balistica_apta_cotejo or "NO APLICA",
                    num_opj=nro_opj or "",
                    fecha_asignacion_gepol=str(fecha_asignacion) if fecha_asignacion else None,
                    dias_gepol=int(dias_plazo or 0),
                    fecha_vencimiento_gepol=str(fecha_vencimiento) if fecha_vencimiento else None,
                    fecha_informe_final=str(fecha_inf_final) if fecha_inf_final else None,
                    fecha_captura=str(fecha_captura) if fecha_captura else None,
                    observacion=observaciones or "",
                )
                db.add(nuevo_homicidio)
                db.commit()
                db_guardado_exitoso = True
            except Exception as e:
                if "db" in locals():
                    db.rollback()
                st.error(f"❌ Error al guardar en base de datos SQLite: {e}")
            finally:
                if "db" in locals():
                    db.close()

            if db_guardado_exitoso:
                registrar_auditoria(
                    "REGISTRO_CASO",
                    f"Creó caso Nro. {nro_sistema} | Municipio: {municipio or 'S/D'} | Víctima: {v_principal['nombre']}",
                    nunc_afectado=nc_limpia,
                )

                nuevo_registro = {
                    "Nro": nro_sistema,
                    "Extemporaneo": extemporaneo or "NO APLICA",
                    "Num Victimas": num_victimas or 1,
                    "Num Casos": num_casos or 1,
                    "Fecha Hechos": fecha_hechos,
                    "Mes": mes or "",
                    "Hora": hora_hechos,
                    "Distrito": distrito or "",
                    "Municipio": municipio or "",
                    "Vereda": vereda or "",
                    "Barrio": barrio or "",
                    "Zona": zona or "",
                    "Tipo Lugar": tipo_lugar or "",
                    "Latitud": latitud or 0.0,
                    "Longitud": longitud or 0.0,
                    "Consecutivo SIEDCO": consecutivo_siedco or 0,
                    "Semana": semana or "",
                    "Turno Vigilancia": turno_vigilancia or "",
                    "Dia": dia_semana or "",
                    "Modalidad": modalidad or "",
                    "Causa": causa or "",
                    "Arma Utilizada": arma_utilizada or "",
                    "Actor Criminal": v_principal["actor"],
                    "Connotacion Victima": v_principal["connotacion"],
                    "Sexo": v_principal["sexo"],
                    "Victima": v_principal["nombre"],
                    "Tipo Doc Victima": v_principal["tipo_doc"],
                    "Num Doc Victima": v_principal["num_doc"],
                    "Pais Origen": v_principal["pais"],
                    "Edad": v_principal["edad"],
                    "Alias Victima": v_principal["alias"],
                    "Ocupacion": v_principal["ocupacion"],
                    "Anotaciones en SPOA como indiciado": v_principal["spoa"],
                    "Grupo Pertenece": v_principal["grupo"],
                    "Victimas Resumen Completo": victimas_resumen,
                    "Caso Priorizado FGN": caso_priorizado or "NO",
                    "Noticia Criminal": nc_limpia,
                    "Fiscalia": fiscalia or "",
                    "Inv Asignado": inv_asignado or "",
                    "Estado Caso": estado_caso or "EN AVERIGUACION",
                    "Avance Investigacion": avance_investigacion or "SIN AVANCE",
                    "Policia Judicial": policia_judicial or "",
                    "organismo_judicializa": organismo_judicializa or "NO APLICA",
                    "medida_aseguramiento": medida_aseguramiento or "NO APLICA",
                    "Sintesis": sintesis or "",
                    "Indiciados Resumen": indiciados_resumen,
                    "Ruta Fotografia": fotos_resumen,
                    "Total O.C Obtenidas": total_oc_obtenidas or 0,
                    "O.C Pendientes Materializar": oc_pendientes or 0,
                    "Capturados Flagrancia": capturados_flagrancia or 0,
                    "Capturados O.C Materializadas": capturados_oc or 0,
                    "EMP Recolectados": emp_recolectados or "",
                    "Evidencia INML Necropsia": evidencia_inml or "",
                    "Caso Evidencia Balistica": evidencia_balistica or "NO APLICA",
                    "Tipo Evidencia Balistica": tipo_evidencia_balistica or "NO APLICA",
                    "Balistica Apta Cotejo": balistica_apta_cotejo or "NO APLICA",
                    "Nro OPJ": nro_opj or "",
                    "Fecha Asignacion": fecha_asignacion,
                    "Dias Plazo": dias_plazo or 0,
                    "Fecha Vencimiento": fecha_vencimiento,
                    "Fecha Inf Final": fecha_inf_final,
                    "Fecha Captura": fecha_captura,
                    "Observaciones": observaciones or "",
                }

                st.session_state["df_homicidios"] = pd.concat(
                    [
                        st.session_state["df_homicidios"],
                        pd.DataFrame([nuevo_registro]),
                    ],
                    ignore_index=True,
                )
                st.session_state["contador_nro"] += 1
                st.session_state["form_key_suffix"] += 1
                st.session_state["mensaje_exito"] = (
                    f"✅ **REGISTRO EXITOSO:** El caso Nro. {nro_sistema} con Noticia Criminal {nc_limpia} fue guardado correctamente."
                )
                st.rerun()

# ==========================================
# MÓDULO 2: CARGA MASIVA DE DATOS (EXCEL / CSV)
# ==========================================
elif opcion_menu == "📂 Carga Masiva (Excel/CSV)":
    if es_lector:
        st.error("⛔ Su rol de consulta no permite realizar cargas masivas.")
        st.stop()

    st.title("📥 Carga Masiva de Casos Existentes")
    st.write("Suba su archivo de Excel o CSV para integrarlo automáticamente.")
    archivo_subido = st.file_uploader(
        "Seleccione el archivo:", type=["xlsx", "xls", "csv"]
    )
    if archivo_subido is not None:
        try:
            if archivo_subido.name.endswith(".csv"):
                df_raw = pd.read_csv(archivo_subido, header=None)
            else:
                df_raw = pd.read_excel(archivo_subido, header=None)

            palabras_clave = [
                "MUNICIPIO",
                "MODALIDAD",
                "ESTADO",
                "FECHA",
                "ZONA",
                "BARRIO",
                "DELITO",
            ]
            fila_encabezado = 0
            for idx, row in df_raw.iterrows():
                row_str = " ".join(row.dropna().astype(str)).upper()
                if any(clave in row_str for clave in palabras_clave):
                    fila_encabezado = idx
                    break

            if archivo_subido.name.endswith(".csv"):
                df_nuevos = pd.read_csv(
                    archivo_subido, skiprows=fila_encabezado
                )
            else:
                df_nuevos = pd.read_excel(
                    archivo_subido, skiprows=fila_encabezado
                )

            df_nuevos = df_nuevos.loc[
                :, ~df_nuevos.columns.str.contains("^Unnamed", na=False)
            ]
            df_nuevos = df_nuevos.dropna(how="all")

            st.subheader("📋 Vista previa organizada")
            st.dataframe(df_nuevos.head(10), use_container_width=True)
            st.info(f"📊 Registros listos para procesar: `{len(df_nuevos)}`")

            col1, col2 = st.columns(2)
            with col1:
                if st.button("🚀 Confirmar e Importar Casos", type="primary"):
                    db_guardado_exitoso = False
                    try:
                        db = SessionLocal()
                        registros_insertados = 0

                        for _, row in df_nuevos.iterrows():
                            nuevo_homicidio = models.Homicidio(
                                extemporaneo=str(row.get("Extemporaneo", "NO APLICA")),
                                num_victimas=int(row.get("Num Victimas", 1)) if pd.notnull(row.get("Num Victimas")) else 1,
                                num_casos=int(row.get("Num Casos", 1)) if pd.notnull(row.get("Num Casos")) else 1,
                                fecha_hechos=str(row.get("Fecha Hechos", row.get("FECHA", ""))),
                                mes=str(row.get("Mes", "")),
                                hora=str(row.get("Hora", "")),
                                distrito=str(row.get("Distrito", "")),
                                municipio=str(row.get("Municipio", row.get("MUNICIPIO", ""))),
                                vereda=str(row.get("Vereda", "")),
                                barrio=str(row.get("Barrio", row.get("BARRIO", ""))),
                                zona=str(row.get("Zona", row.get("ZONA", ""))),
                                tipo_lugar=str(row.get("Tipo Lugar", "")),
                                consecutivo_siedco=str(row.get("Consecutivo SIEDCO", "0")),
                                semana=str(row.get("Semana", "")),
                                turno_vigilancia=str(row.get("Turno Vigilancia", "")),
                                dia=str(row.get("Dia", "")),
                                modalidad=str(row.get("Modalidad", row.get("MODALIDAD", ""))),
                                causa=str(row.get("Causa", "")),
                                arma_utilizada=str(row.get("Arma Utilizada", "")),
                                actor_criminal=str(row.get("Actor Criminal", "NO")),
                                connotacion_victima=str(row.get("Connotacion Victima", "NO APLICA")),
                                sexo=str(row.get("Sexo", "")),
                                victima_nombre=str(row.get("Victima", "SIN DATO")),
                                tipo_doc_victima=str(row.get("Tipo Doc Victima", "")),
                                num_doc_victima=str(row.get("Num Doc Victima", "")),
                                pais_origen=str(row.get("Pais Origen", "COLOMBIA")),
                                edad_victima=int(row.get("Edad", 0)) if pd.notnull(row.get("Edad")) else 0,
                                alias_victima=str(row.get("Alias Victima", "SIN ALIAS")),
                                ocupacion=str(row.get("Ocupacion", "OTRO")),
                                anotaciones_spoa=str(row.get("Anotaciones en SPOA como indiciado", "NO")),
                                grupo_pertenecia=str(row.get("Grupo Pertenece", "NO APLICA")),
                                nunc=str(row.get("Noticia Criminal", row.get("NUNC", ""))),
                                fiscalia=str(row.get("Fiscalia", "")),
                                investigador_asignado=str(row.get("Inv Asignado", "")),
                                estado_caso=str(row.get("Estado Caso", row.get("ESTADO", "EN AVERIGUACION"))),
                                avance_investigacion=str(row.get("Avance Investigacion", "SIN AVANCE")),
                                policia_judicial=str(row.get("Policia Judicial", "")),
                                organismo_captura=str(row.get("organismo_judicializa", "NO APLICA")),
                                medida_aseguramiento=str(row.get("medida_aseguramiento", "NO APLICA")),
                                sintesis_hechos=str(row.get("Sintesis", "")),
                                indiciado_nombre=str(row.get("Indiciados Resumen", "")),
                                ruta_foto_indiciado=str(row.get("Ruta Fotografia", "")),
                                observacion=str(row.get("Observaciones", "")),
                            )
                            db.add(nuevo_homicidio)
                            registros_insertados += 1

                        db.commit()
                        db_guardado_exitoso = True
                    except Exception as ex:
                        if "db" in locals():
                            db.rollback()
                        st.error(f"❌ Error al guardar en SQLite: {ex}")
                    finally:
                        if "db" in locals():
                            db.close()

                    if db_guardado_exitoso:
                        registrar_auditoria(
                            "CARGA_MASIVA",
                            f"Importó {registros_insertados} casos desde archivo: {archivo_subido.name}",
                            nunc_afectado="MASIVO",
                        )
                        st.session_state.pop("df_homicidios", None)
                        st.success(f"🎉 *REGISTRO EXITOSO:* Se han importado {registros_insertados} casos permanentemente a la Base de Datos.")
                        st.balloons()
            with col2:
                if st.button("🗑️ Cancelar y Limpiar Todo"):
                    st.session_state["df_homicidios"] = pd.DataFrame()
                    st.warning("⚠️ Memoria restablecida.")
                    st.rerun()
        except Exception as e:
            st.error(
                f"❌ **NO SE PUDO CARGAR EL ARCHIVO.** Error detallado: {e}"
            )

# =================================================================
# MÓDULO: EDITAR / MODIFICAR CASO (TODAS LAS CASILLAS HABILITADAS)
# =================================================================
elif  opcion_menu == "Editar / Modificar Caso":
    if es_lector:
        st.error("⛔ Su rol de consulta no permite modificar casos.")
        st.stop()

    st.title("✏️ Edición Completa de Casos")

    db = SessionLocal()
    casos = db.query(models.Homicidio).all()
    es_investigador_emp = st.session_state.get("rol_usuario") == "investigador_emp"
    if es_investigador_emp:
        muni_permitidos = {
            m.strip().upper()
            for m in st.session_state.get("municipios_jurisdiccion", [])
        }
        casos = [
            c for c in casos
            if (getattr(c, "municipio", "") or "").strip().upper() in muni_permitidos
        ]
        filtro_nunc = st.text_input(
            "Buscar por Noticia Criminal (NUNC):",
            placeholder="Escriba el NUNC o parte del número...",
            key="filtro_nunc_emp",
        ).strip().lower()
        if filtro_nunc:
            casos = [
                c for c in casos
                if filtro_nunc in str(getattr(c, "nunc", "") or "").lower()
            ]
            
    if not casos:
        st.info("No hay registros guardados en la base de datos para editar.")
        db.close()
    else:
        dict_casos = {
            f"{c.nunc} - {c.victima_nombre} ({c.fecha_hechos}) [ID {c.id}]": c.id
            for c in casos
        }
        opcion_sel = st.selectbox(
            "Seleccione el caso que desea modificar:",
            ["Seleccione..."] + list(dict_casos.keys()),
        )

        if opcion_sel != "Seleccione...":
            caso_id = dict_casos[opcion_sel]
            caso_db = (
                db.query(models.Homicidio)
                .filter(models.Homicidio.id == caso_id)
                .first()
            )

            with st.form("form_edicion_completa", clear_on_submit=False):
                st.subheader(
                    f"1. Ubicación, Fecha y Tiempo — NUNC: {caso_db.nunc}"
                )
                u1, u2, u3 = st.columns(3)
                with u1:
                    opts_ext = [
                        "NO APLICA",
                        "DECESO HOSPITALARIO",
                        "MESA DE VALIDACIÓN",
                    ]
                    n_ext = st.selectbox(
                        "Extemporáneo",
                        opts_ext,
                        index=_idx_o_cero(opts_ext, caso_db.extemporaneo),
                    )
                    n_num_casos = st.number_input(
                        "Número de Casos",
                        min_value=1,
                        step=1,
                        value=int(caso_db.num_casos or 1),
                    )
                    n_num_vic = st.number_input(
                        "Número de Víctimas",
                        min_value=1,
                        step=1,
                        value=int(caso_db.num_victimas or 1),
                    )
                    n_fecha = st.date_input(
                        "Fecha de los hechos",
                        value=_parse_fecha(caso_db.fecha_hechos),
                    )
                    opts_mes = [
                        "",
                        "ENERO",
                        "FEBRERO",
                        "MARZO",
                        "ABRIL",
                        "MAYO",
                        "JUNIO",
                        "JULIO",
                        "AGOSTO",
                        "SEPTIEMBRE",
                        "OCTUBRE",
                        "NOVIEMBRE",
                        "DICIEMBRE",
                    ]
                    n_mes = st.selectbox(
                        "Mes", opts_mes, index=_idx_o_cero(opts_mes, caso_db.mes)
                    )
                with u2:
                    n_hora = st.time_input(
                        "Hora de los hechos", value=_parse_hora(caso_db.hora)
                    )
                    opts_dist = [""] + list(DISTRITOS_MUNICIPIOS.keys())
                    n_dist = st.selectbox(
                        "Distrito",
                        opts_dist,
                        index=_idx_o_cero(opts_dist, caso_db.distrito),
                    )
                    opts_muni = [""] + TODOS_MUNICIPIOS
                    n_muni = st.selectbox(
                        "Municipio",
                        opts_muni,
                        index=_idx_o_cero(opts_muni, caso_db.municipio),
                    )
                    n_vereda = st.text_input(
                        "Vereda", value=caso_db.vereda or ""
                    )
                    n_barrio = st.text_input(
                        "Barrio", value=caso_db.barrio or ""
                    )
                with u3:
                    opts_zona = ["", "RURAL", "URBANA"]
                    n_zona = st.selectbox(
                        "Zona R-U",
                        opts_zona,
                        index=_idx_o_cero(opts_zona, caso_db.zona),
                    )
                    opts_lugar = [
                        "",
                        "ESTABLECIMIENTO PÚBLICO",
                        "VÍA PÚBLICA - TERCIARIA",
                        "LOTE BALDIO",
                        "VIVIENDA",
                        "PARQUE",
                        "VÍA - RUTA 45",
                        "BODEGA",
                        "RIO",
                        "ZONA DESPOBLADA",
                        "VÍA PÚBLICA",
                        "VIVIENDA - FINCA",
                    ]
                    n_lugar = st.selectbox(
                        "Tipo Lugar",
                        opts_lugar,
                        index=_idx_o_cero(opts_lugar, caso_db.tipo_lugar),
                    )
                    n_lat = st.number_input(
                        "Latitud Decimal",
                        format="%.6f",
                        value=float(caso_db.coordenada_lat or 0.0),
                    )
                    n_lng = st.number_input(
                        "Longitud Decimal",
                        format="%.6f",
                        value=float(caso_db.coordenada_lng or 0.0),
                    )
                    n_siedco = st.text_input(
                        "Consecutivo SIEDCO",
                        value=str(caso_db.consecutivo_siedco or ""),
                    )

                u4, u5, u6 = st.columns(3)
                with u4:
                    n_semana = st.text_input(
                        "Semana", value=str(caso_db.semana or "")
                    )
                with u5:
                    opts_turno = [
                        "",
                        "PRIMERO",
                        "SEGUNDO",
                        "TERCERO",
                        "CUARTO - 1",
                    ]
                    n_turno = st.selectbox(
                        "Turno de vigilancia",
                        opts_turno,
                        index=_idx_o_cero(opts_turno, caso_db.turno_vigilancia),
                    )
                with u6:
                    opts_dia = [
                        "",
                        "LUNES",
                        "MARTES",
                        "MIÉRCOLES",
                        "JUEVES",
                        "VIERNES",
                        "SÁBADO",
                        "DOMINGO",
                    ]
                    n_dia = st.selectbox(
                        "Día", opts_dia, index=_idx_o_cero(opts_dia, caso_db.dia)
                    )

                st.markdown("---")
                st.subheader("2. Modalidad, Causa y Arma")
                m1, m2, m3 = st.columns(3)
                with m1:
                    opts_mod = [""] + list(MODALIDAD_CAUSAS.keys())
                    n_mod = st.selectbox(
                        "Modalidad",
                        opts_mod,
                        index=_idx_o_cero(opts_mod, caso_db.modalidad),
                    )
                with m2:
                    opts_cau = [""] + TODAS_CAUSAS
                    n_cau = st.selectbox(
                        "Causa",
                        opts_cau,
                        index=_idx_o_cero(opts_cau, caso_db.causa),
                    )
                with m3:
                    opts_arma = [
                        "",
                        "ARMA DE FUEGO",
                        "CORTOPUNZANTE",
                        "CORTOCONTUNDENTE",
                        "CONTUNDENTE",
                        "EXPLOSIVOS",
                        "POR ESTABLECER",
                    ]
                    n_arma = st.selectbox(
                        "Arma Utilizada",
                        opts_arma,
                        index=_idx_o_cero(opts_arma, caso_db.arma_utilizada),
                    )

                st.markdown("---")
                st.subheader("3. Datos de la Víctima")
                v1, v2, v3 = st.columns(3)
                with v1:
                    n_vic_nom = st.text_input(
                        "Nombre Víctima", value=caso_db.victima_nombre or ""
                    )
                    opts_sexo = ["", "MASCULINO", "FEMENINO", "DIVERSO"]
                    n_sexo = st.selectbox(
                        "Sexo",
                        opts_sexo,
                        index=_idx_o_cero(opts_sexo, caso_db.sexo),
                    )
                    opts_act = ["NO", "SI"]
                    n_actor = st.selectbox(
                        "Actor Criminal",
                        opts_act,
                        index=_idx_o_cero(opts_act, caso_db.actor_criminal),
                    )
                    opts_con = [
                        "NO APLICA",
                        "CAMPESINO",
                        "CONSUMIDOR SPA",
                        "DEFENSOR DDHH",
                        "LIDER SOCIAL",
                        "OTRO",
                    ]
                    n_con = st.selectbox(
                        "Connotación y Calidad",
                        opts_con,
                        index=_idx_o_cero(opts_con, caso_db.connotacion_victima),
                    )
                with v2:
                    opts_tdoc = [
                        "",
                        "SIN IDENTIFICAR",
                        "CC",
                        "CE",
                        "PA",
                        "TI",
                        "PEP",
                        "PPT",
                    ]
                    n_tdoc = st.selectbox(
                        "Tipo Documento Víctima",
                        opts_tdoc,
                        index=_idx_o_cero(opts_tdoc, caso_db.tipo_doc_victima),
                    )
                    n_ndoc = st.text_input(
                        "Número Documento Víctima",
                        value=str(caso_db.num_doc_victima or ""),
                    )
                    opts_pais = [""] + PAISES
                    n_pais = st.selectbox(
                        "País de Origen",
                        opts_pais,
                        index=_idx_o_cero(opts_pais, caso_db.pais_origen),
                    )
                    n_edad = st.number_input(
                        "Edad Víctima (Años)",
                        min_value=0,
                        max_value=120,
                        step=1,
                        value=int(caso_db.edad_victima or 0),
                    )
                with v3:
                    n_alias_v = st.text_input(
                        "Alias Víctima", value=caso_db.alias_victima or ""
                    )
                    opts_ocup = [""] + OCUPACIONES
                    n_ocup = st.selectbox(
                        "Ocupación",
                        opts_ocup,
                        index=_idx_o_cero(opts_ocup, caso_db.ocupacion),
                    )
                    opts_spoa = ["NO", "SI"]
                    n_spoa = st.selectbox(
                        "Anotaciones SPOA",
                        opts_spoa,
                        index=_idx_o_cero(opts_spoa, caso_db.anotaciones_spoa),
                    )
                    opts_grp = ["NO APLICA", "GAO-R", "GDCO", "GDO", "OTRO"]
                    n_grp = st.selectbox(
                        "Grupo Pertenece",
                        opts_grp,
                        index=_idx_o_cero(opts_grp, caso_db.grupo_pertenecia),
                    )

                st.markdown("---")
                st.subheader("4. Datos de la Investigación e Indiciados")
                i1, i2 = st.columns(2)
                with i1:
                    n_nunc = st.text_input(
                        "Noticia Criminal (NUNC)",
                        value=str(caso_db.nunc or ""),
                        max_chars=21,
                    )
                    n_fiscalia = st.text_input(
                        "Fiscalía", value=caso_db.fiscalia or ""
                    )
                    n_inv = st.text_input(
                        "Investigador Asignado",
                        value=caso_db.investigador_asignado or "",
                    )
                    opts_est = ["EN AVERIGUACION", "ESCLARECIDO", "ARCHIVADO"]
                    n_estado = st.selectbox(
                        "Estado del Caso",
                        opts_est,
                        index=_idx_o_cero(opts_est, caso_db.estado_caso),
                    )
                    opts_ava = [
                        "",
                        "RESUELTO",
                        "SIN AVANCE",
                        "SOLICITUD O. CAPT",
                        "FLAGRANCIA SIJIN",
                        "FLGRANCIA MESOPT",
                        "SIN CAPTURA",
                        "VOCACION DE EXITO",
                        "IMPUTACIÓN",
                        "PRECLUSIÓN POR MUERTE DEL INDICIADO",
                    ]
                    n_avance = st.selectbox(
                        "Avance Investigación",
                        opts_ava,
                        index=_idx_o_cero(
                            opts_ava, caso_db.avance_investigacion
                        ),
                    )
                with i2:
                    opts_pj = ["", "SIJIN", "CTI", "GAULA", "SETRA", "SEPRO"]
                    n_pj = st.selectbox(
                        "Policía Judicial",
                        opts_pj,
                        index=_idx_o_cero(opts_pj, caso_db.policia_judicial),
                    )
                    opts_org = [
                        "NO APLICA",
                        "SIJIN",
                        "CTI",
                        "MESOPT",
                        "SIJIN-CTI",
                        "CTI-SIJIN",
                    ]
                    n_org = st.selectbox(
                        "Organismo que judicializa",
                        opts_org,
                        index=_idx_o_cero(opts_org, caso_db.organismo_captura),
                    )
                    opts_med = [
                        "NO APLICA",
                        "INTRAMURAL",
                        "DOMICILIARIA",
                        "LIBERTAD",
                        "PENDIENTE POR MEDIDA",
                    ]
                    n_med = st.selectbox(
                        "Medida de aseguramiento",
                        opts_med,
                        index=_idx_o_cero(
                            opts_med, caso_db.medida_aseguramiento
                        ),
                    )
                    n_ind = st.text_input(
                        "Indiciado(s) Resumen",
                        value=caso_db.indiciado_nombre or "",
                    )
                _ruta_actual = str(caso_db.ruta_foto_indiciado or "").strip()
                _img_bytes = None
                if _ruta_actual and _ruta_actual.upper() not in ("SIN FOTO", "S/F", "NONE", "NULL"):
                    if os.path.exists(_ruta_actual):
                        with open(_ruta_actual, "rb") as _f:
                            _img_bytes = _f.read()
                    else:
                        _url_base = str(st.secrets.get("SUPABASE_URL", os.getenv("SUPABASE_URL", ""))).strip().strip('"').strip("'").rstrip("/")
                        _api_key = str(st.secrets.get("SUPABASE_KEY", os.getenv("SUPABASE_KEY", ""))).strip().strip('"').strip("'")
                        _bucket = str(st.secrets.get("SUPABASE_BUCKET", os.getenv("SUPABASE_BUCKET", "fotos-homicidios"))).strip().strip('"').strip("'")
                        _obj_path = _ruta_actual[len(_bucket) + 1:] if _ruta_actual.startswith(f"{_bucket}/") else _ruta_actual
                                                           
                if caso_db.ruta_foto_indiciado and str(caso_db.ruta_foto_indiciado).strip() not in ("","SIN FOTO"):
                    st.caption(f"Foto registrada: {caso_db.ruta_foto_indiciado}")
                                    
                n_sintesis = st.text_area(
                    "Síntesis de los Hechos",
                    value=caso_db.sintesis_hechos or "",
                    height=90,
                )
                nueva_foto = st.file_uploader(
                    "Actualizar/Cambiar Fotografía (Opcional)",
                    type=["jpg","jpeg","png"],
                    key=f"editar_foto_{caso_db.id}",
                )
                if es_investigador_emp:
                    st.info("Modo investigador EMP: solo puede consultar y editar la Seccion 5 (Resultados Operativos, Evidencias y GEPOL).")
                st.markdown("---")
                st.subheader("5. Resultados Operativos, Evidencias y GEPOL")
                e1, e2 = st.columns(2)
                with e1:
                    n_tot_oc = st.number_input(
                        "Total O.C Obtenidas",
                        min_value=0,
                        step=1,
                        value=int(caso_db.total_oc_obtenidas or 0),
                    )
                    n_oc_pend = st.number_input(
                        "O.C pendientes por materializar",
                        min_value=0,
                        step=1,
                        value=int(caso_db.oc_pendientes or 0),
                    )
                    n_cap_flag = st.number_input(
                        "Capturados en Flagrancia",
                        min_value=0,
                        step=1,
                        value=int(caso_db.capturados_flagrancia or 0),
                    )
                    n_cap_oc = st.number_input(
                        "Capturados O.C Materializadas",
                        min_value=0,
                        step=1,
                        value=int(caso_db.capturados_oc or 0),
                    )
                    n_emp = st.text_area(
                        "EMP Recolectados",
                        value=caso_db.emp_recolectados or "",
                    )
                    n_inml = st.text_area(
                        "Evidencia INML - Necropsia",
                        value=caso_db.evidencia_inml or "",
                    )
                with e2:
                    opts_bal = ["NO APLICA", "SI", "NO"]
                    n_bal = st.selectbox(
                        "Caso con evidencia balística",
                        opts_bal,
                        index=_idx_o_cero(
                            opts_bal, caso_db.evidencia_balistica
                        ),
                    )
                    opts_tbal = [
                        "NO APLICA",
                        "VAINILLAS",
                        "ARMA DE FUEGO",
                        "PROYECTILES",
                        "MUNICIÓN",
                        "ENCAMISADOS",
                        "FRAGMENTOS",
                    ]
                    n_tbal = st.selectbox(
                        "Tipo de evidencia balística",
                        opts_tbal,
                        index=_idx_o_cero(
                            opts_tbal, caso_db.tipo_evidencia_balistica
                        ),
                    )
                    n_abal = st.selectbox(
                        "Evidencia balística apta para cotejo",
                        opts_bal,
                        index=_idx_o_cero(
                            opts_bal, caso_db.balistica_apta_cotejo
                        ),
                    )
                    n_opj = st.text_input(
                        "NRO OPJ", value=caso_db.num_opj or ""
                    )
                    n_f_asig = st.date_input(
                        "FECHA ASIGNACION GEPOL",
                        value=_parse_fecha(caso_db.fecha_asignacion_gepol),
                    )
                    n_dias_p = st.number_input(
                        "DÍAS Plazo GEPOL",
                        min_value=0,
                        step=1,
                        value=int(caso_db.dias_gepol or 0),
                    )
                    n_f_venc = st.date_input(
                        "FECHA VENCIMIENTO GEPOL",
                        value=_parse_fecha(caso_db.fecha_vencimiento_gepol),
                    )
                    n_f_inf = st.date_input(
                        "FECHA INF. FINAL",
                        value=_parse_fecha(caso_db.fecha_informe_final),
                    )
                    n_f_cap = st.date_input(
                        "FECHA CAPTURA",
                        value=_parse_fecha(caso_db.fecha_captura),
                    )

                n_obs = st.text_area(
                    "OBSERVACIONES", value=caso_db.observacion or ""
                )

                btn_actualizar = st.form_submit_button(
                    "💾 Guardar Todos los Cambios en Base de Datos",
                    type="primary",
                )

                if btn_actualizar:
                    try:
                        cambios = []
                        if (caso_db.nunc or "") != (n_nunc or "").strip():
                            cambios.append(
                                f"NUNC: '{caso_db.nunc}' -> '{(n_nunc or '').strip()}'"
                            )
                        if (caso_db.estado_caso or "") != n_estado:
                            cambios.append(
                                f"Estado: '{caso_db.estado_caso}' -> '{n_estado}'"
                            )
                        if (caso_db.avance_investigacion or "") != n_avance:
                            cambios.append(
                                f"Avance: '{caso_db.avance_investigacion}' -> '{n_avance}'"
                            )
                        if (caso_db.municipio or "") != n_muni:
                            cambios.append(
                                f"Municipio: '{caso_db.municipio}' -> '{n_muni}'"
                            )
                        if (caso_db.modalidad or "") != n_mod:
                            cambios.append(
                                f"Modalidad: '{caso_db.modalidad}' -> '{n_mod}'"
                            )
                        if (caso_db.causa or "") != n_cau:
                            cambios.append(
                                f"Causa: '{caso_db.causa}' -> '{n_cau}'"
                            )
                        if (caso_db.victima_nombre or "") != n_vic_nom:
                            cambios.append("Modificó nombre de víctima")
                        if (caso_db.indiciado_nombre or "") != n_ind:
                            cambios.append("Modificó indiciado(s)")
                        if (caso_db.sintesis_hechos or "") != n_sintesis:
                            cambios.append("Modificó síntesis de hechos")
                        if (caso_db.observacion or "") != n_obs:
                            cambios.append("Modificó observaciones")

                        if nueva_foto is not None:
                            ext = os.path.splitext(nueva_foto.name)[1]
                            nombre_foto = f"indiciado_{caso_db.nunc}_{uuid.uuid4().hex[:6]}{ext}"
                            ruta_guardado = os.path.join(
                                CARPETA_FOTOS, nombre_foto
                            )
                            with open(ruta_guardado, "wb") as f:
                                f.write(nueva_foto.getbuffer())
                            caso_db.ruta_foto_indiciado = ruta_guardado
                            cambios.append("Actualizó fotografía")

                        if es_investigador_emp:
                            n_ext = caso_db.extemporaneo
                            n_num_casos = caso_db.num_casos
                            n_num_vic = caso_db.num_victimas
                            n_fecha = caso_db.fecha_hechos
                            n_hora = getattr(caso_db, "hora", n_hora)
                            n_dist = caso_db.distrito
                            n_muni = caso_db.municipio
                            n_vereda = caso_db.vereda
                            n_barrio = caso_db.barrio
                            n_zona = caso_db.zona
        
                        if not es_investigador_emp:

                            caso_db.extemporaneo = n_ext
                            caso_db.num_casos = int(n_num_casos)
                            caso_db.num_victimas = int(n_num_vic)
                            caso_db.fecha_hechos = str(n_fecha) if n_fecha else None
                            caso_db.mes = n_mes
                            caso_db.hora = str(n_hora) if n_hora else None
                            caso_db.distrito = n_dist
                            caso_db.municipio = n_muni
                            caso_db.vereda = n_vereda
                            caso_db.barrio = n_barrio
                            caso_db.zona = n_zona
                            caso_db.tipo_lugar = n_lugar
                            caso_db.coordenada_lat = float(n_lat)
                            caso_db.coordenada_lng = float(n_lng)
                            caso_db.consecutivo_siedco = str(n_siedco)
                            caso_db.semana = str(n_semana)
                            caso_db.turno_vigilancia = n_turno
                            caso_db.dia = n_dia
                            
                            caso_db.modalidad = n_mod
                            caso_db.causa = n_cau
                            caso_db.arma_utilizada = n_arma
                            
                            caso_db.victima_nombre = n_vic_nom
                            caso_db.sexo = n_sexo
                            caso_db.actor_criminal = n_actor
                            caso_db.connotacion_victima = n_con
                            caso_db.tipo_doc_victima = n_tdoc
                            caso_db.num_doc_victima = str(n_ndoc)
                            caso_db.pais_origen = n_pais
                            caso_db.edad_victima = int(n_edad)
                            caso_db.alias_victima = n_alias_v
                            caso_db.ocupacion = n_ocup
                            caso_db.anotaciones_spoa = n_spoa
                            caso_db.grupo_pertenecia = n_grp
                            
                            caso_db.nunc = (n_nunc or "").strip()
                            caso_db.fiscalia = n_fiscalia
                            caso_db.investigador_asignado = n_inv
                            caso_db.estado_caso = n_estado
                            caso_db.avance_investigacion = n_avance
                            caso_db.policia_judicial = n_pj
                            caso_db.organismo_captura = n_org
                            caso_db.medida_aseguramiento = n_med
                            caso_db.indiciado_nombre = n_ind
                            caso_db.sintesis_hechos = n_sintesis

                        caso_db.total_oc_obtenidas = int(n_tot_oc)
                        caso_db.oc_pendientes = int(n_oc_pend)
                        caso_db.capturados_flagrancia = int(n_cap_flag)
                        caso_db.capturados_oc = int(n_cap_oc)
                        caso_db.emp_recolectados = n_emp
                        caso_db.evidencia_inml = n_inml
                        caso_db.evidencia_balistica = n_bal
                        caso_db.tipo_evidencia_balistica = n_tbal
                        caso_db.balistica_apta_cotejo = n_abal
                        caso_db.num_opj = n_opj
                        caso_db.fecha_asignacion_gepol = (
                            str(n_f_asig) if n_f_asig else None
                        )
                        caso_db.dias_gepol = int(n_dias_p)
                        caso_db.fecha_vencimiento_gepol = (
                            str(n_f_venc) if n_f_venc else None
                        )
                        caso_db.fecha_informe_final = (
                            str(n_f_inf) if n_f_inf else None
                        )
                        caso_db.fecha_captura = (
                            str(n_f_cap) if n_f_cap else None
                        )
                        caso_db.observacion = n_obs

                        db.commit()
                        registrar_auditoria(
                            "EDICION_CASO",
                            "; ".join(cambios)
                            if cambios
                            else "Guardó edición completa del caso",
                            nunc_afectado=caso_db.nunc,
                        )
                        st.session_state.pop("df_homicidios", None)
                        st.success(
                            "✅ ¡Todos los campos del caso fueron actualizados en la base de datos!"
                        )
                        st.balloons()
                    except Exception as e:
                        db.rollback()
                        st.error(f"❌ Error al actualizar el registro: {e}")
        db.close()

# =============================================================================
# VISTA DE CONSULTAS Y ESTADÍSTICAS (BUSCADOR + FILTRO POR TODAS LAS VARIABLES)
# =============================================================================
elif opcion_menu == "📊 Consultas y Estadísticas":
    st.title("📊 Consultas y Estadísticas")

    try:
        with engine.connect() as conn:
            df_casos = pd.read_sql("SELECT * FROM homicidios", con=conn)
    except Exception as e:
        st.error(f"Error al consultar registros: {e}")
        df_casos = pd.DataFrame()

    if df_casos.empty:
        st.info("No hay registros almacenados en la base de datos.")
    else:
        st.subheader("🔎 Motor de Búsqueda y Filtros por Todas las Variables")

        col_busq1, col_busq2 = st.columns([2, 1])
        with col_busq1:
            texto_busqueda = st.text_input(
                "🔍 Búsqueda rápida (NUNC, víctima, indiciado, municipio, barrio, investigador, síntesis, etc.):",
                placeholder="Escriba cualquier palabra o número para buscar en toda la base...",
                key="busqueda_global",
            ).strip()
        with col_busq2:
            if "fecha_hechos" in df_casos.columns:
                fechas_validas = pd.to_datetime(
                    df_casos["fecha_hechos"], errors="coerce"
                ).dropna()
                if not fechas_validas.empty:
                    rango_fechas = st.date_input(
                        "📅 Filtrar por rango de Fecha de Hechos:",
                        value=(
                            fechas_validas.min().date(),
                            fechas_validas.max().date(),
                        ),
                        key="filtro_rango_fechas",
                    )
                else:
                    rango_fechas = None
            else:
                rango_fechas = None

        todas_variables = [
            c for c in df_casos.columns if c not in ["ruta_foto_indiciado"]
        ]
        variables_filtrar = st.multiselect(
            "🎛️ Seleccione las variables por las que desea filtrar:",
            options=todas_variables,
            default=[
                c
                for c in [
                    "distrito",
                    "municipio",
                    "mes",
                    "modalidad",
                    "estado_caso",
                ]
                if c in todas_variables
            ],
            key="vars_filtro_dinamico",
        )

        df_filtrado = df_casos.copy()

        if (
            rango_fechas
            and isinstance(rango_fechas, tuple)
            and len(rango_fechas) == 2
            and "fecha_hechos" in df_filtrado.columns
        ):
            f_inicio, f_fin = rango_fechas
            serie_fechas = pd.to_datetime(
                df_filtrado["fecha_hechos"], errors="coerce"
            ).dt.date
            df_filtrado = df_filtrado[
                (serie_fechas >= f_inicio) & (serie_fechas <= f_fin)
            ]

        if texto_busqueda:
            patron = re.escape(texto_busqueda)
            mascara_texto = (
                df_filtrado.astype(str)
                .apply(
                    lambda col: col.str.contains(
                        patron, case=False, na=False
                    )
                )
                .any(axis=1)
            )
            df_filtrado = df_filtrado[mascara_texto]

        if variables_filtrar:
            cols_filtros = st.columns(3)
            for idx, col_nombre in enumerate(variables_filtrar):
                with cols_filtros[idx % 3]:
                    valores_unicos = sorted(
                        [
                            v
                            for v in df_filtrado[col_nombre]
                            .dropna()
                            .astype(str)
                            .unique()
                            .tolist()
                            if v.strip() != ""
                        ]
                    )
                    seleccionados = st.multiselect(
                        f"Filtrar `{col_nombre}`:",
                        options=valores_unicos,
                        key=f"filtro_var_{col_nombre}",
                    )
                    if seleccionados:
                        df_filtrado = df_filtrado[
                            df_filtrado[col_nombre].astype(str).isin(seleccionados)
                        ]

        k1, k2, k3 = st.columns(3)
        with k1:
            st.metric("📋 Registros encontrados", len(df_filtrado))
        with k2:
            total_vic = (
                pd.to_numeric(df_filtrado["num_victimas"], errors="coerce")
                .fillna(0)
                .sum()
                if "num_victimas" in df_filtrado.columns
                else len(df_filtrado)
            )
            st.metric("🩸 Total Víctimas", int(total_vic))
        with k3:
            esclarecidos = (
                (
                    df_filtrado["estado_caso"].astype(str).str.upper()
                    == "ESCLARECIDO"
                ).sum()
                if "estado_caso" in df_filtrado.columns
                else 0
            )
            st.metric("✅ Casos Esclarecidos", int(esclarecidos))

        st.markdown("### 📄 Resultados de la Consulta")
        st.dataframe(df_filtrado, use_container_width=True)

        csv_export = df_filtrado.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            "⬇️ Descargar resultados filtrados (CSV)",
            data=csv_export,
            file_name="consulta_homicidios_filtrada.csv",
            mime="text/csv",
            on_click=registrar_auditoria,
            kwargs={
                "accion": "DESCARGA_CSV",
                "detalle": f"Descargó {len(df_filtrado)} registros | Búsqueda: '{texto_busqueda or 'Ninguna'}'",
                "nunc_afectado": "EXPORTACION",
            },
        )

        st.markdown("---")
        st.subheader("📊 Tabla Dinámica Interactiva (Todas las Variables)")

        cols_posibles = [
            c
            for c in df_filtrado.columns
            if c
            not in [
                "id",
                "sintesis_hechos",
                "observacion",
                "ruta_foto_indiciado",
                "coordenada_lat",
                "coordenada_lng",
            ]
        ]
        valores_posibles = [
            c
            for c in [
                "num_victimas",
                "num_casos",
                "id",
                "total_oc_obtenidas",
                "oc_pendientes",
                "capturados_flagrancia",
                "capturados_oc",
            ]
            if c in df_filtrado.columns
        ]

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            filas = st.multiselect(
                "Filas",
                options=cols_posibles,
                default=[
                    c for c in ["municipio", "mes"] if c in cols_posibles
                ],
                key="din_filas",
            )
        with c2:
            columnas_piv = st.multiselect(
                "Columnas (opcional)",
                options=[c for c in cols_posibles if c not in filas],
                default=[],
                key="din_cols",
            )
        with c3:
            valor_sel = st.selectbox(
                "Campo a calcular",
                options=valores_posibles,
                index=0 if valores_posibles else None,
                key="din_val",
            )
        with c4:
            operacion = st.selectbox(
                "Operación",
                options=["sum", "count"],
                format_func=lambda x: "Suma"
                if x == "sum"
                else "Conteo de registros",
                key="din_op",
            )

        if filas and valor_sel and not df_filtrado.empty:
            df_piv = df_filtrado.copy()
            df_piv[valor_sel] = (
                pd.to_numeric(df_piv[valor_sel], errors="coerce").fillna(0)
            )
            tabla_dinamica = pd.pivot_table(
                df_piv,
                values=valor_sel,
                index=filas,
                columns=columnas_piv if columnas_piv else None,
                aggfunc=operacion,
                fill_value=0,
                margins=True,
                margins_name="TOTAL",
            )
            st.dataframe(tabla_dinamica, use_container_width=True)
        else:
            st.info(
                "Selecciona al menos una Fila y un Campo a calcular para generar la tabla dinámica."
            )

# =============================================================================
# MÓDULO DE AUDITORÍA Y TRAZABILIDAD (SOLO ADMINISTRADOR)
# =============================================================================
elif opcion_menu == "🛡️ Auditoría y Trazabilidad":
    if not es_admin:
        st.error(
            "⛔ Acceso restringido exclusivamente al Administrador del Sistema."
        )
        st.stop()

    st.title("🛡️ Bitácora de Auditoría y Trazabilidad del Sistema")
    st.caption(
        "Registro histórico de accesos, creaciones, modificaciones, cargas masivas y descargas."
    )

    conn = sqlite3.connect("sigec_homicidios.db")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS auditoria_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha_hora TEXT,
            usuario TEXT,
            rol TEXT,
            accion TEXT
            modulo TEXT,
            detalle TEXT
        )
    """)
    conn.commit()
    df_logs = pd.read_sql("SELECT * FROM auditoria_logs ORDER BY id DESC", con=conn)
    conn.close()
   
    if df_logs.empty:
        st.info("Aún no hay eventos registrados en la bitácora.")
    else:
        c1, c2, c3 = st.columns(3)
        with c1:
            usuarios_log = ["Todos"] + sorted(
                df_logs["usuario"].dropna().unique().tolist()
            )
            u_sel = st.selectbox(
                "Filtrar por Usuario:", usuarios_log, key="log_user"
            )
        with c2:
            acciones_log = ["Todas"] + sorted(
                df_logs["accion"].dropna().unique().tolist()
            )
            a_sel = st.selectbox(
                "Filtrar por Acción:", acciones_log, key="log_accion"
            )
        with c3:
            buscar_log = st.text_input(
                "Buscar NUNC o detalle:", key="log_busq"
            ).strip()

        if u_sel != "Todos":
            df_logs = df_logs[df_logs["usuario"] == u_sel]
        if a_sel != "Todas":
            df_logs = df_logs[df_logs["accion"] == a_sel]
        if buscar_log:
            patron_log = re.escape(buscar_log)
            df_logs = df_logs[
                df_logs.astype(str)
                .apply(
                    lambda col: col.str.contains(
                        patron_log, case=False, na=False
                    )
                )
                .any(axis=1)
            ]

        st.metric("Total eventos registrados", len(df_logs))
        st.dataframe(df_logs, use_container_width=True)

        csv_logs = df_logs.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            "⬇️ Exportar Bitácora de Auditoría (CSV)",
            data=csv_logs,
            file_name="bitacora_auditoria_sigec.csv",
            mime="text/csv",
        )
