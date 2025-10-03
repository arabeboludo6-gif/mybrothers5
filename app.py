from flask import Flask, render_template, request, redirect, session
import json, os, uuid
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime

# Flask vai procurar templates na raiz
app = Flask(__name__, template_folder='.')

# Secret key via variável de ambiente
app.secret_key = os.getenv("SECRET_KEY", "fallback_key")

# Upload de fotos
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png','jpg','jpeg','gif'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

POSTS_FILE = 'posts.json'
USERS_FILE = 'users.json'

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.',1)[1].lower() in ALLOWED_EXTENSIONS

def load_json(file):
    if os.path.exists(file):
        with open(file,'r',encoding='utf-8') as f:
            return json.load(f)
    return []

def save_json(file, data):
    with open(file,'w',encoding='utf-8') as f:
        json.dump(data,f,ensure_ascii=False,indent=2)

@app.route('/')
def index():
    if 'user' not in session:
        return redirect('/login')
    posts = load_json(POSTS_FILE)
    posts.reverse()
    users = {u['nome']: u for u in load_json(USERS_FILE)}
    return render_template('index.html', posts=posts, users=users, user=session['user'])

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method=='POST':
        nome = request.form.get('nome')
        senha = request.form.get('senha')
        file = request.files.get('foto')
        if not nome or not senha or not file:
            return "Preencha tudo!"
        users = load_json(USERS_FILE)
        if any(u['nome']==nome for u in users):
            return "Usuário já existe!"
        if file and allowed_file(file.filename):
            filename = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
            path = f"{UPLOAD_FOLDER}/{filename}"
            file.save(path)
            users.append({
                'nome': nome,
                'senha': generate_password_hash(senha),
                'foto': path
            })
            save_json(USERS_FILE, users)
            return redirect('/login')
        else:
            return "Arquivo inválido!"
    return render_template('register.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        nome = request.form.get('nome')
        senha = request.form.get('senha')
        users = load_json(USERS_FILE)
        user = next((u for u in users if u['nome']==nome), None)
        if user and check_password_hash(user['senha'], senha):
            session['user']=nome
            return redirect('/')
        else:
            return "Nome ou senha incorretos!"
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user',None)
    return redirect('/login')

@app.route('/postar', methods=['POST'])
def postar():
    if 'user' not in session:
        return redirect('/login')
    titulo = request.form.get('titulo')
    conteudo = request.form.get('conteudo')
    if titulo and conteudo:
        posts = load_json(POSTS_FILE)
        posts.append({
            'titulo': titulo,
            'conteudo': conteudo,
            'autor': session['user'],
            'data': datetime.now().strftime("%d/%m/%Y %H:%M")
        })
        save_json(POSTS_FILE, posts)
    return redirect('/')

if __name__=='__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT',5000)), debug=True)
