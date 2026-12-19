"""
Capa de datos SQLite para Altubiah (Linares, Jaén).
Diseñada para migrarse fácilmente a PostgreSQL cuando el proyecto crezca.
"""
import json
import os
import re
import sqlite3
import unicodedata
from datetime import datetime
from typing import Any, Dict, List, Optional

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "altubiah.db")


def get_conn() -> sqlite3.Connection:
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^a-zA-Z0-9\s-]", "", text).strip().lower()
    return re.sub(r"[-\s]+", "-", text) or "entrada"


def init_db() -> None:
    conn = get_conn()
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            slug TEXT NOT NULL UNIQUE,
            description TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            slug TEXT NOT NULL UNIQUE,
            category_id INTEGER,
            excerpt TEXT DEFAULT '',
            content TEXT NOT NULL,
            cover_image TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'published',
            reading_minutes INTEGER DEFAULT 4,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            slug TEXT NOT NULL UNIQUE,
            subtitle TEXT DEFAULT '',
            description TEXT NOT NULL,
            syllabus TEXT DEFAULT '',
            price_eur REAL NOT NULL DEFAULT 0,
            duration_label TEXT DEFAULT '',
            level TEXT DEFAULT 'Todos los niveles',
            live_date TEXT DEFAULT '',
            cover_image TEXT DEFAULT '',
            apenb_badge INTEGER NOT NULL DEFAULT 0,
            zoom_url TEXT DEFAULT '',
            zoom_meeting_id TEXT DEFAULT '',
            zoom_pin TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'published',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS course_materials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            material_type TEXT NOT NULL, -- 'video' | 'document'
            url TEXT NOT NULL,
            description TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS enrollments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER NOT NULL,
            student_name TEXT NOT NULL,
            student_email TEXT NOT NULL,
            student_phone TEXT DEFAULT '',
            payment_method TEXT NOT NULL, -- 'bizum' | 'transferencia' | 'redsys'
            payment_status TEXT NOT NULL DEFAULT 'pending', -- 'pending' | 'confirmed'
            amount_eur REAL NOT NULL,
            notes TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            confirmed_at TEXT DEFAULT '',
            FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
        );
        """
    )

    # Migracion segura: asegurar columna completed_at para emision de diplomas PDF
    cols = [r["name"] for r in cur.execute("PRAGMA table_info(enrollments)").fetchall()]
    if "completed_at" not in cols:
        cur.execute("ALTER TABLE enrollments ADD COLUMN completed_at TEXT DEFAULT ''")

    # Seed settings only if empty
    cur.execute("SELECT COUNT(*) FROM settings")
    if cur.fetchone()[0] == 0:
        default_settings = {
            "brand_name": "Altubiah",
            "founder_name": "Manuela López Parra",
            "city": "Linares, Jaén",
            "address": "Linares (Jaén) ? Dirección exacta previa cita",
            "phone": "",
            "whatsapp": "",
            "email": "hola@altubiah.es",
            "instagram_url": "https://www.instagram.com/manuelalopezparra/",
            "youtube_url": "",
            "hero_badge": "Centro de Bienestar · Más de 10 años en Linares",
            "hero_title": "En equilibrio cuerpo, mente y energía natural",
            "hero_subtitle": "Masajes de bienestar, talleres presenciales y formación online acreditada junto a la escuela colaboradora y APENB. Cuidamos el equilibrio entre cuerpo, mente y presencia en Linares.",
            "hero_image": "/static/images/hero-altubiah.png",
            "about_title": "Más de una década dedicando tiempo y escucha",
            "about_text": "Altubiah nace de la mano de Manuela López Parra en Linares (Jaén) como un refugio cercano donde desacelerar, habitar el cuerpo con serenidad y reconectar con los ritmos naturales. A lo largo de más de diez años, el espacio ha ido creciendo a través de sesiones individuales de masaje, círculos de aprendizaje, rituales estacionales y talleres prácticos que ahora también llegan en formato online en directo por Zoom.",
            "services_json": json.dumps(
                [
                    {
                        "title": "Masajes de bienestar",
                        "tag": "Presencial · Linares",
                        "description": "Sesiones pausadas con aceites esenciales, piedras templadas y maniobras suaves orientadas al descanso profundo y al alivio de la tensión cotidiana.",
                        "image": "/static/images/massage-wellness.png",
                    },
                    {
                        "title": "Talleres y círculos",
                        "tag": "Grupos reducidos",
                        "description": "Encuentros presenciales de respiración, presencia, rituales estacionales, aromaterapia y hábitos naturales en un ambiente cercano y respetuoso.",
                        "image": "/static/images/workshop-circle.png",
                    },
                    {
                        "title": "Cursos online en directo",
                        "tag": "Zoom + Grabaciones",
                        "description": "Formación estructurada por videoconferencia con acceso a enlace y PIN privado. Al finalizar, cada alumno dispone de la grabación y el material en PDF en su aula.",
                        "image": "/static/images/course-online.png",
                    },
                    {
                        "title": "Acompañamiento natural",
                        "tag": "Enfoque no sanitario",
                        "description": "Orientación de rutinas de descanso, cuidado corporal y bienestar cotidiano con formación certificada en el marco privado de la naturopatía (APENB).",
                        "image": "/static/images/hero-altubiah.png",
                    },
                ],
                ensure_ascii=False,
            ),
            "apenb_title": "Formación respaldada en el ámbito de la naturopatía",
            "apenb_text": "En Altubiah cuidamos la transparencia. Trabajamos con programas certificados por una escuela colaboradora en el marco de la Asociación Profesional Española de Naturopatía y Bioterapia (APENB). Nuestros servicios y cursos son de carácter privado y no sanitario, orientados al bienestar, la educación en hábitos saludables y el crecimiento personal.",
            "admin_password": os.environ.get("ALTUBIAH_ADMIN_PASSWORD", "altubiah2026"),
            # Pagos configurables desde el panel de Manuela
            "bizum_enabled": "1",
            "bizum_phone": "",
            "bizum_note": "Al realizar tu Bizum indica tu nombre completo y el nombre del curso en el concepto.",
            "transfer_enabled": "1",
            "bank_name": "Caja Rural",
            "bank_holder": "Manuela López Parra",
            "bank_iban": "",
            "transfer_note": "Envíanos el justificante por email o WhatsApp para confirmar tu plaza y enviarte el enlace de Zoom.",
            "redsys_enabled": "0",
            "redsys_mode": "test",
            "redsys_fuc": "",
            "redsys_terminal": "001",
            "redsys_secret": "",
            "seo_title": "Altubiah · Masajes, Talleres de Bienestar y Cursos Online en Linares",
            "seo_description": "Altubiah, el espacio de Manuela López Parra en Linares (Jaén). Más de 10 años en masajes de bienestar, talleres presenciales y cursos online en directo por Zoom.",
        }
        cur.executemany(
            "INSERT INTO settings (key, value) VALUES (?, ?)",
            list(default_settings.items()),
        )

    # Seed categories
    cur.execute("SELECT COUNT(*) FROM categories")
    if cur.fetchone()[0] == 0:
        categories = [
            ("Bienestar natural", "bienestar-natural", "Hábitos sencillos y cuidados cotidianos para equilibrar el día a día."),
            ("Rituales y energía", "rituales-y-energia", "Pausas conscientes, respiraciones y prácticas suaves para cada estación."),
            ("Agenda Linares", "agenda-linares", "Talleres presenciales, encuentros y novedades en nuestro espacio de Linares."),
            ("Formación", "formacion", "Guías, recomendaciones y novedades sobre nuestros cursos online."),
        ]
        cur.executemany(
            "INSERT INTO categories (name, slug, description) VALUES (?, ?, ?)",
            categories,
        )

    # Seed blog posts
    cur.execute("SELECT COUNT(*) FROM posts")
    if cur.fetchone()[0] == 0:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        cur.execute("SELECT id, slug FROM categories")
        cat_map = {r["slug"]: r["id"] for r in cur.fetchall()}

        posts = [
            (
                "El arte de la pausa: por qué regalar una hora al cuerpo cambia tu semana",
                "el-arte-de-la-pausa-masaje-bienestar-linares",
                cat_map.get("bienestar-natural"),
                "Vivimos tan rápido que casi olvidamos cómo se siente la calma real. Una reflexión cercana sobre el descanso consciente y los pequeños rituales de cuidado.",
                """<h2>Volver a escuchar el ritmo propio</h2>
