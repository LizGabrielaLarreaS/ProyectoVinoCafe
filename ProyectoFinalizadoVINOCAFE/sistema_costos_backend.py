"""
================================================================
VINOSS - Backend Python (Flask) - Versión SQLite para PythonAnywhere
Sistema de Costos de Producción - Bolivia
================================================================
Adaptado de MySQL a SQLite para funcionar en cuentas gratuitas
de PythonAnywhere.

USUARIOS POR DEFECTO:
  - Viñedo  → contraseña: 12345  → fábrica de VINOS
  - Cafe    → contraseña: 12345  → fábrica de CAFÉ

CONTRASEÑA: Siempre es "12345". Solo acepta números.

PARA EJECUTAR:
  python app_sqlite.py
  Luego abrir http://localhost:5000 en el navegador.
================================================================
"""

from flask import Flask, request, jsonify, session, send_from_directory
import sqlite3
import os

# ================================================================
# CONFIGURACIÓN DE LA APLICACIÓN FLASK
# ================================================================
app = Flask(__name__, static_folder='.', static_url_path='')
app.secret_key = 'vinoss-secret-key-2026'

# Ruta de la base de datos SQLite
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'vinoss_db.sqlite')


# ================================================================
# BASE DE DATOS: CONEXIÓN E INICIALIZACIÓN (SQLite)
# ================================================================

