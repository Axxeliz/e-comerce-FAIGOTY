from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, PasswordField, SubmitField, BooleanField, FloatField, TextAreaField, IntegerField, SelectField, SelectMultipleField, widgets
from wtforms.validators import DataRequired, Length, Email, EqualTo, ValidationError
from flask_login import current_user # <--- IMPORTANTE: Necesario para validar al editar perfil
from app.models import User

# FORMULARIO DE REGISTRO
class RegistrationForm(FlaskForm):
    name = StringField('Nombre', validators=[DataRequired(), Length(min=2, max=50)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    phone = StringField('Teléfono (Opcional)', validators=[Length(max=20)])
    password = PasswordField('Contraseña', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirmar Contraseña', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Registrarse')

    # Validación: Verificar que el email no exista ya
    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('Ese email ya está registrado. Por favor inicia sesión.')

# FORMULARIO DE LOGIN
class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Contraseña', validators=[DataRequired()])
    remember = BooleanField('Recuérdame')
    submit = SubmitField('Ingresar')

# FORMULARIO DE ACTUALIZAR PERFIL
class UpdateAccountForm(FlaskForm):
    name = StringField('Nombre Completo', validators=[DataRequired(), Length(min=2, max=20)])
    # Agregamos Email para que puedan corregirlo
    email = StringField('Email', validators=[DataRequired(), Email()])
    phone = StringField('Teléfono', validators=[DataRequired()])
    
    picture = FileField('Actualizar Foto de Perfil', validators=[
        FileAllowed(['jpg', 'png', 'jpeg'], '¡Solo imágenes JPG o PNG!')
    ])
    
    submit = SubmitField('Actualizar Perfil')

    # Validación Inteligente:
    # Solo lanza error si el email existe Y es diferente al que ya tiene el usuario
    def validate_email(self, email):
        if email.data != current_user.email:
            user = User.query.filter_by(email=email.data).first()
            if user:
                raise ValidationError('Ese email ya está ocupado por otra cuenta.')

# FORMULARIO DE PRODUCTOS
class ProductForm(FlaskForm):
    name = StringField('Nombre del Producto', validators=[DataRequired()])
    price = FloatField('Precio (Gs.)', validators=[DataRequired()])
    description = TextAreaField('Descripción', validators=[DataRequired()])
    stock = IntegerField('Cantidad en Stock', validators=[DataRequired()])
    # Colección
    model_type = StringField('Modelo / Colección (Opcional)')
    # Selectores Múltiples (Se llenarán dinámicamente en la ruta)
    colors = SelectMultipleField('Colores Disponibles', coerce=int)
    sizes = SelectMultipleField('Tallas Disponibles', coerce=int)
    category = SelectField('Categoría', coerce=int)
    image = FileField('Imagen Principal', validators=[FileAllowed(['jpg', 'png', 'jpeg'])])
    submit = SubmitField('Guardar Producto')

# FORMULARIO DE RESEÑAS
class ReviewForm(FlaskForm):
    rating = SelectField('Calificación', choices=[
        (5, '⭐⭐⭐⭐⭐ - Excelente'),
        (4, '⭐⭐⭐⭐ - Muy bueno'),
        (3, '⭐⭐⭐ - Regular'),
        (2, '⭐⭐ - Malo'),
        (1, '⭐ - Terrible')
    ], coerce=int, validators=[DataRequired()])
    
    content = TextAreaField('Tu opinión', validators=[DataRequired(), Length(min=5, max=500)])
    
    submit = SubmitField('Publicar Reseña')

# FORMULARIO DE CUPONES (Solo Admin)
class CouponForm(FlaskForm):
    code = StringField('Código del Cupón', validators=[DataRequired(), Length(min=3, max=20)])
    discount = IntegerField('Porcentaje de Descuento (%)', validators=[DataRequired()])
    submit = SubmitField('Crear Cupón')

# SOLICITAR RECUPERACIÓN (Solo Email)
class RequestResetForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    submit = SubmitField('Solicitar cambio de contraseña')

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user is None:
            raise ValidationError('No existe una cuenta con ese email. Debes registrarte primero.')

# CAMBIAR LA CONTRASEÑA (Password nuevo)
class ResetPasswordForm(FlaskForm):
    password = PasswordField('Nueva Contraseña', validators=[DataRequired()])
    confirm_password = PasswordField('Confirmar Contraseña',
                                     validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Restablecer Contraseña')