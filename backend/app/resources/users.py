from flask import request
from flask_jwt_extended import jwt_required
from flask_restful import Resource
from sqlalchemy import case, func

from backend.models.models import Order, Users
from backend.utils.db import db
from backend.utils.jwt_utils import admin_required
from backend.utils.pagination import page_args, paginate


class AdminUsers(Resource):
    @jwt_required()
    @admin_required
    def get(self):
        delivered_total = func.coalesce(func.sum(case((Order.status == 'delivered', Order.total_amount), else_=0)), 0)
        query = (db.session.query(Users, func.count(Order.id), delivered_total)
                 .outerjoin(Order, Order.user_id == Users.id)
                 .filter(Users.role == 'user')
                 .group_by(Users.id)
                 .order_by(Users.id))
        q = (request.args.get('q') or '').strip()
        if q:
            pattern = f'%{q}%'
            query = query.filter(Users.full_name.ilike(pattern) | Users.email_id.ilike(pattern))

        page, per_page, error = page_args(request.args)
        if error:
            return error
        meta = {}
        if page:
            rows, meta = paginate(query, page, per_page)
        else:
            rows = query.all()

        users = [{
            'id': u.id, 'full_name': u.full_name, 'email_id': u.email_id, 'phone': u.phone,
            'address': u.address, 'pincode': u.pincode, 'order_count': count, 'total_spent': spent,
        } for u, count, spent in rows]
        return {'message': 'here are the users', 'users': users, **meta}, 200
