import os
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-only-ganti-di-server')
app.config['UPLOAD_FOLDER'] = os.path.join(BASE_DIR, 'static', 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024
DB_PATH = os.path.join(BASE_DIR, 'database.db')

ADMIN_USERNAME = os.environ.get('ADMIN_USERNAME', 'admin')
ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD', 'password123')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    conn = get_db()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS berita (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            judul TEXT NOT NULL,
            kategori TEXT NOT NULL,
            konten TEXT NOT NULL,
            gambar TEXT,
            tanggal TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

# Dipanggil saat modul di-load, supaya jalan juga di gunicorn
init_db()

@app.route('/')
def index():
    conn = get_db()
    daftar_berita = conn.execute('SELECT * FROM berita ORDER BY id DESC').fetchall()
    conn.close()
    return render_template('index.html', berita=daftar_berita)

@app.route('/berita/<int:id>')
def detail_berita(id):
    conn = get_db()
    item = conn.execute('SELECT * FROM berita WHERE id = ?', (id,)).fetchone()
    conn.close()
    if item is None:
        return "Berita tidak ditemukan", 404
    return render_template('detail.html', item=item)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        if request.form['username'] == ADMIN_USERNAME and request.form['password'] == ADMIN_PASSWORD:
            session['logged_in'] = True
            return redirect(url_for('admin'))
        flash('Username atau password salah!')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    return redirect(url_for('index'))

@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    conn = get_db()
    if request.method == 'POST':
        judul = request.form['judul']
        kategori = request.form['kategori']
        konten = request.form['konten']
        tanggal = datetime.now().strftime('%d %B %Y')
        file = request.files.get('gambar')
        filename = ''
        if file and allowed_file(file.filename):
            filename = datetime.now().strftime('%Y%m%d%H%M%S_') + secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        conn.execute('INSERT INTO berita (judul, kategori, konten, gambar, tanggal) VALUES (?, ?, ?, ?, ?)',
                     (judul, kategori, konten, filename, tanggal))
        conn.commit()
        flash('Berita berhasil dipublikasikan!')
        return redirect(url_for('admin'))
    daftar_berita = conn.execute('SELECT * FROM berita ORDER BY id DESC').fetchall()
    conn.close()
    return render_template('admin.html', berita=daftar_berita)

@app.route('/hapus/<int:id>', methods=['POST'])
def hapus(id):
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    conn = get_db()
    item = conn.execute('SELECT gambar FROM berita WHERE id = ?', (id,)).fetchone()
    if item and item['gambar']:
        path_gambar = os.path.join(app.config['UPLOAD_FOLDER'], item['gambar'])
        if os.path.exists(path_gambar):
            os.remove(path_gambar)
    conn.execute('DELETE FROM berita WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash('Berita berhasil dihapus.')
    return redirect(url_for('admin'))

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
