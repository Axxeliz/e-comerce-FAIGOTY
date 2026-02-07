from datetime import datetime
from flask_login import UserMixin
from . import db  # Importamos la instancia 'db' que creaste en __init__.py

favorites = db.Table('favorites',
    db.Column('user_id', db.Integer, db.ForeignKey('users.id'), primary_key=True),
    db.Column('product_id', db.Integer, db.ForeignKey('products.id'), primary_key=True))

# 1. MODELO DE CATEGORÍA
class Category(db.Model):
    __tablename__ = 'categories'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False, unique=True)
    
    # Relación: Una categoría tiene muchos productos.
    # 'backref' crea una propiedad oculta en Producto llamada 'category'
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
    is_admin = db.Column(db.Boolean, default=False)
    orders = db.relationship('Order', backref='customer', lazy=True)

    # Favoritos
    # Esto nos permite hacer: current_user.favorites (y nos da una lista de productos)
    favorites = db.relationship('Product', secondary=favorites, lazy='subquery',
        backref=db.backref('favorited_by', lazy=True))
# 3. MODELO DE PRODUCTO (Con Stock)
class Product(db.Model):
    __tablename__ = 'products'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    price = db.Column(db.Float, nullable=False)
    image_file = db.Column(db.String(100), nullable=False, default='default.jpg')
    stock = db.Column(db.Integer, default=0, nullable=False)
    
    # Clave Foránea para vincular con Categoría
    # Usamos nullable=True temporalmente para no romper productos viejos que no tienen categoría.
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)

    @property
    def is_available(self):
        return self.stock > 0

# 4. MODELO DE ORDEN
class Order(db.Model):
    __tablename__ = 'orders'
    
    id = db.Column(db.Integer, primary_key=True)
    date_ordered = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='Pendiente')
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    items = db.relationship('OrderItem', backref='order', lazy=True)

    @property
    def total_price(self):
        return sum(item.subtotal for item in self.items)

# 5. ÍTEM DE ORDEN
class OrderItem(db.Model):
    __tablename__ = 'order_items'
    
    id = db.Column(db.Integer, primary_key=True)
    quantity = db.Column(db.Integer, nullable=False)
    price_at_purchase = db.Column(db.Float, nullable=False)
    
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    
    product = db.relationship('Product')

    @property
    def subtotal(self):
        return self.quantity * self.price_at_purchase