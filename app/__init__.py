import os 
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from dotenv import load_dotenv
from flask_mail import Mail 

# 2. Cargar variables de entorno (.env)
load_dotenv()

# 3. Inicializar extensiones 
db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
mail = Mail() # <--- Inicializamos Mail vacío

# Configuración del Login
login_manager.login_view = 'auth.login' 
login_manager.login_message_category = 'info'

def create_app():
    app = Flask(__name__)

    # 4. Configuración de la App
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'clave_secreta_por_defecto_dev')
    
    # Configuración de la Base de Datos
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///ecommerce.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    # CONFIGURACIÓN DE CORREO 
    app.config['MAIL_SERVER'] = os.getenv('MAIL_SERVER')
    app.config['MAIL_PORT'] = int(os.getenv('MAIL_PORT') or 587)
    app.config['MAIL_USE_TLS'] = os.getenv('MAIL_USE_TLS') == 'True'
    app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')
    app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')

    # 5. Conectar extensiones con la app
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    mail.init_app(app) 

    # 6. Importar Modelos
    from .models import User

    # Configurar el cargador de usuarios
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # 7. Registrar Blueprints (Rutas)
    from .routes.auth import auth_bp
    from .routes.public import public_bp
    from .routes.admin import admin_bp
    from .routes.errors import errors_bp  
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(public_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(errors_bp)   

    # 8. Context Processor 
    @app.context_processor 
    def inject_categories():
        from .models import Category
        try:
            # Intentamos cargar categorías
            categories = Category.query.all()
        except:
            categories = []
        return dict(all_categories=categories)
    
    return app