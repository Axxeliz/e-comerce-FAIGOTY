from flask import Blueprint, render_template, redirect, url_for, flash, request
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import login_user, logout_user, current_user, login_required
from flask_mail import Message 
from app import db, mail      
from app.models import User
from app.forms import RegistrationForm, LoginForm, RequestResetForm, ResetPasswordForm
# Definimos el Blueprint (un grupo de rutas)
auth_bp = Blueprint('auth', __name__)

# RUTAS DE REGISTRO Y LOGIN

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    # Si ya está logueado, lo mandamos al inicio
    if current_user.is_authenticated:
        return redirect(url_for('public.home'))
    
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
            
            # Redirección inteligente
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('public.home'))
        else:
            flash('Error al ingresar. Por favor verifica tu email y contraseña.', 'danger')
            
    return render_template('auth/login.html', title='Ingreso', form=form)

@auth_bp.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('public.home'))

# RECUPERACIÓN DE CONTRASEÑA

def send_reset_email(user):
    token = user.get_reset_token()
    msg = Message('Solicitud para restablecer contraseña',
                  sender='noreply@faigoty.com', # O usa os.getenv('MAIL_USERNAME')
                  recipients=[user.email])
    
    msg.body = f'''Para restablecer tu contraseña, visita el siguiente enlace:
{url_for('auth.reset_token', token=token, _external=True)}

Si no hiciste esta solicitud, simplemente ignora este correo y no se harán cambios.
'''
    mail.send(msg)

@auth_bp.route("/reset_password", methods=['GET', 'POST'])
def reset_request():
    # Si ya está logueado, no tiene sentido recuperar contraseña
    if current_user.is_authenticated:
        return redirect(url_for('public.home'))
    
    form = RequestResetForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user:
            send_reset_email(user)
        # Mostramos el mensaje igual aunque el usuario no exista (por seguridad)
        flash('Se ha enviado un email con instrucciones para restablecer tu contraseña.', 'info')
        return redirect(url_for('auth.login'))
        
    return render_template('auth/reset_request.html', title='Restablecer Contraseña', form=form)

@auth_bp.route("/reset_password/<token>", methods=['GET', 'POST'])
def reset_token(token):
    if current_user.is_authenticated:
        return redirect(url_for('public.home'))
    
    # Verificamos el token usando el método estático del modelo User
    user = User.verify_reset_token(token)
    if user is None:
        flash('El token es inválido o ha expirado.', 'warning')
        return redirect(url_for('auth.reset_request'))
    
    form = ResetPasswordForm()
    if form.validate_on_submit():
        # 1. Encriptamos la NUEVA contraseña
        hashed_password = generate_password_hash(form.password.data)
        
        # 2. Actualizamos el usuario
        user.password_hash = hashed_password
        db.session.commit()
        
        flash('¡Tu contraseña ha sido actualizada! Ahora puedes iniciar sesión.', 'success')
        return redirect(url_for('auth.login'))
        
    return render_template('auth/reset_token.html', title='Cambiar Contraseña', form=form)