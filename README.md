# Altubiah · Plataforma web (Linares, Jaén)

Web completa para **Altubiah** (**Manuela López Parra**), diseñada para ser muy sencilla de gestionar por alguien sin conocimientos técnicos:

- **Portada editorial (estilo místico/energético):** masajes de bienestar, talleres presenciales, historia (+10 años en Linares), sección APENB y aviso de transparencia no sanitaria.
- **Blog y apartados dinámicos (`/blog`):** editor visual con barra sencilla y **revisor en tiempo real de palabras sensibles** según la Ley 14/1986 y el RD 1907/1996.
- **Cursos Online + Área de Alumno (`/cursos` y `/mi-aula`):** inscripción con **Bizum**, **Transferencia Caja Rural** (campos vacíos y editables) y configuración preparada para **TPV Virtual Caja Rural (Redsys)**.
- **Zoom + Grabaciones post-reunión + PDFs:** cuando se confirma el pago, el alumno desbloquea en `Mi Aula` el enlace de Zoom, el PIN, las grabaciones en vídeo y los documentos descargables que Manuela suba después.
- **Back Office en español (`/admin`):** portada, blog/apartados, cursos/Zoom/archivos, alumnos e inscritos (confirmación con un clic) y configuración de pagos.
- **SEO listo:** `Schema.org` (`HealthAndBeautyBusiness`, `Course`, `BlogPosting`), metadatos OpenGraph, `/sitemap.xml` y `/robots.txt`.

## Cómo ejecutarlo en local

```bash
cd /Users/felipe/altubiah
python3 app.py
```

Abre en tu navegador: `http://127.0.0.1:5050`

### Accesos de prueba
- **Panel de Manuela (`/admin`):** contraseña inicial `altubiah2026` (cambiable en *Pagos y Caja Rural*).
- **Área de Alumno (`/mi-aula`):** correo de ejemplo `alumno@altubiah.es` (ya tiene un curso confirmado con Zoom, PIN, vídeo y documento de prueba).

## Despliegue recomendado a producción
- En un servidor sencillo (Railway, Render, Fly.io o VPS europeo para RGPD), ejecutar `gunicorn app:app` y configurar las variables de entorno `ALTUBIAH_SECRET_KEY` y `ALTUBIAH_ADMIN_PASSWORD`.
- Cuando el volumen crezca, `db.py` está aislado para poder migrar fácilmente de SQLite a PostgreSQL y guardar vídeos pesados en Cloudflare R2 o Vimeo privado.
