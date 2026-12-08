[11:48 a. m., 4/10/2026] Miguel Luna Delgado: !static/fotos_indiciados/.gitkeep
[11:49 a. m., 4/10/2026] Miguel Luna Delgado: @echo off
title Lanzador SIGEC-H
echo ===================================================
echo   INICIANDO SISTEMA DE GESTION DE CASOS (SIGEC-H)
echo ===================================================
call venv\Scripts\activate
streamlit run app.py
pause