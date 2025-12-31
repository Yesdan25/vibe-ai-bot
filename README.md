# VibeAI-Bot

Bot de Discord con capacidades de IA y reproducción de audio, construido con arquitectura limpia.

## 🚀 Características

- Integración con Discord.py
- Procesamiento de IA con Groq
- Descarga y reproducción de audio con yt-dlp
- Arquitectura modular y escalable

## 📋 Requisitos

- Python 3.10 o superior
- FFmpeg instalado en el sistema
- Token de Discord Bot
- API Key de Groq

## 🛠️ Instalación

1. Clona el repositorio:
```bash
git clone <repo-url>
cd botdiscord
```

2. Crea un entorno virtual:
```bash
python -m venv venv
```

3. Activa el entorno virtual:
- Windows: `venv\Scripts\activate`
- Linux/Mac: `source venv/bin/activate`

4. Instala las dependencias:
```bash
pip install -r requirements.txt
```

5. Configura las variables de entorno:
```bash
cp .env.example .env
```

Edita el archivo `.env` y agrega tus credenciales:
- `DISCORD_TOKEN`: Token de tu bot de Discord
- `GROQ_API_KEY`: API Key de Groq

## 🎯 Uso

Ejecuta el bot:
```bash
python main.py
```

## 📁 Estructura del Proyecto

```
VibeAI-Bot/
├── src/
│   ├── bot/           # Lógica del bot de Discord y cogs
│   ├── brain/         # Lógica de IA con Groq
│   ├── audio/         # Lógica de descarga y streaming
│   └── utils/         # Configuración y utilidades
├── main.py            # Punto de entrada
├── requirements.txt   # Dependencias
└── .env.example       # Ejemplo de variables de entorno
```

## 📝 Licencia

Este proyecto está bajo la Licencia MIT.
