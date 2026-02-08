from datetime import datetime
from flask_login import UserMixin
from . import db
from flask import current_app
from itsdangerous import URLSafeTimedSerializer as Serializer

# TABLAS INTERMEDIAS (Many-to-Many)

# Favoritos: Relaciona Usuarios con Productos
# Nota: Mantenemos el nombre de la tabla 'favorites' en la BD, pero la relación lógica será 'wishlist'
favorites = db.Table('favorites',
    db.Column('user_id', db.Integer, db.ForeignKey('users.id'), primary_key=True),
    db.Column('product_id', db.Integer, db.ForeignKey('products.id'), primary_key=True)
)

# Relación Producto - Colores
product_colors = db.Table('product_colors',
    db.Column('product_id', db.Integer, db.ForeignKey('products.id'), primary_key=True),
    db.Column('color_id', db.Integer, db.ForeignKey('colors.id'), primary_key=True)
)

# Relación Producto - Tallas
product_sizes = db.Table('product_sizes',
    db.Column('product_id', db.Integer, db.ForeignKey('products.id'), primary_key=True),
    db.Column('size_id', db.Integer, db.ForeignKey('sizes.id'), primary_key=True)
)


# MODELOS DE ATRIBUTOS

class Color(db.Model):
    __tablename__ = 'colors'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(30), unique=True, nullable=False) # Ej: Dorado, Plata

    def __repr__(self):
        return f'<Color {self.name}>'

class Size(db.Model):
    __tablename__ = 'sizes'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(20), unique=True, nullable=False) # Ej: Talla 6, Ajustable

    def __repr__(self):
        return f'<Size {self.name}>'


# MODELOS PRINCIPALES

class Category(db.Model):
    __tablename__ = 'categories'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False, unique=True)
    products = db.relationship('Product', backref='category', lazy=True)

    def __repr__(self):
        return f'<Category {self.name}>'

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    image_file = db.Column(db.String(20), nullable=False, default='default_profile.jpg')
    is_admin = db.Column(db.Boolean, default=False)
    
    # --- CORRECCIÓN AQUÍ ---
    # Cambiamos el nombre de la variable de 'favorites' a 'wishlist' para coincidir con public.py
    wishlist = db.relationship('Product', secondary=favorites, lazy='subquery',
                                backref=db.backref('wished_by', lazy=True))
                                
    custom_requests = db.relationship('CustomOrder', backref='user', lazy=True) 
    
    def get_reset_token(self):
        s = Serializer(current_app.config['SECRET_KEY'])
        return s.dumps({'user_id': self.id}, salt='password-reset')

    @staticmethod
    def verify_reset_token(token, expires_sec=1800):
        s = Serializer(current_app.config['SECRET_KEY'])
        try:
            user_id = s.loads(token, salt='password-reset', max_age=expires_sec)['user_id']
        except:
            return None
        return User.query.get(user_id)

class Product(db.Model):
    __tablename__ = 'products'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    price = db.Column(db.Float, nullable=False)
    image_file = db.Column(db.String(100), nullable=False, default='default.jpg') # Imagen Principal
    stock = db.Column(db.Integer, default=0, nullable=False)
    model_type = db.Column(db.String(50), nullable=True) # Colección
    
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    
    # Relaciones
    images = db.relationship('ProductImage', backref='product', lazy=True, cascade="all, delete-orphan")
    reviews = db.relationship('Review', backref='product', lazy=True, cascade="all, delete-orphan")
    colors = db.relationship('Color', secondary=product_colors, backref='products')
    sizes = db.relationship('Size', secondary=product_sizes, backref='products')

    @property
    def is_available(self):
        return self.stock > 0

    def __repr__(self):
        return f'<Product {self.name}>'

class ProductImage(db.Model):
    """Modelo para la galería de imágenes adicionales de un producto"""
    __tablename__ = 'product_images'
    id = db.Column(db.Integer, primary_key=True)
    image_file = db.Column(db.String(100), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)

# SISTEMA DE PEDIDOS

class Order(db.Model):
    __tablename__ = 'orders'
    id = db.Column(db.Integer, primary_key=True)
    date_ordered = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    status = db.Column(db.String(20), nullable=False, default='Pendiente')
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    customer_name = db.Column(db.String(100), nullable=False)
    customer_email = db.Column(db.String(100), nullable=False)
    customer_phone = db.Column(db.String(20), nullable=False)
    
    shipping_address = db.Column(db.String(200), nullable=False)
    shipping_notes = db.Column(db.Text, nullable=True)
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
    
    payment_method = db.Column(db.String(50), nullable=False)
    payment_receipt = db.Column(db.String(100), nullable=True) 
    
    discount_amount = db.Column(db.Float, default=0.0) 
    coupon_code = db.Column(db.String(20), nullable=True) 

    items = db.relationship('OrderItem', backref='order', lazy=True, cascade="all, delete-orphan")

    @property
    def total_price(self):
        subtotal = sum(item.subtotal for item in self.items)
        discount = self.discount_amount if self.discount_amount is not None else 0.0
        return round(subtotal - discount, 2)

class OrderItem(db.Model):
    __tablename__ = 'order_items'
    id = db.Column(db.Integer, primary_key=True)
    quantity = db.Column(db.Integer, nullable=False)
    price_at_purchase = db.Column(db.Float, nullable=False)
    selected_color = db.Column(db.String(30), nullable=True)
    selected_size = db.Column(db.String(20), nullable=True)
    
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    product = db.relationship('Product')

    @property
    def subtotal(self):
        return self.quantity * self.price_at_purchase

# SOCIAL Y MARKETING

class Review(db.Model):
    __tablename__ = 'reviews' 
    id = db.Column(db.Integer, primary_key=True)
    rating = db.Column(db.Integer, nullable=False)
    content = db.Column(db.Text, nullable=False)
    date_posted = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    author = db.relationship('User', backref=db.backref('user_reviews', lazy=True))

class Coupon(db.Model):
    __tablename__ = 'coupons'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    discount = db.Column(db.Integer, nullable=False)
    active = db.Column(db.Boolean, default=True)

class StockLog(db.Model):
    __tablename__ = 'stock_logs'
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    change = db.Column(db.Integer, nullable=False)
    reason = db.Column(db.String(100), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    
    product = db.relationship('Product', backref=db.backref('logs', lazy=True, cascade="all, delete-orphan", order_by="desc(StockLog.date)"))

# PEDIDOS PERSONALIZADOS

class CustomOrder(db.Model):
    __tablename__ = 'custom_orders'
    id = db.Column(db.Integer, primary_key=True)
    date_requested = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    # Opcional: Relación con usuario registrado
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    
    customer_name = db.Column(db.String(100), nullable=False)
    customer_email = db.Column(db.String(100), nullable=False)
    customer_phone = db.Column(db.String(20), nullable=False)
    
    material_stainless_steel = db.Column(db.Boolean, default=False)
    has_natural_stones = db.Column(db.Boolean, default=False)
    has_pearls = db.Column(db.Boolean, default=False)
    details = db.Column(db.Text, nullable=True)
    
    reference_image = db.Column(db.String(100), nullable=True)
    status = db.Column(db.String(20), default='Pendiente')