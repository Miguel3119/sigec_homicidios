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
            "clave": os.getenv("CLAVE_ORLANDO", "CambiaEstaClave_Orlando2026!"),
            "rol": "Administrador del Sistema",
        },
        {
            "nombre_completo": "IJ. OSCAR AUGUSTO ORTIZ CARVAJAL",
            "correo": "oscar.ortiz",
            "clave": os.getenv("CLAVE_OSCAR", "CambiaEstaClave_Oscar2026!"),
            "rol": "lector",
        },
        {
            "nombre_completo": "IT. CARLOS EVELIO VILLADA VANEGAS",
            "correo": "carlos.villada",
            "clave": os.getenv("CLAVE_CARLOS", "CambiaEstaClave_Carlos2026!"),
            "rol": "editor",
        },
        {
            "nombre_completo": "IJ. MAURICIO OTALORA MANRIQUE",
            "correo": "mauricio.otalora",
            "clave": os.getenv("CLAVE_MAURICIO", "CambiaEstaClave_Mauricio2026!"),
            "rol": "editor",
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
        db.commit()
    finally:
        db.close()
