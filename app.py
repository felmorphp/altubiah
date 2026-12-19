"""
Altubiah - Plataforma web de bienestar, blog editable, cursos online con Zoom
y panel de administración sencillo para Manuela López Parra (Linares, Jaén).
"""
import json
import os
import re
import uuid
from datetime import datetime
from functools import wraps
from urllib.parse import quote

from flask import (
    Flask,
    Response,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    send_from_directory,
    session,
    url_for,
)
from werkzeug.utils import secure_filename

import db
import diploma_pdf
import legal_checker

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
ALLOWED_UPLOAD_EXT = {
    "png", "jpg", "jpeg", "webp", "gif",
    "pdf", "doc", "docx", "txt", "ppt", "pptx",
    "mp4", "webm", "mov", "m4v",
}

app = Flask(__name__)
app.secret_key = os.environ.get("ALTUBIAH_SECRET_KEY", "altubiah-linares-secret-key-2026")
app.config["MAX_CONTENT_LENGTH"] = 250 * 1024 * 1024  # Hasta 250 MB para grabaciones de Zoom

os.makedirs(UPLOAD_DIR, exist_ok=True)
db.init_db()


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_UPLOAD_EXT


def save_uploaded_file(file_storage, prefix: str = "archivo") -> str:
    original = secure_filename(file_storage.filename or "")
    ext = original.rsplit(".", 1)[1].lower() if "." in original else "bin"
    if ext not in ALLOWED_UPLOAD_EXT:
        raise ValueError(f"Formato no permitido (.{ext}).")
    unique_name = f"{prefix}-{uuid.uuid4().hex[:10]}.{ext}"
    dest = os.path.join(UPLOAD_DIR, unique_name)
    file_storage.save(dest)
    return f"/uploads/{unique_name}"


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("admin_login"))
        return fn(*args, **kwargs)
    return wrapper


def estimate_reading_minutes(html_text: str) -> int:
    plain = re.sub(r"<[^>]+>", " ", html_text or "")
    words = len(plain.split())
    return max(1, round(words / 180))


def to_whatsapp_link(phone_raw: str, message: str = "") -> str:
    digits = re.sub(r"\D", "", phone_raw or "")
    if not digits:
        return ""
    if len(digits) == 9:
        digits = "34" + digits
    if message:
        return f"https://wa.me/{digits}?text={quote(message)}"
    return f"https://wa.me/{digits}"


@app.context_processor
def inject_globals():
    settings = db.get_settings()
    base_url = request.url_root.rstrip("/")
    wa_url = to_whatsapp_link(
        settings.get("whatsapp") or settings.get("phone", ""),
        "Hola Manuela, me gustaría información sobre las sesiones y talleres de Altubiah en Linares.",
    )
    return {
        "site": settings,
        "services": db.get_services(settings),
        "base_url": base_url,
        "whatsapp_url": wa_url,
        "current_year": datetime.now().year,
        "admin_logged_in": bool(session.get("admin_logged_in")),
    }


@app.route("/favicon.ico")
def favicon():
    return send_from_directory(
        os.path.join(BASE_DIR, "static", "images"),
        "favicon.png",
        mimetype="image/png",
    )


@app.route("/uploads/<path:filename>")
def serve_upload(filename: str):
    return send_from_directory(UPLOAD_DIR, filename)


# --------------------------------------------------
# RUTAS PÚBLICAS
# --------------------------------------------------

@app.route("/")
def index():
    posts = db.get_posts(status="published", limit=3)
    courses = db.get_courses(status="published")[:3]
    settings = db.get_settings()
    local_business_ld = {
        "@context": "https://schema.org",
        "@type": "HealthAndBeautyBusiness",
        "name": settings.get("brand_name", "Altubiah"),
        "description": settings.get("seo_description", ""),
        "founder": {"@type": "Person", "name": settings.get("founder_name", "Manuela López Parra")},
        "address": {
            "@type": "PostalAddress",
            "addressLocality": "Linares",
            "addressRegion": "Jaén",
            "addressCountry": "ES",
        },
        "url": request.url_root.rstrip("/"),
        "email": settings.get("email", ""),
    }
    if settings.get("phone"):
        local_business_ld["telephone"] = settings["phone"]
    return render_template(
        "index.html",
        posts=posts,
        courses=courses,
        schema_ld=json.dumps(local_business_ld, ensure_ascii=False),
    )


