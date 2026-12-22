from flask import Flask
from flask_cors import CORS
from flask_restful import Api
from flask_jwt_extended import JWTManager
from backend.utils.db import db
import os
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.security import generate_password_hash

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "http://localhost:5173"}}, supports_credentials=True)

app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'dev-only-change-me')
jwt = JWTManager(app)

# FOOD_DB_PATH lets tests use a throwaway database.
db_path = os.getenv('FOOD_DB_PATH') or os.path.join(os.path.dirname(__file__), 'data', 'food.db')
os.makedirs(os.path.dirname(db_path), exist_ok=True)
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
db.init_app(app)

from backend.models.models import Users

with app.app_context():
    db.create_all()
    # create_all skips tables that already exist, so add any index an older database lacks.
    for table in db.metadata.sorted_tables:
        for index in table.indexes:
            index.create(db.engine, checkfirst=True)
    if not Users.query.filter_by(role='admin').first():
        adm = Users(
            full_name='ADMIN',
            email_id="ADMIN@gmail.com",
            password=generate_password_hash('admin'),
            phone='0000000000',
            address="ADMIN HOME",
            pincode=110001,
            role='admin'
        )
        db.session.add(adm)
        db.session.commit()
        print("Admin user created")

from backend.app.resources.auth import Register, Login
from backend.app.resources.menu import AddMenuItem, EditMenuItem, DeleteMenuItem, ViewMenu, ToggleAvailability
from backend.app.resources.order import PlaceOrder, UpdateOrderStatus, ViewOrders, TrackOrder
from backend.app.resources.rating import AddRating, ViewRatings
from backend.app.resources.summary import AdminSummary, UserSummary, CSVExport, CSVDownload
from backend.app.resources.users import AdminUsers

api = Api(app)

api.add_resource(Register, '/register')
api.add_resource(Login, '/login')
api.add_resource(AddMenuItem, '/admin/add_lot')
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
api.add_resource(AdminUsers, '/admin/users')
api.add_resource(UserSummary, '/user/summary')
api.add_resource(CSVExport, '/user/export_csv')
api.add_resource(CSVDownload, '/user/export_csv/<string:file_name>')

@app.get('/health')
def health():
    try:
        db.session.execute(text('SELECT 1'))
    except SQLAlchemyError:
        return {'status': 'error', 'database': 'unreachable'}, 503
    return {'status': 'ok', 'database': 'ok'}, 200


if __name__ == '__main__':
    app.run(debug=True, port=5000)
