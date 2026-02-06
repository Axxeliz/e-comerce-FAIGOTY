from datetime import datetime
from flask_login import UserMixin
from . import db  # Importamos la instancia 'db' que creaste en __init__.py

# 1. MODELO DE USUARIO
class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    
    phone = db.Column(db.String(20), nullable=True) # Opcional
    
    is_admin = db.Column(db.Boolean, default=False)
    
    orders = db.relationship('Order', backref='customer', lazy=True)

# 2. MODELO DE PRODUCTO (Con Stock)
class Product(db.Model):
    __tablename__ = 'products'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    price = db.Column(db.Float, nullable=False)
    image_file = db.Column(db.String(100), nullable=False, default='default.jpg')
    stock = db.Column(db.Integer, default=0, nullable=False)
    
    @property
    def is_available(self):
        return self.stock > 0

# 3. MODELO DE ORDEN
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

# 4. ÍTEM DE ORDEN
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