def get_db():
    """Abre y retorna una conexión a la base de datos SQLite."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """
    Crea las tablas si no existen y llena los datos iniciales.
    """
    conn = get_db()
    cursor = conn.cursor()

    # -- TABLA: usuarios --
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS usuarios (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            modo     TEXT NOT NULL
        )
    ''')

    # -- TABLA: productos --
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS productos (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id      INTEGER NOT NULL,
            nombre          TEXT NOT NULL,
            lote            TEXT NOT NULL,
            anio            TEXT NOT NULL,
            modo            TEXT NOT NULL,
            fecha_creacion  DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
        )
    ''')

    # -- TABLA: costos --
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS costos (
            id                       INTEGER PRIMARY KEY AUTOINCREMENT,
            producto_id              INTEGER NOT NULL UNIQUE,
            mat6 REAL DEFAULT 0, mo6 REAL DEFAULT 0, gif6 REAL DEFAULT 0, ctp6 REAL DEFAULT 0,
            mat1 REAL DEFAULT 0, mo1 REAL DEFAULT 0, gif1 REAL DEFAULT 0, ctp1 REAL DEFAULT 0,
            mat2 REAL DEFAULT 0, mo2 REAL DEFAULT 0, gif2 REAL DEFAULT 0, ctp2 REAL DEFAULT 0,
            mat3 REAL DEFAULT 0, mo3 REAL DEFAULT 0, gif3 REAL DEFAULT 0, ctp3 REAL DEFAULT 0,
            mat5 REAL DEFAULT 0, mo5 REAL DEFAULT 0, gif5 REAL DEFAULT 0, ctp5 REAL DEFAULT 0,
            mat4 REAL DEFAULT 0, mo4 REAL DEFAULT 0, gif4 REAL DEFAULT 0, ctp4 REAL DEFAULT 0,
            total_materiales         REAL DEFAULT 0,
            total_mano_obra          REAL DEFAULT 0,
            total_gastos_indirectos  REAL DEFAULT 0,
            costo_total_produccion   REAL DEFAULT 0,
            precio_unitario_venta    REAL DEFAULT 0,
            margen_utilidad          REAL DEFAULT 30,
            cantidad_producida       REAL DEFAULT 1,
            FOREIGN KEY (producto_id) REFERENCES productos(id) ON DELETE CASCADE
        )
    ''')

    # Habilitar foreign keys en SQLite
    cursor.execute("PRAGMA foreign_keys = ON")

    # ----------------------------------------------------------------
    # USUARIOS POR DEFECTO
    # ----------------------------------------------------------------
    # Renombrar Viñeto a Viñedo si existe
    try:
        cursor.execute("UPDATE usuarios SET username = 'Viñedo' WHERE username = 'Viñeto'")
    except Exception as e:
        print("Error al renombrar usuario Viñeto a Viñedo:", e)

    try:
        cursor.execute("INSERT INTO usuarios (username, password, modo) VALUES (?, ?, ?)",
                       ('Viñedo', '12345', 'wine'))
    except sqlite3.IntegrityError:
        pass  # El usuario ya existía

    try:
        cursor.execute("INSERT INTO usuarios (username, password, modo) VALUES (?, ?, ?)",
                       ('Cafe', '12345', 'coffee'))
    except sqlite3.IntegrityError:
        pass  # El usuario ya existía

    # Forzar contraseña a '12345'
    cursor.execute("UPDATE usuarios SET password = '12345' WHERE username IN ('Viñedo', 'Cafe')")

    # ----------------------------------------------------------------
    # PRODUCTOS SEMILLA PARA EL VIÑEDO
    # ----------------------------------------------------------------
    cursor.execute("SELECT id FROM usuarios WHERE username='Viñedo'")
    vinedo = cursor.fetchone()
    if vinedo:
        vinedo_id = vinedo[0]
        vinos_predeterminados = [
            ('Tannat',      'L-01', '2024'),
            ('Syrah',       'L-01', '2024'),
            ('Vino blanco', 'L-01', '2024'),
        ]
        for nombre, lote, anio in vinos_predeterminados:
            cursor.execute(
                "SELECT id FROM productos WHERE nombre=? AND usuario_id=?", (nombre, vinedo_id)
            )
            existe = cursor.fetchone()
            if not existe:
                cursor.execute(
                    "INSERT INTO productos (usuario_id, nombre, lote, anio, modo) VALUES (?, ?, ?, ?, ?)",
                    (vinedo_id, nombre, lote, anio, 'wine')
                )
                prod_id = cursor.lastrowid
                cursor.execute("INSERT INTO costos (producto_id) VALUES (?)", (prod_id,))

    # ----------------------------------------------------------------
    # PRODUCTOS SEMILLA PARA LA FÁBRICA DE CAFÉ
    # ----------------------------------------------------------------
    cursor.execute("SELECT id FROM usuarios WHERE username='Cafe'")
    cafe = cursor.fetchone()
    if cafe:
        cafe_id = cafe[0]
        cafes_predeterminados = [
            ('Café orgánico variedad GEISHA',   'C-01', '2024'),
            ('Café orgánico variedad IPR-103',  'C-01', '2024'),
            ('Café orgánico variedad JAVA',     'C-01', '2024'),
            ('Café IPR-103 orgánico en grano',  'C-01', '2024'),
        ]
        for nombre, lote, anio in cafes_predeterminados:
            cursor.execute(
                "SELECT id FROM productos WHERE nombre=? AND usuario_id=?", (nombre, cafe_id)
            )
            existe = cursor.fetchone()
            if not existe:
                cursor.execute(
                    "INSERT INTO productos (usuario_id, nombre, lote, anio, modo) VALUES (?, ?, ?, ?, ?)",
                    (cafe_id, nombre, lote, anio, 'coffee')
                )
                prod_id = cursor.lastrowid
                cursor.execute("INSERT INTO costos (producto_id) VALUES (?)", (prod_id,))

    conn.commit()
    cursor.close()
    conn.close()


# ================================================================
# INICIALIZACIÓN AUTOMÁTICA DE LA BASE DE DATOS
# ================================================================
try:
    init_db()
except Exception as e:
    print("Aviso: No se pudo inicializar la base de datos automáticamente:", e)


# ================================================================
# RUTAS: PÁGINA PRINCIPAL
# ================================================================

@app.route('/')
def index():
    """Entrega el archivo HTML al navegador."""
    return send_from_directory('.', 'vinos_cafe_codigo.html')


# ================================================================
# RUTAS: AUTENTICACIÓN (LOGIN / LOGOUT)
# ================================================================

@app.route('/api/login', methods=['POST'])
def login():
    data     = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()

    if password != '12345':
        return jsonify({'success': False, 'message': 'Contraseña incorrecta'}), 401

    conn   = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM usuarios WHERE username = ?", (username,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()

    if user:
        session['user_id']  = user[0]  # id
        session['modo']     = user[3]  # modo
        session['username'] = user[1]  # username
        return jsonify({'success': True, 'modo': user[3], 'username': user[1]})
    else:
        return jsonify({'success': False, 'message': 'Usuario no encontrado'}), 401


@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'success': True})


@app.route('/api/session', methods=['GET'])
def check_session():
    if 'user_id' in session:
        return jsonify({'logged_in': True, 'modo': session['modo'], 'username': session['username']})
    return jsonify({'logged_in': False})


# ================================================================
# RUTAS: GESTIÓN DE PRODUCTOS (CRUD)
# ================================================================

@app.route('/api/productos', methods=['GET'])
def listar_productos():
    if 'user_id' not in session:
        return jsonify({'error': 'No autenticado'}), 401

    conn   = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM productos WHERE usuario_id = ? ORDER BY fecha_creacion DESC",
        (session['user_id'],)
    )
    productos = cursor.fetchall()
    cursor.close()
    conn.close()

    return jsonify([{
        'id':     p[0],
        'nombre': p[2],
        'lote':   p[3],
        'anio':   p[4],
        'modo':   p[5]
    } for p in productos])


@app.route('/api/productos', methods=['POST'])
def crear_producto():
    if 'user_id' not in session:
        return jsonify({'error': 'No autenticado'}), 401

    data   = request.get_json()
    nombre = data.get('nombre', '').strip()
    lote   = data.get('lote', '').strip()
    anio   = data.get('anio', '').strip()

    if not nombre or not lote or not anio:
        return jsonify({'error': 'Todos los campos son obligatorios'}), 400

    conn   = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO productos (usuario_id, nombre, lote, anio, modo) VALUES (?, ?, ?, ?, ?)",
        (session['user_id'], nombre, lote, anio, session['modo'])
    )
    producto_id = cursor.lastrowid

    cursor.execute("INSERT INTO costos (producto_id) VALUES (?)", (producto_id,))

    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'success': True, 'id': producto_id, 'nombre': nombre, 'lote': lote, 'anio': anio}), 201


@app.route('/api/productos/<int:producto_id>', methods=['DELETE'])
def eliminar_producto(producto_id):
    if 'user_id' not in session:
        return jsonify({'error': 'No autenticado'}), 401

    conn   = get_db()
    cursor = conn.cursor()
    # Primero borrar costos asociados
    cursor.execute("DELETE FROM costos WHERE producto_id = ?", (producto_id,))
    cursor.execute(
        "DELETE FROM productos WHERE id = ? AND usuario_id = ?",
        (producto_id, session['user_id'])
    )
    deleted = cursor.rowcount
    conn.commit()
    cursor.close()
    conn.close()

    if deleted:
        return jsonify({'success': True})
    return jsonify({'error': 'Producto no encontrado'}), 404


# ================================================================
# RUTAS: COSTOS (OBTENER Y GUARDAR)
# ================================================================

@app.route('/api/costos/<int:producto_id>', methods=['GET'])
def obtener_costos(producto_id):
    if 'user_id' not in session:
        return jsonify({'error': 'No autenticado'}), 401

    conn   = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM productos WHERE id = ? AND usuario_id = ?",
        (producto_id, session['user_id'])
    )
    producto = cursor.fetchone()

    if not producto:
        cursor.close()
        conn.close()
        return jsonify({'error': 'Producto no encontrado'}), 404

    cursor.execute("SELECT * FROM costos WHERE producto_id = ?", (producto_id,))
    c = cursor.fetchone()
    cursor.close()
    conn.close()

    # Convertir Row a dict para acceso por nombre
    c_dict = dict(c) if c else {}

    return jsonify({
        'producto': {
            'id':     producto[0],
            'nombre': producto[2],
            'lote':   producto[3],
            'anio':   producto[4]
        },
        'costos': {
            'mat6': c_dict.get('mat6', 0), 'mo6': c_dict.get('mo6', 0), 'gif6': c_dict.get('gif6', 0),
            'mat1': c_dict.get('mat1', 0), 'mo1': c_dict.get('mo1', 0), 'gif1': c_dict.get('gif1', 0),
            'mat2': c_dict.get('mat2', 0), 'mo2': c_dict.get('mo2', 0), 'gif2': c_dict.get('gif2', 0),
            'mat3': c_dict.get('mat3', 0), 'mo3': c_dict.get('mo3', 0), 'gif3': c_dict.get('gif3', 0),
            'mat5': c_dict.get('mat5', 0), 'mo5': c_dict.get('mo5', 0), 'gif5': c_dict.get('gif5', 0),
            'mat4': c_dict.get('mat4', 0), 'mo4': c_dict.get('mo4', 0), 'gif4': c_dict.get('gif4', 0),
            'ctp1': c_dict.get('ctp1', 0), 'ctp2': c_dict.get('ctp2', 0), 'ctp3': c_dict.get('ctp3', 0),
            'ctp4': c_dict.get('ctp4', 0), 'ctp5': c_dict.get('ctp5', 0), 'ctp6': c_dict.get('ctp6', 0),
            'total_materiales':        c_dict.get('total_materiales', 0),
            'total_mano_obra':         c_dict.get('total_mano_obra', 0),
            'total_gastos_indirectos': c_dict.get('total_gastos_indirectos', 0),
            'costo_total_produccion':  c_dict.get('costo_total_produccion', 0),
            'precio_unitario_venta':   c_dict.get('precio_unitario_venta', 0),
            'margen_utilidad':   c_dict.get('margen_utilidad', 30),
            'cantidad_producida': c_dict.get('cantidad_producida', 1)
        }
    })


@app.route('/api/costos/<int:producto_id>', methods=['PUT'])
def guardar_costos(producto_id):
    if 'user_id' not in session:
        return jsonify({'error': 'No autenticado'}), 401

    conn   = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM productos WHERE id = ? AND usuario_id = ?",
        (producto_id, session['user_id'])
    )
    producto = cursor.fetchone()

    if not producto:
        cursor.close()
        conn.close()
        return jsonify({'error': 'Producto no encontrado'}), 404

    d = request.get_json()

    mat6, mo6, gif6 = d.get('mat6',0), d.get('mo6',0), d.get('gif6',0)
    mat1, mo1, gif1 = d.get('mat1',0), d.get('mo1',0), d.get('gif1',0)
    mat2, mo2, gif2 = d.get('mat2',0), d.get('mo2',0), d.get('gif2',0)
    mat3, mo3, gif3 = d.get('mat3',0), d.get('mo3',0), d.get('gif3',0)
    mat5, mo5, gif5 = d.get('mat5',0), d.get('mo5',0), d.get('gif5',0)
    mat4, mo4, gif4 = d.get('mat4',0), d.get('mo4',0), d.get('gif4',0)

    try:
        margen = abs(float(d.get('margen_utilidad', 30)))
    except (ValueError, TypeError):
        margen = 30.0

    try:
        cantidad = abs(float(d.get('cantidad_producida', 1)))
    except (ValueError, TypeError):
        cantidad = 1.0

    if cantidad == 0:
        cantidad = 1.0

    ctp6 = mat6 + mo6 + gif6
    ctp1 = mat1 + mo1 + gif1
    ctp2 = mat2 + mo2 + gif2
    ctp3 = mat3 + mo3 + gif3
    ctp5 = mat5 + mo5 + gif5
    ctp4 = mat4 + mo4 + gif4

    total_mat  = mat6 + mat1 + mat2 + mat3 + mat5 + mat4
    total_mo   = mo6  + mo1  + mo2  + mo3  + mo5  + mo4
    total_gif  = gif6 + gif1 + gif2 + gif3 + gif5 + gif4
    costo_total = ctp6 + ctp1 + ctp2 + ctp3 + ctp5 + ctp4

    if margen >= 100:
        precio_venta = 0.0
    else:
        precio_venta = costo_total / (1 - margen / 100)

    cursor.execute('''
        UPDATE costos SET
            mat6=?, mo6=?, gif6=?, ctp6=?,
            mat1=?, mo1=?, gif1=?, ctp1=?,
            mat2=?, mo2=?, gif2=?, ctp2=?,
            mat3=?, mo3=?, gif3=?, ctp3=?,
            mat5=?, mo5=?, gif5=?, ctp5=?,
            mat4=?, mo4=?, gif4=?, ctp4=?,
            total_materiales=?, total_mano_obra=?, total_gastos_indirectos=?,
            costo_total_produccion=?, precio_unitario_venta=?,
            margen_utilidad=?, cantidad_producida=?
        WHERE producto_id=?
    ''', (
        mat6, mo6, gif6, ctp6,
        mat1, mo1, gif1, ctp1,
        mat2, mo2, gif2, ctp2,
        mat3, mo3, gif3, ctp3,
        mat5, mo5, gif5, ctp5,
        mat4, mo4, gif4, ctp4,
        total_mat, total_mo, total_gif,
        costo_total, precio_venta,
        margen, cantidad,
        producto_id
    ))
    conn.commit()
    cursor.close()
    conn.close()

    return jsonify({'success': True})


# ================================================================
# PUNTO DE ENTRADA
# ================================================================

if __name__ == '__main__':
    print("=" * 55)
    print("  VINOSS - Sistema de Costos de Producción")
    print("  Base de datos: SQLite (vinoss_db.sqlite)")
    print("  Usuarios: Viñedo (vinos) | Cafe (café)")
    print("  Contraseña: 12345")
    print("  Abrir en: http://localhost:5000")
    print("=" * 55)
    app.run(debug=True, port=5000)
