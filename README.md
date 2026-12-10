# YouTube Downloader (MP3 / MP4)

Aplicación web con Flask y yt-dlp que descarga vídeos de YouTube como MP3 (audio) o MP4 (vídeo), sin límite de duración.

## Instalación

```bash
python -m venv .venv
.venv\Scripts\activate        # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

### Arrancar en segundo plano (Windows)

En lugar de `python app.py`, haz doble clic en **`Iniciar servidor.vbs`**: arranca el servidor con el entorno virtual, sin ventana de consola, y avisa cuando está listo. **`Detener servidor.vbs`** lo para. La salida del servidor se guarda en `server.log`.

Para que arranque solo al iniciar Windows, crea un acceso directo a `Iniciar servidor.vbs` en la carpeta de inicio (`Win + R` → `shell:startup`).

Abre http://localhost:5000, pega la URL del video, elige **MP3** o **MP4** y pulsa **Descargar**.

FFmpeg se detecta automáticamente (el del sistema o el incluido en `imageio-ffmpeg`).

## Cómo funciona

La descarga se procesa en segundo plano y la página muestra el progreso, así que los vídeos largos no chocan con los timeouts HTTP. Al terminar, el navegador descarga el archivo y el temporal se borra del servidor.

- MP4: prioriza H.264 + AAC (máxima compatibilidad, normalmente hasta 1080p).
- Los directos en curso no se pueden descargar.
- Variables de entorno opcionales: `MAX_CONCURRENT_DOWNLOADS` (por defecto 2) y `JOB_TTL` en segundos (por defecto 7200), que es el tiempo tras el que se borran las descargas no recogidas.
- En producción debe ejecutarse con **un solo worker** de gunicorn (con varios hilos), porque el estado de las descargas está en memoria: ver `render.yaml`.

## Extensión de Chrome

La carpeta `extension/` contiene una extensión (Manifest V3) que descarga el audio o el vídeo de la pestaña de YouTube abierta. Usa este mismo servidor: la extensión no descarga nada por sí sola, solo llama a `/start`, `/status` y `/download`.

1. Arranca el servidor (`python app.py`) o usa tu despliegue en Render.
2. En Chrome abre `chrome://extensions`, activa el **Modo de desarrollador** y pulsa **Cargar descomprimida** eligiendo la carpeta `extension/`.
3. Abre un vídeo de YouTube, pulsa el icono de la extensión y elige **Audio MP3** o **Vídeo MP4**.

Por defecto usa `http://localhost:5000`. Para cambiarlo, pulsa **Servidor** en el popup (o en las opciones de la extensión) e introduce la URL, por ejemplo la de Render. La descarga sigue en segundo plano aunque cierres el popup; el progreso aparece en el icono y el archivo se guarda en la carpeta de descargas de Chrome al terminar.
