from flask import Blueprint, render_template, redirect, url_for, flash, request
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import login_user, logout_user, current_user, login_required
from app import db
from app.models import User
from app.forms import RegistrationForm, LoginForm

# Definimos el Blueprint (un grupo de rutas)
auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    # Si ya está logueado, lo mandamos al inicio
    if current_user.is_authenticated:
        return redirect(url_for('public.home')) # Asumiremos que existirá 'public.home'
    
    form = RegistrationForm()
    
    if form.validate_on_submit():
        # 1. Encriptar contraseña
        hashed_password = generate_password_hash(form.password.data)
        
        # 2. Crear nuevo usuario
        user = User(name=form.name.data, email=form.email.data, password_hash=hashed_password, phone=form.phone.data)
        
        # 3. Guardar en DB
        db.session.add(user)
        db.session.commit()
        
        flash('¡Tu cuenta ha sido creada! Ahora puedes ingresar.', 'success')
        return redirect(url_for('auth.login'))
        
    return render_template('auth/register.html', title='Registro', form=form)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('public.home'))
    
    form = LoginForm()
    
    if form.validate_on_submit():
        # Buscar usuario por email
        user = User.query.filter_by(email=form.email.data).first()
        
        # Verificar si existe y si la contraseña coincide con el hash
        if user and check_password_hash(user.password_hash, form.password.data):
            login_user(user, remember=form.remember.data)
            
            # Redirección inteligente: Si intentó entrar a una página protegida,
            # lo mandamos allí después del login. Si no, al home.
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('public.home'))
        else:
            flash('Error al ingresar. Por favor verifica tu email y contraseña.', 'danger')
            
    return render_template('auth/login.html', title='Ingreso', form=form)

@auth_bp.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('public.home'))