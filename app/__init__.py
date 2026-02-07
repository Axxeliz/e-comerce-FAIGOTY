import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from dotenv import load_dotenv

# 1. Cargar variables de entorno (.env)
load_dotenv()

# 2. Inicializar las extensiones (Se crean vacías aquí, se conectan en create_app)
db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()

# Configuración del Login
# Le dice a Flask cuál es la ruta para loguearse si un usuario no autorizado intenta entrar
login_manager.login_view = 'auth.login' 
login_manager.login_message_category = 'info'

def create_app():
    """
    Función 'Fábrica' que crea y configura la instancia de Flask
    """
    app = Flask(__name__)

    # 3. Configuración de la App
    # Usa una clave secreta segura desde .env o una por defecto para desarrollo
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'clave_secreta_por_defecto_dev')
    
    # Configuración de la Base de Datos (SQLite por defecto)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///ecommerce.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    # 4. Conectar extensiones con la app
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)

    # 5. Importar Modelos
    # Importamos los modelos aquí para que Flask-Migrate sepa que existen.
    # Se hace dentro de la función para evitar "referencias circulares".
    from .models import User

    # Configurar el cargador de usuarios para Flask-Login
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # 6. Registrar Blueprints (Rutas)

    from .routes.auth import auth_bp
    from .routes.public import public_bp
    from .routes.admin import admin_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(public_bp)
    app.register_blueprint(admin_bp)

    # CONTEXT PROCESSOR
    @app.context_processor
    def inject_categories():
        # Importamos aquí para evitar errores de referencia circular
        from .models import Category
        # Si la tabla no existe aún (primera ejecución), devolvemos lista vacía para que no falle
        try:
            categories = Category.query.all()
        except:
            categories = []
        return dict(all_categories=categories)
    

    return app