<p>En estos más de diez años acompañando a personas en Linares, hay una frase que se repite casi en cada encuentro: <em>«no sabía lo tensos que tenía los hombros hasta que me detuve un momento»</em>.</p>
<p>Cuando dedicamos una hora sin prisas, sin pantallas y en un ambiente cálido con aromas suaves, el cuerpo recuerda su ritmo natural de descanso. No se trata de buscar soluciones mágicas, sino de crear un hábito amable y constante.</p>
<h3>Tres gestos sencillos para hoy</h3>
<ul>
<li><strong>Respira lento antes de empezar el día:</strong> cinco inhalaciones profundas antes de mirar el teléfono.</li>
<li><strong>Luz cálida al atardecer:</strong> una vela o lámpara suave ayuda a bajar el ritmo antes de dormir.</li>
<li><strong>Aroma natural:</strong> lavanda o romero en un difusor convierten un espacio cotidiano en un pequeño refugio.</li>
</ul>
<blockquote>El bienestar no siempre empieza con un gran cambio; a veces comienza simplemente permitiendo una pausa.</blockquote>""",
                "/static/images/massage-wellness.png",
                "published",
                3,
                now,
                now,
            ),
            (
                "Cómo preparar tu espacio en casa para un taller online en directo",
                "preparar-espacio-taller-online-zoom",
                cat_map.get("formacion"),
                "Consejos prácticos para disfrutar al máximo de nuestras sesiones por Zoom y aprovechar después las grabaciones y el material en PDF.",
                """<h2>Tu pequeño rincón de aprendizaje</h2>