@app.route("/blog")
def blog():
    category_slug = request.args.get("apartado") or None
    categories = db.get_categories()
    posts = db.get_posts(status="published", category_slug=category_slug)
    active_category = next((c for c in categories if c["slug"] == category_slug), None)
    return render_template(
        "blog.html",
        posts=posts,
        categories=categories,
        active_category=active_category,
    )


@app.route("/blog/<slug>")
def blog_post(slug: str):
    post = db.get_post_by_slug(slug)
    if not post or (post["status"] != "published" and not session.get("admin_logged_in")):
        abort(404)
    related = [p for p in db.get_posts(status="published", limit=4) if p["id"] != post["id"]][:3]
    settings = db.get_settings()
    article_ld = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": post["title"],
        "description": post["excerpt"],
        "author": {"@type": "Person", "name": settings.get("founder_name", "Manuela López Parra")},
        "publisher": {"@type": "Organization", "name": settings.get("brand_name", "Altubiah")},
        "datePublished": post["created_at"],
        "dateModified": post["updated_at"],
    }
    return render_template(
        "blog_post.html",
        post=post,
        related=related,
        schema_ld=json.dumps(article_ld, ensure_ascii=False),
    )


@app.route("/cursos")
def cursos():
    courses = db.get_courses(status="published")
    return render_template("cursos.html", courses=courses)


@app.route("/cursos/<slug>")
def curso_detail(slug: str):
    course = db.get_course_by_slug(slug)
    if not course or (course["status"] != "published" and not session.get("admin_logged_in")):
        abort(404)
    syllabus_lines = [line.strip() for line in (course.get("syllabus") or "").splitlines() if line.strip()]
    materials = db.get_course_materials(course["id"])
    settings = db.get_settings()
    course_ld = {
        "@context": "https://schema.org",
        "@type": "Course",
        "name": course["title"],
        "description": course["description"],
        "provider": {
            "@type": "Organization",
            "name": settings.get("brand_name", "Altubiah"),
            "sameAs": request.url_root.rstrip("/"),
        },
        "offers": {
            "@type": "Offer",
            "price": f"{course['price_eur']:.2f}",
            "priceCurrency": "EUR",
            "availability": "https://schema.org/InStock",
        },
    }
    return render_template(
        "curso_detail.html",
        course=course,
        syllabus_lines=syllabus_lines,
        materials_count=len(materials),
        video_count=sum(1 for m in materials if m["material_type"] == "video"),
        doc_count=sum(1 for m in materials if m["material_type"] == "document"),
        schema_ld=json.dumps(course_ld, ensure_ascii=False),
    )


@app.route("/cursos/<slug>/inscribirse", methods=["POST"])
def inscribirse(slug: str):
    course = db.get_course_by_slug(slug)
    if not course:
        abort(404)
    name = (request.form.get("student_name") or "").strip()
    email = (request.form.get("student_email") or "").strip().lower()
    phone = (request.form.get("student_phone") or "").strip()
    payment_method = request.form.get("payment_method", "bizum")
    if payment_method not in {"bizum", "transferencia", "redsys"}:
        payment_method = "bizum"

    if not name or not email:
        flash("Por favor, indica tu nombre completo y tu correo electrónico.", "error")
        return redirect(url_for("curso_detail", slug=slug))

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    conn = db.get_conn()
    conn.execute(
        """
        INSERT INTO enrollments (
            course_id, student_name, student_email, student_phone,
            payment_method, payment_status, amount_eur, notes, created_at
        ) VALUES (?, ?, ?, ?, ?, 'pending', ?, ?, ?)
        """,
        (
            course["id"],
            name,
            email,
            phone,
            payment_method,
            course["price_eur"],
            (request.form.get("notes") or "").strip(),
            now,
        ),
    )
    conn.commit()
    conn.close()

    session["student_email"] = email
    flash(
        "¡Inscripción registrada! Sigue las instrucciones de pago indicadas abajo. En cuanto Manuela confirme el pago, se desbloqueará tu enlace y PIN de Zoom aquí mismo.",
        "success",
    )
    return redirect(url_for("mi_aula"))


