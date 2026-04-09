import os
from functools import wraps

from dotenv import load_dotenv
from extensions import bcrypt, db, login_manager
from flask import (Flask, abort, flash, redirect, render_template, request,
                   url_for)
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_login import current_user, login_required, login_user, logout_user
from flask_talisman import Talisman
from flask_wtf.csrf import CSRFProtect
from forms import (ContactForm, LoginForm, RegistrationForm, TodoForm,
                   UploadForm)
from models import Todo, User
from werkzeug.utils import secure_filename

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('FLASK_SECRET_KEY')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'

app.config.update(
    SESSION_COOKIE_SECURE=False,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
)

db.init_app(app)
bcrypt.init_app(app)
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'danger'
csrf = CSRFProtect(app)

Talisman(app, content_security_policy=None, force_https=False)
limiter = Limiter(get_remote_address, app=app, default_limits=["200 per day", "50 per hour"])

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Task 5: RBAC Decorator
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            abort(403) # Forbidden
        return f(*args, **kwargs)
    return decorated_function

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

@app.route("/register", methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated: return redirect(url_for('hello_world'))
    form = RegistrationForm()
    if form.validate_on_submit():
        hashed_password = bcrypt.generate_password_hash(form.password.data).decode('utf-8')
        user = User(username=form.username.data, email=form.email.data, password=hashed_password)
        db.session.add(user)
        db.session.commit()
        flash('Account created!', 'success')
        return redirect(url_for('login'))
    return render_template('register.html', form=form)

@app.route("/login", methods=['GET', 'POST'])
@limiter.limit("5 per minute")
def login():
    if current_user.is_authenticated: return redirect(url_for('hello_world'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and bcrypt.check_password_hash(user.password, form.password.data):
            login_user(user)
            return redirect(url_for('hello_world'))
        flash('Login Unsuccessful. Check email and password.', 'danger')
    return render_template('login.html', form=form)

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route("/contact", methods=['GET', 'POST'])
@login_required
def contact():
    form = ContactForm()
    if form.validate_on_submit():
        current_user.phone, current_user.address, current_user.city = form.phone.data, form.address.data, form.city.data
        db.session.commit()
        flash('Contact details updated.', 'success')
        return redirect(url_for('hello_world'))
    elif request.method == 'GET':
        form.phone.data, form.address.data, form.city.data = current_user.phone, current_user.address, current_user.city
    return render_template('contact.html', form=form)

@app.route("/", methods=['GET', 'POST'])
@login_required
def hello_world():
    form = TodoForm()
    if form.validate_on_submit():
        todo = Todo(title=form.title.data, desc=form.desc.data, user_id=current_user.id)
        db.session.add(todo)
        db.session.commit()
        return redirect(url_for('hello_world'))
    allTodo = Todo.query.filter_by(user_id=current_user.id).all()
    return render_template('index.html', allTodo=allTodo, form=form)

@app.route("/update/<int:sno>", methods=['GET', 'POST'])
@login_required
def update(sno):
    todo = Todo.query.filter_by(sno=sno, user_id=current_user.id).first()
    if not todo: return redirect(url_for('hello_world'))
    form = TodoForm()
    if form.validate_on_submit():
        todo.title, todo.desc = form.title.data, form.desc.data
        db.session.commit()
        return redirect(url_for('hello_world'))
    elif request.method == 'GET':
        form.title.data, form.desc.data = todo.title, todo.desc
    return render_template('update.html', form=form, todo=todo)

@app.route("/delete/<int:sno>")
@login_required
def delete(sno):
    todo = Todo.query.filter_by(sno=sno, user_id=current_user.id).first()
    if todo:
        db.session.delete(todo)
        db.session.commit()
    return redirect(url_for('hello_world'))

@app.route('/upload', methods=['GET', 'POST'])
@login_required
def upload_file():
    form = UploadForm()
    if form.validate_on_submit():
        file = form.file.data
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            flash(f'File {filename} successfully uploaded.', 'success')
            return redirect(url_for('upload_file'))
        else:
            flash('Invalid file type.', 'danger')
    return render_template('upload.html', form=form)

# Task 5: Admin Dashboard Route
@app.route('/admin')
@login_required
@admin_required
def admin_dashboard():
    users = User.query.all()
    return render_template('admin.html', users=users)

# Task 5: Admin Delete User Route
@app.route('/admin/delete_user/<int:id>')
@login_required
@admin_required
def delete_user(id):
    if current_user.id == id:
        flash("You cannot delete your own admin account.", "danger")
        return redirect(url_for('admin_dashboard'))
    user = db.session.get(User, id)
    if user:
        db.session.delete(user)
        db.session.commit()
        flash(f"User {user.username} deleted successfully.", "success")
    return redirect(url_for('admin_dashboard'))

@app.route("/about")
def about(): return render_template('about.html')

@app.errorhandler(403)
def forbidden_error(e): return render_template('403.html'), 403

@app.errorhandler(404)
def page_not_found(e): return render_template('404.html'), 404

@app.errorhandler(500)
def internal_server_error(e): return render_template('500.html'), 500

if __name__ == '__main__':
    with app.app_context(): db.create_all()
    if not os.path.exists(app.config['UPLOAD_FOLDER']):
        os.makedirs(app.config['UPLOAD_FOLDER'])
    app.run(host='0.0.0.0', port=5000, debug=True)
