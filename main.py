from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from typing import List

import models, schemas, auth
from database import engine, get_db

# Crear las tablas en la base de datos
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="SIGEC - Sistema de Gestión de Casos de Homicidios",
    version="1.0.0"
)

@app.get("/")
def inicio():
    return {"status": "ok", "mensaje": "API SIGEC en funcionamiento"}

# --- AUTENTICACIÓN Y USUARIOS ---

@app.post("/usuarios/", response_model=schemas.UsuarioOut, status_code=status.HTTP_201_CREATED, tags=["Usuarios"])
def crear_usuario(usuario: schemas.UsuarioCreate, db: Session = Depends(get_db)):
    db_usuario = db.query(models.Usuario).filter(models.Usuario.correo == usuario.correo).first()
    if db_usuario:
        raise HTTPException(status_code=400, detail="El correo ya está registrado")
    
    hashed_pwd = auth.hash_password(usuario.password)
    nuevo_usuario = models.Usuario(
        nombre_completo=usuario.nombre_completo,
        correo=usuario.correo,
        password_hash=hashed_pwd,
        rol=usuario.rol
    )
    db.add(nuevo_usuario)
    db.commit()
    db.refresh(nuevo_usuario)
    return nuevo_usuario

@app.post("/login", tags=["Autenticación"])
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    usuario = db.query(models.Usuario).filter(models.Usuario.correo == form_data.username).first()
    if not usuario or not auth.verify_password(form_data.password, usuario.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Correo o contraseña incorrectos",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token = auth.create_access_token(data={"sub": usuario.correo})
    return {"access_token": access_token, "token_type": "bearer"}


# --- HOMICIDIOS ---

@app.post("/homicidios/", response_model=schemas.HomicidioOut, status_code=status.HTTP_201_CREATED, tags=["Homicidios"])
def crear_homicidio(
    homicidio: schemas.HomicidioCreate, 
    db: Session = Depends(get_db), 
    current_user: models.Usuario = Depends(auth.get_current_user)
):
    if homicidio.nunc:
        existe_nunc = db.query(models.Homicidio).filter(models.Homicidio.nunc == homicidio.nunc).first()
        if existe_nunc:
            raise HTTPException(status_code=400, detail="El NUNC ya se encuentra registrado")

    nuevo_caso = models.Homicidio(**homicidio.model_dump(), usuario_registro_id=current_user.id)
    db.add(nuevo_caso)
    db.commit()
    db.refresh(nuevo_caso)
    return nuevo_caso

@app.get("/homicidios/", response_model=List[schemas.HomicidioOut], tags=["Homicidios"])
def listar_homicidios(
    skip: int = 0, 
    limit: int = 100, 
    db: Session = Depends(get_db),
    current_user: models.Usuario = Depends(auth.get_current_user)
):
    casos = db.query(models.Homicidio).offset(skip).limit(limit).all()
    return casos