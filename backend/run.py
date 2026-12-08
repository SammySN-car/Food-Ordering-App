from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from flask_restful import Api
from flask_jwt_extended import JWTManager
from flask_mail import Mail
from backend.utils.db import db
import os
from werkzeug.security import generate_password_hash

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "http://localhost:5173"}}, supports_credentials=True)

# Mail config (unused/stubs)
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 465
app.config['MAIL_USERNAME'] = ''
app.config['MAIL_PASSWORD'] = ''
app.config['MAIL_USE_TLS'] = False
app.config['MAIL_USE_SSL'] = True
mail = Mail(app)

# JWT config
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'dev-only-change-me')
app.config['JWT_TOKEN_LOCATION'] = ['headers']
app.config['JWT_HEADER_NAME'] = 'Authorization'
app.config['JWT_HEADER_TYPE'] = 'Bearer'
jwt = JWTManager(app)

# Database config
# FOOD_DB_PATH lets tests use a throwaway database.
db_path = os.getenv('FOOD_DB_PATH') or os.path.join(os.path.dirname(__file__), 'data', 'food.db')
os.makedirs(os.path.dirname(db_path), exist_ok=True)  # ensure the folder exists
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
db.init_app(app)

from backend.models.models import Users, MenuItem, Order, OrderItem, Rating

with app.app_context():
    db.create_all()
    print("DB ready")
    if not Users.query.filter_by(role='admin').first():
        password_val = 'admin'
        adm = Users(
            full_name='ADMIN',
            email_id="ADMIN@gmail.com",
            password=generate_password_hash(password_val),
            phone='0000000000',
            address="ADMIN HOME",
            pincode=110001,
            role='admin'
        )
        db.session.add(adm)
        db.session.commit()
        print("Admin user created")

# Resources
from backend.app.resources.auth import Register, Login
from backend.app.resources.menu import AddMenuItem, EditMenuItem, DeleteMenuItem, ViewMenu, ToggleAvailability
from backend.app.resources.order import PlaceOrder, UpdateOrderStatus, ViewOrders, TrackOrder
from backend.app.resources.rating import AddRating, ViewRatings
from backend.app.resources.summary import AdminSummary, UserSummary, CSVExport, CSVDownload

api = Api(app)

api.add_resource(Register, '/register')
api.add_resource(Login, '/login')
api.add_resource(AddMenuItem, '/admin/add_lot')  # Match user's frontend habit
api.add_resource(EditMenuItem, '/admin/edit_lot/<int:item_id>')
api.add_resource(DeleteMenuItem, '/admin/delete_lot/<int:item_id>')
api.add_resource(ViewMenu, '/admin/home')
api.add_resource(ToggleAvailability, '/admin/toggle_availability/<int:item_id>')
api.add_resource(PlaceOrder, '/orders', '/user/book/<int:lot_id>')  # the second path is kept for old clients
api.add_resource(UpdateOrderStatus, '/admin/orders/<int:order_id>/status', '/user/release/<int:order_id>')
api.add_resource(ViewOrders, '/user/home')
api.add_resource(TrackOrder, '/user/track_order/<int:order_id>')
api.add_resource(AddRating, '/user/add_rating')
api.add_resource(ViewRatings, '/user/ratings')
api.add_resource(AdminSummary, '/admin/summary')
api.add_resource(UserSummary, '/user/summary')
api.add_resource(CSVExport, '/user/export_csv')
api.add_resource(CSVDownload, '/user/export_csv/<string:file_name>')

if __name__ == '__main__':
    app.run(debug=True, port=5000)
