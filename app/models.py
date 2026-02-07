from datetime import datetime
from flask_login import UserMixin
from . import db
from flask import current_app
from itsdangerous import URLSafeTimedSerializer as Serializer # Para crear tokens seguros

# Tabla intermedia para Favoritos (Muchos a Muchos)
favorites = db.Table('favorites',
    db.Column('user_id', db.Integer, db.ForeignKey('users.id'), primary_key=True),
    db.Column('product_id', db.Integer, db.ForeignKey('products.id'), primary_key=True)
)

# 1. MODELO DE CATEGORÍA
class Category(db.Model):
    __tablename__ = 'categories'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False, unique=True)
    
    products = db.relationship('Product', backref='category', lazy=True)

    def __repr__(self):
        return f'<Category {self.name}>'

# 2. MODELO DE USUARIO
class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    image_file = db.Column(db.String(20), nullable=False, default='default_profile.jpg')
    is_admin = db.Column(db.Boolean, default=False)
    favorites = db.relationship('Product', secondary=favorites, lazy='subquery',
                                backref=db.backref('favorited_by', lazy=True))
    
    # MÉTODOS PARA RECUPERAR CONTRASEÑA
    def get_reset_token(self):
        # Crea un token que expira (por defecto usaremos el tiempo al verificar)
        s = Serializer(current_app.config['SECRET_KEY'])
        return s.dumps({'user_id': self.id}, salt='password-reset')

    @staticmethod
    def verify_reset_token(token, expires_sec=1800):
        # 1800 segundos = 30 minutos
        s = Serializer(current_app.config['SECRET_KEY'])
        try:
            user_id = s.loads(token, salt='password-reset', max_age=expires_sec)['user_id']
        except:
            return None # Token inválido o expirado
        return User.query.get(user_id)

# 3. MODELO DE PRODUCTO
class Product(db.Model):
    __tablename__ = 'products'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    price = db.Column(db.Float, nullable=False)
    image_file = db.Column(db.String(100), nullable=False, default='default.jpg')
    stock = db.Column(db.Integer, default=0, nullable=False)
    
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    
    reviews = db.relationship('Review', backref='product', lazy=True, cascade="all, delete-orphan")

    @property
    def is_available(self):
        return self.stock > 0

# 4. MODELO DE ORDEN
class Order(db.Model):
    __tablename__ = 'orders'
    
    id = db.Column(db.Integer, primary_key=True)
    date_ordered = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    status = db.Column(db.String(20), nullable=False, default='Pendiente')
    
    # Campos de Descuento
    discount_amount = db.Column(db.Float, default=0.0) 
    coupon_code = db.Column(db.String(20), nullable=True) 
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    user = db.relationship('User', backref=db.backref('orders', lazy=True))
    items = db.relationship('OrderItem', backref='order', lazy=True)

    @property
    def total_price(self):
        subtotal = sum(item.subtotal for item in self.items)
        # Protección contra valores nulos en bases de datos viejas
        discount = self.discount_amount if self.discount_amount is not None else 0.0
        return subtotal - discount
    
# 5. ÍTEM DE ORDEN
class OrderItem(db.Model):
    __tablename__ = 'order_items'
    
    id = db.Column(db.Integer, primary_key=True)
    quantity = db.Column(db.Integer, nullable=False)
    price_at_purchase = db.Column(db.Float, nullable=False)
    
    # Ahora sí funcionará porque Order tiene __tablename__='orders'
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    
    product = db.relationship('Product')

    @property
    def subtotal(self):
        return self.quantity * self.price_at_purchase

# 6. MODELO DE RESEÑA
class Review(db.Model):
    __tablename__ = 'reviews' 
    
    id = db.Column(db.Integer, primary_key=True)
    rating = db.Column(db.Integer, nullable=False)
    content = db.Column(db.Text, nullable=False)
    date_posted = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)

    author = db.relationship('User', backref=db.backref('reviews', lazy=True))

    # 7. MODELO DE CUPÓN
class Coupon(db.Model):
    __tablename__ = 'coupons'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False) # El código ej: "VERANO10"
    discount = db.Column(db.Integer, nullable=False)             # El porcentaje ej: 10 (10%)
    active = db.Column(db.Boolean, default=True)

# 8. MODELO DE LOG DE STOCKS
class StockLog(db.Model):
    __tablename__ = 'stock_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    change = db.Column(db.Integer, nullable=False)   # Ej: -1, +10, -5
    reason = db.Column(db.String(100), nullable=False) # Ej: "Venta Orden #4", "Ajuste Admin"
    
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    
    # Relación: Para poder hacer product.logs
    product = db.relationship('Product', backref=db.backref('logs', lazy=True, order_by="desc(StockLog.date)"))