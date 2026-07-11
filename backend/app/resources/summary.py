from flask_restful import Resource
from flask_jwt_extended import jwt_required,get_jwt_identity
from backend.utils.db import db
from backend.models.models import Order,OrderItem,MenuItem,Users,Rating
from backend.utils.jwt_utils import admin_required
from sqlalchemy import text

class AdminSummary(Resource):
    @jwt_required()
    @admin_required
    def get(self):
        # Category Revenue
        cat_rev_sql = text("""
            SELECT mi.category, SUM(oi.quantity * oi.item_price) as revenue
            FROM ORDER_ITEM oi
            JOIN MENU_ITEM mi ON oi.menu_item_id = mi.id
            JOIN ORDERS o ON oi.order_id = o.id
            WHERE o.status = 'delivered'
            GROUP BY mi.category
        """)
        cat_rev_res = db.session.execute(cat_rev_sql)
        category_revenue = [dict(row._mapping) for row in cat_rev_res]

        # Orders per Day
        orders_day_sql = text("""
            SELECT substr(order_timestamp, 1, 10) as date, COUNT(*) as count
            FROM ORDERS
            GROUP BY date
            ORDER BY date DESC LIMIT 15
        """)
        orders_day_res = db.session.execute(orders_day_sql)
        orders_per_day = [dict(row._mapping) for row in orders_day_res]

        # Most Popular Items
        popular_sql = text("""
            SELECT mi.name, SUM(oi.quantity) as order_count
            FROM ORDER_ITEM oi
            JOIN MENU_ITEM mi ON oi.menu_item_id = mi.id
            GROUP BY oi.menu_item_id
            ORDER BY order_count DESC LIMIT 5
        """)
        popular_res = db.session.execute(popular_sql)
        popular_items = [dict(row._mapping) for row in popular_res]

        return {
            'message': 'here are the reports',
            'category_revenue': category_revenue,
            'orders_per_day': orders_per_day,
            'popular_items': popular_items
        }, 200

class UserSummary(Resource):
    @jwt_required()
    def get(self):
        user_id = get_jwt_identity()

        # Total spent per category
        spending_sql = text("""
            SELECT mi.category, SUM(oi.quantity * oi.item_price) as amount
            FROM ORDER_ITEM oi
            JOIN MENU_ITEM mi ON oi.menu_item_id = mi.id
            JOIN ORDERS o ON oi.order_id = o.id
            WHERE o.user_id = :uid AND o.status = 'delivered'
            GROUP BY mi.category
        """)
        spending_res = db.session.execute(spending_sql, {'uid': int(user_id)})
        spending_data = [dict(row._mapping) for row in spending_res]

        # General stats
        orders = Order.query.filter_by(user_id=int(user_id)).all()
        total_orders = len(orders)
        total_spent = sum(o.total_amount for o in orders if o.status == 'delivered')
        
        ratings = Rating.query.filter_by(user_id=int(user_id)).all()
        avg_rating = sum(r.rating for r in ratings) / len(ratings) if ratings else 0

        return {
            'message': 'here are the reports',
            'spending_data': spending_data,
            'total_orders': total_orders,
            'total_spent': total_spent,
            'avg_rating': round(avg_rating, 2)
        }, 200

class CSVExport(Resource):
    @jwt_required()
    def get(self):
        import os
        user_id = get_jwt_identity()
        file_name = f"user_{user_id}_export.csv"
        
        try:
            from backend.celery_tasks import export_csv
            task = export_csv.delay(user_id)
            task_id = task.id
        except Exception:
            task_id = "dummy_task_id"
            
        return {'message': 'CSV export task started', 'task_id': task_id, 'file_name': file_name}, 202

class CSVDownload(Resource):
    @jwt_required()
    def get(self, file_name):
        import os
        from flask import send_file
        user_id = get_jwt_identity()
        expected_file = f"user_{user_id}_export.csv"

        if file_name != expected_file:
            return {"message": "You are not authenticated for this file"}, 403
        
        exports_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'exports'))
        file_path = os.path.join(exports_dir, expected_file)

        if os.path.exists(file_path):
            return send_file(file_path, as_attachment=True)
        else:
            return {"message": "Either file has not been completed yet or you have not exported the file"}, 404
