import os
from database import SessionLocal, engine, Base
import models
from auth import hash_password


def asegurar_usuarios_iniciales():
    Base.metadata.create_all(bind=engine)

    usuarios_base = [
        {
            "nombre_completo": "IT. ORLANDO MIGUEL LUNA DELGADO",
            "correo": "orlando.luna",
            "clave": os.getenv("CLAVE_ORLANDO", "3119"),
            "rol": "Administrador del Sistema",
        },
        {
            "nombre_completo": "IJ. OSCAR AUGUSTO ORTIZ CARVAJAL",
            "correo": "oscar.ortiz",
            "clave": os.getenv("CLAVE_OSCAR", "Consulta"),
            "rol": "lector",
        },
         {
            "nombre_completo": "VISITANTE",
            "correo": "visitante",
                "clave": os.getenv("CLAVE_VISITANTE", "Consulta"),
            "rol": "lector",
        },
        {
            "nombre_completo": "IT. CARLOS EVELIO VILLADA VANEGAS",
            "correo": "carlos.villada",
            "clave": os.getenv("CLAVE_CARLOS", "Consulta"),
            "rol": "editor",
        },
        {
            "nombre_completo": "IJ. MAURICIO OTALORA MANRIQUE",
            "correo": "mauricio.otalora",
            "clave": os.getenv("CLAVE_MAURICIO", "Consulta"),
            "rol": "editor",
        },
        {
            "nombre_completo": "UBIC PITALITO",
            "correo": "ubic.pitalito",
            "clave": os.getenv("CLAVE_UBIC_PITALITO", "Consulta"),
            "rol": "investigador_emp",
        },
    ]

    db = SessionLocal()
    try:
        for item in usuarios_base:
            correo_norm = item["correo"].strip().lower()
            existente = (
                db.query(models.Usuario)
                .filter(models.Usuario.correo == correo_norm)
                .first()
            )
            if not existente:
                nuevo_usuario = models.Usuario(
                    nombre_completo=item["nombre_completo"],
                    correo=correo_norm,
                    password_hash=hash_password(item["clave"]),
                    rol=item["rol"],
                )
                db.add(nuevo_usuario)
            else:
                existente.hashed_password = hash_password(item["clave"])
                existente.rol = item["rol"]
        db.commit()
    finally:
        db.close()
