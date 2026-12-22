from flask_restful import Resource
from flask_jwt_extended import jwt_required,get_jwt_identity
from backend.utils.db import db
from backend.models.models import Rating,Order
from backend.utils.request_data import json_body,optional_text

class AddRating(Resource):
    @jwt_required()
    def post(self):
        user_id=get_jwt_identity()
        data=json_body()
        order_id=data.get('order_id')
        rating=data.get('rating')
        review_text=optional_text(data,'review_text')

        if not all([order_id,rating]):
            return {'message':'require order_id and rating'},400

        try:
            order_id=int(order_id)
        except (TypeError,ValueError):
            return {'message':'order_id must be a whole number'},400
        try:
            rating=int(rating)
        except (TypeError,ValueError):
            return {'message':'rating must be 1 to 5'},400
        if not 1<=rating<=5:
            return {'message':'rating must be 1 to 5'},400

        order=Order.query.get(order_id)
        # Only the customer who placed an order can rate it.
        if not order or order.user_id!=int(user_id):
            return {'message':'order not found'},404
        if order.status!='delivered':
            return {'message':'can only rate delivered orders'},409

        existing=Rating.query.filter_by(order_id=order_id,user_id=int(user_id)).first()
        if existing:
            return {'message':'already rated this order'},409

        new_rating=Rating(
            order_id=order_id,
            user_id=int(user_id),
            rating=rating,
            review_text=review_text
        )
        db.session.add(new_rating)
        db.session.commit()

        return {'message':'rating added successfully'},201

class ViewRatings(Resource):
    @jwt_required()
    def get(self):
        user_id=get_jwt_identity()
        ratings=Rating.query.filter_by(user_id=int(user_id)).all()
        all_ratings=[]
        for r in ratings:
            all_ratings.append({
                'id':r.id,'order_id':r.order_id,'rating':r.rating,'review_text':r.review_text
            })
        return {'message':'here are the details','all_ratings':all_ratings},200
