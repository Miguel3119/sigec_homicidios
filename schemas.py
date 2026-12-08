from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime

# --- ESQUEMAS DE USUARIO ---
class UsuarioBase(BaseModel):
    nombre_completo: str
    correo: EmailStr
    rol: Optional[str] = "Lector"

class UsuarioCreate(UsuarioBase):
    password: str

class UsuarioOut(UsuarioBase):
    id: int
    fecha_creacion: datetime

    class Config:
        from_attributes = True


# --- ESQUEMAS DE HOMICIDIO ---
class HomicidioBase(BaseModel):
    extemporaneo: Optional[str] = None
    num_victimas: Optional[int] = 1
    num_casos: Optional[int] = 1
    fecha_hechos: Optional[str] = None
    mes: Optional[str] = None
    hora: Optional[str] = None
    distrito: Optional[str] = None
    municipio: Optional[str] = None
    vereda: Optional[str] = None
    barrio: Optional[str] = None
    zona: Optional[str] = None
    tipo_lugar: Optional[str] = None
    coordenada_lat: Optional[float] = None
    coordenada_lng: Optional[float] = None
    consecutivo_siedco: Optional[str] = None
    semana: Optional[str] = None
    turno_vigilancia: Optional[str] = None
    dia: Optional[str] = None
    modalidad: Optional[str] = None
    causa: Optional[str] = None
    arma_utilizada: Optional[str] = None
    actor_criminal: Optional[str] = None
    connotacion_victima: Optional[str] = None
    sexo: Optional[str] = None
    victima_nombre: Optional[str] = None
    tipo_doc_victima: Optional[str] = None
    num_doc_victima: Optional[str] = None
    pais_origen: Optional[str] = None
    edad_victima: Optional[int] = None
    alias_victima: Optional[str] = None
    ocupacion: Optional[str] = None
    anotaciones_spoa: Optional[str] = None
    grupo_pertenecia: Optional[str] = None
    sintesis_hechos: Optional[str] = None
    nunc: Optional[str] = Field(None, min_length=21, max_length=21, description="NUNC exactamente de 21 dígitos")
    fiscalia: Optional[str] = None
    investigador_asignado: Optional[str] = None
    estado_caso: Optional[str] = None
    avance_investigacion: Optional[str] = None
    policia_judicial: Optional[str] = None
    indiciado_nombre: Optional[str] = None
    tipo_doc_indiciado: Optional[str] = None
    num_doc_indiciado: Optional[str] = None
    alias_indiciado: Optional[str] = None
    ruta_foto_indiciado: Optional[str] = None
    esclarecimiento: Optional[str] = None
    organismo_captura: Optional[str] = None
    medida_aseguramiento: Optional[str] = None
    total_oc_obtenidas: Optional[int] = 0
    oc_pendientes: Optional[int] = 0
    capturados_flagrancia: Optional[int] = 0
    capturados_oc: Optional[int] = 0
    emp_recolectados: Optional[str] = None
    evidencia_inml: Optional[str] = None
    evidencia_balistica: Optional[str] = None
    tipo_evidencia_balistica: Optional[str] = None
    balistica_apta_cotejo: Optional[str] = None
    num_opj: Optional[str] = None
    fecha_asignacion_gepol: Optional[str] = None
    dias_gepol: Optional[int] = None
    fecha_vencimiento_gepol: Optional[str] = None
    fecha_informe_final: Optional[str] = None
    fecha_captura: Optional[str] = None
    observacion: Optional[str] = None

class HomicidioCreate(HomicidioBase):
    pass

class HomicidioOut(HomicidioBase):
    id: int
    fecha_registro: datetime

    class Config:
        from_attributes = True