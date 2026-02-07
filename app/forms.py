from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed # <--- Necesario para subir fotos
from wtforms import StringField, PasswordField, SubmitField, BooleanField, FloatField, TextAreaField, IntegerField, SelectField # <--- Agregamos SelectField aquí
from wtforms.validators import DataRequired, Length, Email, EqualTo, ValidationError
from app.models import User

class RegistrationForm(FlaskForm):
    name = StringField('Nombre', validators=[DataRequired(), Length(min=2, max=50)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    phone = StringField('Teléfono (Opcional)', validators=[Length(max=20)])
    password = PasswordField('Contraseña', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirmar Contraseña', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Registrarse')

    # Validación personalizada: Verificar que el email no exista ya en la DB
    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('Ese email ya está registrado. Por favor inicia sesión.')

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Contraseña', validators=[DataRequired()])
    remember = BooleanField('Recuérdame') # Para mantener la sesión abierta
    submit = SubmitField('Ingresar')

class ProductForm(FlaskForm):
    name = StringField('Nombre del Producto', validators=[DataRequired()])
    price = FloatField('Precio', validators=[DataRequired()])
    stock = IntegerField('Stock Inicial', validators=[DataRequired()])
    description = TextAreaField('Descripción', validators=[DataRequired()])
    # Menú desplegable. 'coerce=int' convierte la selección en un número ID
    category = SelectField('Categoría', coerce=int, validators=[DataRequired()])
    image = FileField('Imagen del Producto', validators=[
        FileAllowed(['jpg', 'png', 'jpeg'], 'Solo imágenes JPG o PNG!')
    ])
    
    submit = SubmitField('Guardar Producto')