@app.route("/mi-aula", methods=["GET", "POST"])
def mi_aula():
    if request.method == "POST":
        email = (request.form.get("student_email") or "").strip().lower()
        if email:
            session["student_email"] = email
        return redirect(url_for("mi_aula"))

    if request.args.get("salir"):
        session.pop("student_email", None)
        return redirect(url_for("mi_aula"))

    email = session.get("student_email", "")
    enrollments = db.get_enrollments_by_email(email) if email else []
    return render_template("mi_aula.html", student_email=email, enrollments=enrollments)


@app.route("/mi-aula/diploma/<int:enrollment_id>")
def descargar_diploma(enrollment_id: int):
    student_email = (session.get("student_email") or "").strip().lower()
    is_admin = bool(session.get("admin_logged_in"))
    if not student_email and not is_admin:
        flash("Entra en Mi Aula con tu correo electrónico para descargar tu diploma.", "error")
        return redirect(url_for("mi_aula"))

    conn = db.get_conn()
    row = conn.execute(
        """
        SELECT e.*, c.title AS course_title, c.duration_label, c.apenb_badge
        FROM enrollments e
        JOIN courses c ON c.id = e.course_id
        WHERE e.id = ?
        """,
        (enrollment_id,),
    ).fetchone()
    conn.close()
    if not row:
        abort(404)
    if not is_admin and row["student_email"].strip().lower() != student_email:
        abort(403)
    if row["payment_status"] != "confirmed":
        flash("Tu diploma se desbloqueará cuando se confirme el pago y completes el curso.", "error")
        return redirect(url_for("mi_aula"))
    if not is_admin and not (row["completed_at"] or ""):
        flash("Tu diploma se generará cuando Manuela marque el curso como finalizado.", "info")
        return redirect(url_for("mi_aula"))

    settings = db.get_settings()
    completed_raw = row["completed_at"] or datetime.now().strftime("%Y-%m-%d")
    try:
        completed_display = datetime.strptime(completed_raw[:10], "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        completed_display = completed_raw[:10]
    cert_code = f"ALT-{completed_raw[:4]}-{row['id']:04d}"

    pdf_buf = diploma_pdf.generate_diploma_pdf(
        student_name=row["student_name"],
        course_title=row["course_title"],
        duration_label=row["duration_label"] or "",
        completed_date=completed_display,
        certificate_code=cert_code,
        founder_name=settings.get("founder_name", "Manuela López Parra"),
        city=settings.get("city", "Linares, Jaén"),
        apenb_badge=bool(row["apenb_badge"]),
    )
    filename = f"diploma-altubiah-{db.slugify(row['student_name'])}.pdf"
    return send_file(pdf_buf, mimetype="application/pdf", as_attachment=True, download_name=filename)


@app.route("/sobre-mi")
def sobre_mi():
    courses = db.get_courses(status="published")
    return render_template("sobre_mi.html", courses=courses)


@app.route("/aviso-legal")
def legal():
    return render_template("legal.html")


# --------------------------------------------------
# SEO: SITEMAP & ROBOTS
# --------------------------------------------------

@app.route("/robots.txt")
def robots_txt():
    base = request.url_root.rstrip("/")
    content = f"""User-agent: *
Allow: /
Disallow: /admin/
Disallow: /mi-aula

Sitemap: {base}/sitemap.xml
"""
    return Response(content, mimetype="text/plain")


@app.route("/sitemap.xml")
def sitemap_xml():
    base = request.url_root.rstrip("/")
    urls = [
        (f"{base}/", "1.0", "weekly"),
        (f"{base}/sobre-mi", "0.9", "monthly"),
        (f"{base}/blog", "0.9", "weekly"),
        (f"{base}/cursos", "0.9", "weekly"),
        (f"{base}/aviso-legal", "0.3", "yearly"),
    ]
    for p in db.get_posts(status="published"):
        urls.append((f"{base}/blog/{p['slug']}", "0.8", "monthly"))
    for c in db.get_courses(status="published"):
        urls.append((f"{base}/cursos/{c['slug']}", "0.9", "weekly"))

    items = "\n".join(
        f"  <url><loc>{u}</loc><changefreq>{freq}</changefreq><priority>{prio}</priority></url>"
        for u, prio, freq in urls
    )
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{items}
</urlset>"""
    return Response(xml, mimetype="application/xml")


# --------------------------------------------------
# API UTILITARIA
# --------------------------------------------------

@app.route("/api/legal-check", methods=["POST"])
def api_legal_check():
    data = request.get_json(silent=True) or {}
    text = data.get("text", "")
    return jsonify({"findings": legal_checker.check_text(text)})


# --------------------------------------------------
# BACK OFFICE PARA MANUELA (/admin)
# --------------------------------------------------

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        password = request.form.get("password", "")
        settings = db.get_settings()
        if password and password == settings.get("admin_password", "altubiah2026"):
            session["admin_logged_in"] = True
            flash("Bienvenida a tu panel de Altubiah.", "success")
            return redirect(url_for("admin_dashboard"))
        flash("Contraseña incorrecta. Inténtalo de nuevo.", "error")
    return render_template("admin/login.html")


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin_logged_in", None)
    return redirect(url_for("index"))


@app.route("/admin")
@login_required
def admin_dashboard():
    posts = db.get_posts(status=None)
    courses = db.get_courses(status=None)
    enrollments = db.get_enrollments()
    pending = [e for e in enrollments if e["payment_status"] == "pending"]
    confirmed = [e for e in enrollments if e["payment_status"] == "confirmed"]
    settings = db.get_settings()
    revenue = sum(e["amount_eur"] for e in confirmed)
    payments_ready = bool(
        settings.get("bizum_phone")
        or settings.get("bank_iban")
        or (settings.get("redsys_enabled") == "1" and settings.get("redsys_fuc"))
    )
    return render_template(
        "admin/dashboard.html",
        total_posts=len(posts),
        total_courses=len(courses),
        pending_count=len(pending),
        confirmed_count=len(confirmed),
        total_revenue=revenue,
        recent_enrollments=enrollments[:5],
        payments_ready=payments_ready,
    )


@app.route("/admin/portada", methods=["GET", "POST"])
@login_required
def admin_landing():
    if request.method == "POST":
        keys = [
            "brand_name", "founder_name", "city", "address", "phone", "whatsapp",
            "email", "instagram_url", "youtube_url", "hero_badge", "hero_title",
            "hero_subtitle", "about_title", "about_text", "apenb_title", "apenb_text",
            "seo_title", "seo_description",
        ]
        updates = {k: (request.form.get(k) or "").strip() for k in keys}

        # Imagen principal opcional
        hero_file = request.files.get("hero_image_file")
        if hero_file and hero_file.filename:
            try:
                updates["hero_image"] = save_uploaded_file(hero_file, "portada")
            except ValueError as exc:
                flash(str(exc), "error")
                return redirect(url_for("admin_landing"))

        # Logo propio opcional (p. ej. el de Instagram)
        logo_file = request.files.get("brand_logo_file")
        if logo_file and logo_file.filename:
            try:
                updates["brand_logo"] = save_uploaded_file(logo_file, "logo")
            except ValueError as exc:
                flash(str(exc), "error")
                return redirect(url_for("admin_landing"))

        # Foto retrato opcional de Manuela (sección Sobre mí)
        founder_file = request.files.get("founder_photo_file")
        if founder_file and founder_file.filename:
            try:
                updates["founder_photo"] = save_uploaded_file(founder_file, "manuela")
            except ValueError as exc:
                flash(str(exc), "error")
                return redirect(url_for("admin_landing"))

        # Permitir borrar logo si se solicita
        if request.form.get("remove_logo") == "1":
            updates["brand_logo"] = ""

        # Servicios (4 tarjetas editables)
        titles = request.form.getlist("service_title")
        tags = request.form.getlist("service_tag")
        descs = request.form.getlist("service_desc")
        imgs = request.form.getlist("service_image")
        service_files = request.files.getlist("service_image_file")
        services = []
        for idx in range(len(titles)):
            if titles[idx].strip():
                img_path = imgs[idx].strip() if idx < len(imgs) else "/static/images/massage-wellness.png"
                if idx < len(service_files) and service_files[idx] and service_files[idx].filename:
                    try:
                        img_path = save_uploaded_file(service_files[idx], f"servicio-{idx+1}")
                    except ValueError:
                        pass
                services.append(
                    {
                        "title": titles[idx].strip(),
                        "tag": tags[idx].strip() if idx < len(tags) else "",
                        "description": descs[idx].strip() if idx < len(descs) else "",
                        "image": img_path,
                    }
                )
        updates["services_json"] = json.dumps(services, ensure_ascii=False)
        db.update_settings(updates)
        flash("Cambios guardados en la portada de Altubiah.", "success")
        return redirect(url_for("admin_landing"))

    settings = db.get_settings()
    return render_template("admin/landing_edit.html", settings=settings, services=db.get_services(settings))


@app.route("/admin/blog")
@login_required
def admin_blog():
    posts = db.get_posts(status=None)
    categories = db.get_categories()
    return render_template("admin/blog_list.html", posts=posts, categories=categories)


@app.route("/admin/blog/apartado", methods=["POST"])
@login_required
def admin_category_create():
    name = (request.form.get("name") or "").strip()
    description = (request.form.get("description") or "").strip()
    if name:
        slug = db.slugify(name)
        conn = db.get_conn()
        try:
            conn.execute(
                "INSERT INTO categories (name, slug, description) VALUES (?, ?, ?)",
                (name, slug, description),
            )
            conn.commit()
            flash(f"Apartado «{name}» creado correctamente.", "success")
        except Exception:
            flash("Ese apartado ya existe.", "error")
        finally:
            conn.close()
    return redirect(url_for("admin_blog"))


@app.route("/admin/blog/nuevo", methods=["GET", "POST"])
@app.route("/admin/blog/<int:post_id>/editar", methods=["GET", "POST"])
@login_required
def admin_blog_edit(post_id: int = None):
    post = db.get_post_by_id(post_id) if post_id else None
    if post_id and not post:
        abort(404)

    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        excerpt = (request.form.get("excerpt") or "").strip()
        content = request.form.get("content") or ""
        status = "published" if request.form.get("status") == "published" else "draft"
        category_id = request.form.get("category_id") or None
        cover_image = (request.form.get("cover_image") or "").strip()

        upload = request.files.get("cover_image_file")
        if upload and upload.filename:
            try:
                cover_image = save_uploaded_file(upload, "blog")
            except ValueError as exc:
                flash(str(exc), "error")
                return redirect(request.url)

        if not title:
            flash("El título es obligatorio.", "error")
            return redirect(request.url)

        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        reading = estimate_reading_minutes(content)
        conn = db.get_conn()
        if post:
            conn.execute(
                """
                UPDATE posts
                SET title=?, category_id=?, excerpt=?, content=?, cover_image=?, status=?, reading_minutes=?, updated_at=?
                WHERE id=?
                """,
                (title, category_id, excerpt, content, cover_image, status, reading, now, post["id"]),
            )
            flash("Artículo actualizado correctamente.", "success")
        else:
            base_slug = db.slugify(title)
            slug = base_slug
            counter = 2
            while conn.execute("SELECT 1 FROM posts WHERE slug = ?", (slug,)).fetchone():
                slug = f"{base_slug}-{counter}"
                counter += 1
            conn.execute(
                """
                INSERT INTO posts (title, slug, category_id, excerpt, content, cover_image, status, reading_minutes, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (title, slug, category_id, excerpt, content, cover_image or "/static/images/massage-wellness.png", status, reading, now, now),
            )
            flash("Nuevo artículo guardado.", "success")
        conn.commit()
        conn.close()
        return redirect(url_for("admin_blog"))

    categories = db.get_categories()
    rules_json = json.dumps(legal_checker.get_rules_for_js(), ensure_ascii=False)
    return render_template("admin/blog_edit.html", post=post, categories=categories, rules_json=rules_json)


@app.route("/admin/blog/<int:post_id>/borrar", methods=["POST"])
@login_required
def admin_blog_delete(post_id: int):
    conn = db.get_conn()
    conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))
    conn.commit()
    conn.close()
    flash("Artículo eliminado.", "success")
    return redirect(url_for("admin_blog"))


