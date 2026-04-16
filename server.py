import sqlite3
import json
import os
from datetime import datetime, timezone
from flask import Flask, request, jsonify, send_from_directory

# Optional PostgreSQL support
try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
    HAS_POSTGRES = True
except ImportError:
    HAS_POSTGRES = False

app = Flask(__name__)

# Config
DATABASE_URL = os.environ.get('DATABASE_URL')
PORT = int(os.environ.get('PORT', 3000))
LOCAL_DB = os.path.join(os.path.dirname(__file__), 'tasks.db')

def get_db():
    if DATABASE_URL and DATABASE_URL.startswith('postgres'):
        if not HAS_POSTGRES:
            raise ImportError("psycopg2 is required for PostgreSQL. Install with 'pip install psycopg2-binary'")
        # Fix for some providers that use postgres:// instead of postgresql://
        url = DATABASE_URL.replace('postgres://', 'postgresql://', 1)
        return psycopg2.connect(url, cursor_factory=RealDictCursor)
    else:
        conn = sqlite3.connect(LOCAL_DB)
        conn.row_factory = sqlite3.Row
        return conn

def db_execute(conn, query, params=None):
    """Universal executer that handles placeholder differences (? vs %s)"""
    is_postgres = HAS_POSTGRES and isinstance(conn, psycopg2.extensions.connection)
    
    if is_postgres:
        # Convert SQLite :name or ? to Postgres %(name)s or %s
        if params and isinstance(params, dict):
            for key in params.keys():
                query = query.replace(f':{key}', f'%({key})s')
        else:
            query = query.replace('?', '%s')
        
        cur = conn.cursor()
        cur.execute(query, params)
        return cur
    else:
        return conn.execute(query, params or [])

def init_db():
    with get_db() as conn:
        db_execute(conn, '''
            CREATE TABLE IF NOT EXISTS tasks (
                id        TEXT PRIMARY KEY,
                text      TEXT NOT NULL,
                done      INTEGER NOT NULL DEFAULT 0,
                created   TEXT NOT NULL,
                completed TEXT,
                deadline  TEXT,
                tags      TEXT NOT NULL DEFAULT '[]'
            )
        ''')
        # Migrate existing DBs that lack new columns
        for col, definition in [('deadline', 'TEXT'), ('tags', "TEXT NOT NULL DEFAULT '[]'")]:
            try:
                db_execute(conn, f'ALTER TABLE tasks ADD COLUMN {col} {definition}')
            except (sqlite3.OperationalError, Exception):
                pass  # column already exists or error in Postgres (which might already have it)
        conn.commit()

def row_to_dict(row):
    d = dict(row)
    d['done'] = bool(d['done'])
    raw_tags = d['tags']
    if isinstance(raw_tags, (list, dict)): # Some DBs return JSON directly
        d['tags'] = raw_tags
    else:
        d['tags'] = json.loads(str(raw_tags)) if raw_tags else []
    return d

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

# --- API ---

@app.route('/api/tasks', methods=['GET'])
def list_tasks():
    with get_db() as conn:
        cur = db_execute(conn, 'SELECT * FROM tasks ORDER BY created DESC')
        rows = cur.fetchall()
    return jsonify([row_to_dict(r) for r in rows])

@app.route('/api/tasks', methods=['POST'])
def create_task():
    data = request.get_json()
    tags = json.dumps(data.get('tags', []))
    task = {
        'id': data['id'],
        'text': data['text'],
        'done': 0,
        'created': data.get('created', datetime.now(timezone.utc).isoformat()),
        'completed': None,
        'deadline': data.get('deadline') or None,
        'tags': tags,
    }
    with get_db() as conn:
        db_execute(conn, 
            'INSERT INTO tasks (id, text, done, created, completed, deadline, tags) '
            'VALUES (:id, :text, :done, :created, :completed, :deadline, :tags)',
            task
        )
        conn.commit()
        row = db_execute(conn, 'SELECT * FROM tasks WHERE id = ?', (task['id'],)).fetchone()
    return jsonify(row_to_dict(row)), 201

@app.route('/api/tasks/<task_id>', methods=['PATCH'])
def update_task(task_id):
    data = request.get_json()
    with get_db() as conn:
        row = db_execute(conn, 'SELECT * FROM tasks WHERE id = ?', (task_id,)).fetchone()
        if not row:
            return jsonify({'error': 'Not found'}), 404
        
        done = data.get('done', bool(row['done']))
        completed = (
            datetime.now(timezone.utc).isoformat() if done and not row['done']
            else (None if not done else row['completed'])
        )
        text     = data.get('text', row['text'])
        deadline = data.get('deadline', row['deadline'])
        raw_tags = data.get('tags', None)
        tags     = json.dumps(raw_tags) if raw_tags is not None else row['tags']
        
        db_execute(conn, 
            'UPDATE tasks SET done = ?, completed = ?, text = ?, deadline = ?, tags = ? WHERE id = ?',
            (int(done), completed, text, deadline or None, tags, task_id)
        )
        conn.commit()
        updated = db_execute(conn, 'SELECT * FROM tasks WHERE id = ?', (task_id,)).fetchone()
    return jsonify(row_to_dict(updated))

@app.route('/api/tasks/<task_id>', methods=['DELETE'])
def delete_task(task_id):
    with get_db() as conn:
        db_execute(conn, 'DELETE FROM tasks WHERE id = ?', (task_id,))
        conn.commit()
    return '', 204

@app.route('/api/tasks/completed', methods=['DELETE'])
def clear_completed():
    with get_db() as conn:
        db_execute(conn, 'DELETE FROM tasks WHERE done = 1')
        conn.commit()
    return '', 204

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=PORT, debug=False)