<p>Aprender en directo desde casa tiene una ventaja preciosa: puedes mantener la serenidad de tu propio hogar mientras compartes espacio con el grupo y con la guía paso a paso.</p>
<ul>
<li>Ten a mano una taza de infusión caliente y tu cuaderno de notas.</li>
<li>Coloca el ordenador o la tablet en un lugar tranquilo y ten preparado tu <strong>enlace de Zoom y tu PIN</strong> unos minutos antes.</li>
<li>Recuerda que al terminar la reunión subiremos la grabación y los apuntes en PDF a tu área privada para que repases a tu ritmo.</li>
</ul>""",
                "/static/images/course-online.png",
                "published",
                3,
                now,
                now,
            ),
            (
                "Encuentros de temporada y círculos en nuestro espacio de Linares",
                "encuentros-temporada-circulos-linares",
                cat_map.get("agenda-linares"),
                "Así son los talleres en grupos reducidos que organizamos cada mes en Altubiah: cercanía, escucha, infusiones y prácticas sencillas para llevarte a casa.",
                """<h2>Aprender en grupo pequeño</h2>
<p>En Altubiah creemos en los círculos cuidados, donde cada persona tiene tiempo para preguntar, compartir y experimentar sin prisas. Por eso las plazas presenciales en Linares siempre son reducidas.</p>
<p>Si te apetece venir al próximo encuentro o proponer una fecha para un grupo de amigas o compañeras, escríbenos desde el apartado de contacto.</p>""",
                "/static/images/workshop-circle.png",
                "published",
                2,
                now,
                now,
            ),
        ]
        cur.executemany(
            """
            INSERT INTO posts (title, slug, category_id, excerpt, content, cover_image, status, reading_minutes, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            posts,
        )

    # Seed online courses
    cur.execute("SELECT COUNT(*) FROM courses")
    if cur.fetchone()[0] == 0:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        courses = [
            (
                "Iniciación al Masaje de Bienestar y Presencia",
                "iniciacion-masaje-bienestar-presencia",
                "Aprende maniobras suaves, preparación del espacio y escucha corporal desde cero.",
                "Un curso práctico y cercano pensado para quienes desean aprender el arte del masaje relajante y el cuidado del entorno en casa o como primera toma de contacto en el ámbito del bienestar. Incluye clase en directo por Zoom, turno de preguntas, grabación posterior y dossier en PDF.",
                "Módulo 1 · Preparación del espacio, luz, temperatura y aceites esenciales\nMódulo 2 · Respiración y postura consciente de quien realiza la sesión\nMódulo 3 · Secuencia suave de espalda, cuello y hombros\nMódulo 4 · Cierre armónico, silencio y cuidado posterior",
                65.0,
                "4 semanas · 4 clases en directo",
                "Iniciación",
                "Próxima convocatoria · Sábados 10:30 h (CET)",
                "/static/images/massage-wellness.png",
                1,
                "https://zoom.us/j/00000000000",
                "842 1930 5512",
                "ALTUBIAH26",
                "published",
                now,
            ),
            (
                "Rituales Estacionales y Aromaterapia Cotidiana",
                "rituales-estacionales-aromaterapia-cotidiana",
                "Descubre cómo acompañar cada estación con aromas naturales, infusiones y pausas conscientes.",
                "Taller formativo en formato online para crear tus propios rituales de bienestar en casa de forma segura y sencilla. Exploraremos esencias suaves, cómo preparar el ambiente y rutinas semanales de calma. Todos los alumnos reciben acceso a la grabación de Zoom y guías descargables.",
                "Módulo 1 · Fundamentos seguros de los aceites esenciales en el hogar\nMódulo 2 · Aromas y rutinas para otoño e invierno\nMódulo 3 · Aromas y frescura para primavera y verano\nMódulo 4 · Creación de tu cuaderno anual de rituales",
                45.0,
                "2 sesiones de 2 horas en directo",
                "Todos los niveles",
                "Próxima convocatoria · Viernes 18:30 h (CET)",
                "/static/images/workshop-circle.png",
                1,
                "https://zoom.us/j/00000000001",
                "915 4421 0087",
                "AROMA26",
                "published",
                now,
            ),
            (
                "Introducción a los Hábitos de Bienestar Natural",
                "introduccion-habitos-bienestar-natural",
                "Bases prácticas de descanso, respiración y autocuidado diario en el marco no sanitario.",
                "Un recorrido estructurado y claro para integrar hábitos saludables en tu día a día y comprender la filosofía natural del cuidado preventivo. Contenido orientativo y educativo, impartido en directo por Zoom con material de apoyo descargable.",
                "Módulo 1 · Qué es el enfoque natural de bienestar y su marco legal en España\nMódulo 2 · Ritmos de descanso y pausas reparadoras\nMódulo 3 · Organización semanal del autocuidado\nMódulo 4 · Preguntas en directo y conclusiones",
                55.0,
                "3 sesiones en directo + PDFs",
                "Todos los niveles",
                "Fechas bajo inscripción",
                "/static/images/course-online.png",
                1,
                "https://zoom.us/j/00000000002",
                "730 8821 9014",
                "NATURAL26",
                "published",
                now,
            ),
        ]
        cur.executemany(
            """
            INSERT INTO courses (
                title, slug, subtitle, description, syllabus, price_eur, duration_label,
                level, live_date, cover_image, apenb_badge, zoom_url, zoom_meeting_id,
                zoom_pin, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            courses,
        )

        # Sample materials & demo enrollment so Felipe can test /mi-aula immediately
        cur.execute("SELECT id FROM courses WHERE slug = ?", ("iniciacion-masaje-bienestar-presencia",))
        first_course = cur.fetchone()
        if first_course:
            cid = first_course["id"]
            cur.executemany(
                """
                INSERT INTO course_materials (course_id, title, material_type, url, description, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        cid,
                        "Dossier de bienvenida ? Preparación del espacio (PDF ejemplo)",
                        "document",
                        "/static/docs/guia-bienvenida-altubiah.txt",
                        "Guía de ejemplo que Manuela podrá sustituir o ampliar con sus propios PDFs desde el panel.",
                        now,
                    ),
                    (
                        cid,
                        "Grabación sesión 1 (ejemplo ? sustitúyela tras el Zoom)",
                        "video",
                        "https://www.youtube.com/embed/ScMzIvxBSi4",
                        "Cuando termine la reunión de Zoom, Manuela puede subir aquí el archivo MP4 o pegar el enlace de la grabación.",
                        now,
                    ),
                ],
            )
            cur.execute(
                """
                INSERT INTO enrollments (
                    course_id, student_name, student_email, student_phone,
                    payment_method, payment_status, amount_eur, notes, created_at, confirmed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cid,
                    "Alumna de prueba",
                    "alumno@altubiah.es",
                    "600 000 000",
                    "bizum",
                    "confirmed",
                    65.0,
                    "Inscripción de demostración para probar el Área de Alumno y el acceso a Zoom.",
                    now,
                    now,
                ),
            )

    conn.commit()
    conn.close()


def get_settings() -> Dict[str, str]:
    conn = get_conn()
    rows = conn.execute("SELECT key, value FROM settings").fetchall()
    conn.close()
    return {r["key"]: r["value"] for r in rows}


def update_settings(updates: Dict[str, str]) -> None:
    conn = get_conn()
    for k, v in updates.items():
        conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (k, str(v)),
        )
    conn.commit()
    conn.close()


def get_services(settings: Dict[str, str]) -> List[Dict[str, str]]:
    try:
        data = json.loads(settings.get("services_json", "[]"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def get_categories() -> List[Dict[str, Any]]:
    conn = get_conn()
    rows = conn.execute(
        """
        SELECT c.*, COUNT(p.id) AS post_count
        FROM categories c
        LEFT JOIN posts p ON p.category_id = c.id AND p.status = 'published'
        GROUP BY c.id
        ORDER BY c.name ASC
        """
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_posts(status: Optional[str] = "published", category_slug: Optional[str] = None, limit: Optional[int] = None) -> List[Dict[str, Any]]:
    conn = get_conn()
    query = """
        SELECT p.*, c.name AS category_name, c.slug AS category_slug
        FROM posts p
        LEFT JOIN categories c ON c.id = p.category_id
        WHERE 1=1
    """
    params: List[Any] = []
    if status:
        query += " AND p.status = ?"
        params.append(status)
    if category_slug:
        query += " AND c.slug = ?"
        params.append(category_slug)
    query += " ORDER BY p.created_at DESC, p.id DESC"
    if limit:
        query += " LIMIT ?"
        params.append(limit)
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_post_by_slug(slug: str) -> Optional[Dict[str, Any]]:
    conn = get_conn()
    row = conn.execute(
        """
        SELECT p.*, c.name AS category_name, c.slug AS category_slug
        FROM posts p
        LEFT JOIN categories c ON c.id = p.category_id
        WHERE p.slug = ?
        """,
        (slug,),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def get_post_by_id(post_id: int) -> Optional[Dict[str, Any]]:
    conn = get_conn()
    row = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_courses(status: Optional[str] = "published") -> List[Dict[str, Any]]:
    conn = get_conn()
    query = "SELECT * FROM courses WHERE 1=1"
    params: List[Any] = []
    if status:
        query += " AND status = ?"
        params.append(status)
    query += " ORDER BY id ASC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_course_by_slug(slug: str) -> Optional[Dict[str, Any]]:
    conn = get_conn()
    row = conn.execute("SELECT * FROM courses WHERE slug = ?", (slug,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_course_by_id(course_id: int) -> Optional[Dict[str, Any]]:
    conn = get_conn()
    row = conn.execute("SELECT * FROM courses WHERE id = ?", (course_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_course_materials(course_id: int) -> List[Dict[str, Any]]:
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM course_materials WHERE course_id = ? ORDER BY material_type DESC, id DESC",
        (course_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_enrollments(status: Optional[str] = None) -> List[Dict[str, Any]]:
    conn = get_conn()
    query = """
        SELECT e.*, c.title AS course_title, c.slug AS course_slug,
               c.zoom_url, c.zoom_meeting_id, c.zoom_pin, c.live_date
        FROM enrollments e
        JOIN courses c ON c.id = e.course_id
        WHERE 1=1
    """
    params: List[Any] = []
    if status:
        query += " AND e.payment_status = ?"
        params.append(status)
    query += " ORDER BY e.id DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_enrollments_by_email(email: str) -> List[Dict[str, Any]]:
    conn = get_conn()
    rows = conn.execute(
        """
        SELECT e.*, c.title AS course_title, c.slug AS course_slug, c.cover_image,
               c.zoom_url, c.zoom_meeting_id, c.zoom_pin, c.live_date, c.duration_label
        FROM enrollments e
        JOIN courses c ON c.id = e.course_id
        WHERE lower(e.student_email) = lower(?)
        ORDER BY e.id DESC
        """,
        (email.strip(),),
    ).fetchall()
    result = []
    for r in rows:
        item = dict(r)
        if item["payment_status"] == "confirmed":
            mats = conn.execute(
                "SELECT * FROM course_materials WHERE course_id = ? ORDER BY material_type DESC, id DESC",
                (item["course_id"],),
            ).fetchall()
            item["materials"] = [dict(m) for m in mats]
        else:
            item["materials"] = []
        result.append(item)
    conn.close()
    return result