@app.route("/admin/cursos")
@login_required
def admin_cursos():
    courses = db.get_courses(status=None)
    conn = db.get_conn()
    counts = {}
    for c in courses:
        m = conn.execute("SELECT COUNT(*) FROM course_materials WHERE course_id = ?", (c["id"],)).fetchone()[0]
        e = conn.execute("SELECT COUNT(*) FROM enrollments WHERE course_id = ?", (c["id"],)).fetchone()[0]
        counts[c["id"]] = {"materials": m, "enrollments": e}
    conn.close()
    return render_template("admin/cursos_list.html", courses=courses, counts=counts)


@app.route("/admin/cursos/nuevo", methods=["GET", "POST"])
@app.route("/admin/cursos/<int:course_id>/editar", methods=["GET", "POST"])
@login_required
def admin_curso_edit(course_id: int = None):
    course = db.get_course_by_id(course_id) if course_id else None
    if course_id and not course:
        abort(404)

    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        subtitle = (request.form.get("subtitle") or "").strip()
        description = (request.form.get("description") or "").strip()
        syllabus = (request.form.get("syllabus") or "").strip()
        try:
            price_eur = float(request.form.get("price_eur") or 0)
        except ValueError:
            price_eur = 0.0
        duration_label = (request.form.get("duration_label") or "").strip()
        level = (request.form.get("level") or "Todos los niveles").strip()
        live_date = (request.form.get("live_date") or "").strip()
        cover_image = (request.form.get("cover_image") or "").strip()
        apenb_badge = 1 if request.form.get("apenb_badge") == "on" else 0
        zoom_url = (request.form.get("zoom_url") or "").strip()
        zoom_meeting_id = (request.form.get("zoom_meeting_id") or "").strip()
        zoom_pin = (request.form.get("zoom_pin") or "").strip()
        status = "published" if request.form.get("status") == "published" else "draft"

        upload = request.files.get("cover_image_file")
        if upload and upload.filename:
            try:
                cover_image = save_uploaded_file(upload, "curso")
            except ValueError as exc:
                flash(str(exc), "error")
                return redirect(request.url)

        if not title:
            flash("El título del curso es obligatorio.", "error")
            return redirect(request.url)

        conn = db.get_conn()
        if course:
            conn.execute(
                """
                UPDATE courses
                SET title=?, subtitle=?, description=?, syllabus=?, price_eur=?, duration_label=?,
                    level=?, live_date=?, cover_image=?, apenb_badge=?, zoom_url=?, zoom_meeting_id=?,
                    zoom_pin=?, status=?
                WHERE id=?
                """,
                (
                    title, subtitle, description, syllabus, price_eur, duration_label,
                    level, live_date, cover_image, apenb_badge, zoom_url, zoom_meeting_id,
                    zoom_pin, status, course["id"],
                ),
            )
            conn.commit()
            conn.close()
            flash("Curso y datos de Zoom actualizados.", "success")
            return redirect(url_for("admin_curso_edit", course_id=course["id"]))
        else:
            now = datetime.now().strftime("%Y-%m-%d %H:%M")
            base_slug = db.slugify(title)
            slug = base_slug
            counter = 2
            while conn.execute("SELECT 1 FROM courses WHERE slug = ?", (slug,)).fetchone():
                slug = f"{base_slug}-{counter}"
                counter += 1
            cur = conn.execute(
                """
                INSERT INTO courses (
                    title, slug, subtitle, description, syllabus, price_eur, duration_label,
                    level, live_date, cover_image, apenb_badge, zoom_url, zoom_meeting_id,
                    zoom_pin, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    title, slug, subtitle, description, syllabus, price_eur, duration_label,
                    level, live_date, cover_image or "/static/images/course-online.png", apenb_badge,
                    zoom_url, zoom_meeting_id, zoom_pin, status, now,
                ),
            )
            new_id = cur.lastrowid
            conn.commit()
            conn.close()
            flash("Curso creado. Ahora ya puedes subir vídeos y documentos PDF.", "success")
            return redirect(url_for("admin_curso_edit", course_id=new_id))

    materials = db.get_course_materials(course["id"]) if course else []
    rules_json = json.dumps(legal_checker.get_rules_for_js(), ensure_ascii=False)
    return render_template("admin/curso_edit.html", course=course, materials=materials, rules_json=rules_json)


@app.route("/admin/cursos/<int:course_id>/material", methods=["POST"])
@login_required
def admin_material_add(course_id: int):
    course = db.get_course_by_id(course_id)
    if not course:
        abort(404)
    title = (request.form.get("title") or "").strip()
    material_type = request.form.get("material_type", "video")
    if material_type not in {"video", "document"}:
        material_type = "document"
    description = (request.form.get("description") or "").strip()
    url = (request.form.get("url") or "").strip()

    upload = request.files.get("material_file")
    if upload and upload.filename:
        try:
            url = save_uploaded_file(upload, "video" if material_type == "video" else "doc")
        except ValueError as exc:
            flash(str(exc), "error")
            return redirect(url_for("admin_curso_edit", course_id=course_id))

    if not title or not url:
        flash("Indica un título y sube un archivo o pega un enlace.", "error")
        return redirect(url_for("admin_curso_edit", course_id=course_id))

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    conn = db.get_conn()
    conn.execute(
        """
        INSERT INTO course_materials (course_id, title, material_type, url, description, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (course_id, title, material_type, url, description, now),
    )
    conn.commit()
    conn.close()
    flash("Material añadido al aula del curso.", "success")
    return redirect(url_for("admin_curso_edit", course_id=course_id))


@app.route("/admin/material/<int:material_id>/borrar", methods=["POST"])
@login_required
def admin_material_delete(material_id: int):
    course_id = request.form.get("course_id", type=int)
    conn = db.get_conn()
    conn.execute("DELETE FROM course_materials WHERE id = ?", (material_id,))
    conn.commit()
    conn.close()
    flash("Material eliminado del curso.", "success")
    if course_id:
        return redirect(url_for("admin_curso_edit", course_id=course_id))
    return redirect(url_for("admin_cursos"))


@app.route("/admin/alumnos")
@login_required
def admin_alumnos():
    status_filter = request.args.get("estado") or None
    enrollments = db.get_enrollments(status=status_filter)
    return render_template("admin/alumnos.html", enrollments=enrollments, status_filter=status_filter)


@app.route("/admin/alumnos/<int:enrollment_id>/confirmar", methods=["POST"])
@login_required
def admin_alumno_confirmar(enrollment_id: int):
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    conn = db.get_conn()
    conn.execute(
        "UPDATE enrollments SET payment_status = 'confirmed', confirmed_at = ? WHERE id = ?",
        (now, enrollment_id),
    )
    conn.commit()
    conn.close()
    flash("Pago confirmado. La persona ya tiene acceso al enlace y PIN de Zoom en Mi Aula.", "success")
    return redirect(url_for("admin_alumnos"))


@app.route("/admin/alumnos/<int:enrollment_id>/diploma", methods=["POST"])
@login_required
def admin_alumno_emitir_diploma(enrollment_id: int):
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    conn = db.get_conn()
    conn.execute(
        "UPDATE enrollments SET payment_status = 'confirmed', confirmed_at = COALESCE(NULLIF(confirmed_at, ''), ?), completed_at = ? WHERE id = ?",
        (now, now, enrollment_id),
    )
    conn.commit()
    conn.close()
    flash("Curso marcado como finalizado. El diploma PDF ya está disponible para descargar en Mi Aula.", "success")
    return redirect(url_for("admin_alumnos"))


@app.route("/admin/pagos", methods=["GET", "POST"])
@login_required
def admin_pagos():
    if request.method == "POST":
        updates = {
            "bizum_enabled": "1" if request.form.get("bizum_enabled") == "on" else "0",
            "bizum_phone": (request.form.get("bizum_phone") or "").strip(),
            "bizum_note": (request.form.get("bizum_note") or "").strip(),
            "transfer_enabled": "1" if request.form.get("transfer_enabled") == "on" else "0",
            "bank_name": (request.form.get("bank_name") or "Caja Rural").strip(),
            "bank_holder": (request.form.get("bank_holder") or "").strip(),
            "bank_iban": (request.form.get("bank_iban") or "").strip(),
            "transfer_note": (request.form.get("transfer_note") or "").strip(),
            "redsys_enabled": "1" if request.form.get("redsys_enabled") == "on" else "0",
            "redsys_mode": request.form.get("redsys_mode", "test"),
            "redsys_fuc": (request.form.get("redsys_fuc") or "").strip(),
            "redsys_terminal": (request.form.get("redsys_terminal") or "001").strip(),
            "redsys_secret": (request.form.get("redsys_secret") or "").strip(),
        }
        if request.form.get("new_admin_password", "").strip():
            updates["admin_password"] = request.form.get("new_admin_password").strip()
        db.update_settings(updates)
        flash("Configuración de pagos guardada correctamente.", "success")
        return redirect(url_for("admin_pagos"))

    return render_template("admin/pagos.html", settings=db.get_settings())


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5050)), debug=True)
