from flask import send_file
from flask_restful import Resource
from flask_jwt_extended import jwt_required,get_jwt_identity
from backend.utils.db import db
from backend.models.models import Order,Rating
from backend.utils.jwt_utils import admin_required
from sqlalchemy import text
import csv
import os
import tempfile

class AdminSummary(Resource):
    @jwt_required()
    @admin_required
    def get(self):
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

        orders_day_sql = text("""
            SELECT substr(order_timestamp, 1, 10) as date, COUNT(*) as count
            FROM ORDERS
            GROUP BY date
            ORDER BY date DESC LIMIT 15
        """)
        orders_day_res = db.session.execute(orders_day_sql)
        orders_per_day = [dict(row._mapping) for row in orders_day_res]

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

EXPORTS_DIR=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','exports'))


def write_export(user_id):
    """Write the customer's order history to exports/user_<id>_export.csv."""
    os.makedirs(EXPORTS_DIR,exist_ok=True)
    path=os.path.join(EXPORTS_DIR,f"user_{user_id}_export.csv")
    # Write to a temporary file and swap it in, so a download never sees a half-written file and
    # a failed export leaves the previous one intact.
    fd,tmp=tempfile.mkstemp(dir=EXPORTS_DIR,prefix=f'.user_{user_id}_',suffix='.csv.tmp')
    try:
        with os.fdopen(fd,'w',newline='',encoding='utf-8') as fh:
            out=csv.writer(fh)
            out.writerow(['order_id','placed','status','delivered','items','total','address'])
            for o in Order.query.filter_by(user_id=int(user_id)).order_by(Order.id).all():
                items='; '.join(f"{oi.quantity} x {oi.menu_item.name if oi.menu_item else 'item'}"
                                for oi in o.order_items)
                out.writerow([o.id,o.order_timestamp,o.status,o.delivery_timestamp or '',items,
                              o.total_amount,o.delivery_address])
        os.replace(tmp,path)
    except BaseException:
        os.unlink(tmp)
        raise
    return path


class CSVExport(Resource):
    @jwt_required()
    def get(self):
        user_id = get_jwt_identity()
        write_export(user_id)
        return {'message': 'CSV export ready', 'file_name': f"user_{user_id}_export.csv"}, 202

class CSVDownload(Resource):
    @jwt_required()
    def get(self, file_name):
        user_id = get_jwt_identity()
        expected_file = f"user_{user_id}_export.csv"

        if file_name != expected_file:
            return {"message": "You are not authenticated for this file"}, 403
        
        file_path = os.path.join(EXPORTS_DIR, expected_file)

        if os.path.exists(file_path):
            return send_file(file_path, as_attachment=True)
        return {"message": "Either file has not been completed yet or you have not exported the file"}, 404
