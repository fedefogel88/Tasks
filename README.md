# Task Manager - Despliegue en la Nube 🚀

Este proyecto está preparado para ser desplegado en plataformas como **Render**, **Railway** o **Fly.io**.

## Requisitos Locales
- Python 3.9+
- `pip install -r requirements.txt`

## Cómo subir a GitHub
1. Inicializa el repositorio:
   ```bash
   git init
   git add .
   git commit -m "Initial commit: Ready for Cloud"
   ```
2. Crea un repositorio en GitHub y conéctalo:
   ```bash
   git remote add origin https://github.com/TU_USUARIO/TU_REPO.git
   git branch -M main
   git push -u origin main
   ```

## Despliegue en Render (Recomendado)
1. **Base de Datos**: Crea una base de datos PostgreSQL gratuita en [Neon.tech](https://neon.tech). Copia la **Connection String**.
2. **Servidor**: En Render, crea un nuevo **Web Service** conectado a tu repo de GitHub.
3. **Configuración en Render**:
   - **Environment Variables**:
     - `DATABASE_URL`: Pega la URL de Neon.tech.
     - `PORT`: 3000 (o el que prefieras).
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn server:app`

## Estructura del Proyecto
- `server.py`: Servidor Flask compatible con SQLite (local) y PostgreSQL (nube).
- `index.html`: Frontend moderno y responsivo.
- `Dockerfile`: Configuración para despliegue en contenedores.
- `.gitignore`: Protege tus datos locales para que no se suban a GitHub.
