"""Imports the database object db from the backend.utils.db module. This makes the database object available for use within the auth module. The module relies on this imported object to perform database operations."""
from backend.utils.db import db
from flask import request
from flask_restful import Resource
from werkzeug.security import generate_password_hash,check_password_hash
import datetime
from flask_jwt_extended import create_access_token
from backend.models.models import Users

class Register(Resource):
    """Handles user registration via a POST request, retrieving full_name, email_id, password, and other details from the request body. It validates that full_name, email_id, password, address, and pincode are present, and checks if a user with the provided email_id already exists. If validation passes and the user is unique, it hashes the password and commits the new user record to the database."""
    def post(self):
        """Receives user details from the request body. It validates that full_name, email_id, password, address, and pincode are provided, returning a 400 error if any are missing. If no user exists with the provided email_id, it hashes the password, creates a new Users record, saves it to the database, and returns a 201 success message."""
        data=request.get_json()
        full_name=data.get('full_name')
        email_id=data.get('email_id')
        password=data.get('password')
        phone=data.get('phone')
        address=data.get('address')
        pincode=data.get('pincode')

        if not all([full_name,email_id,password,address,pincode]):
            return {'message':'Require all details'},400
        
        userd=Users.query.filter_by(email_id=email_id).first()
        if userd:
            return {"message":'User already exist'},409
        
        hashed_password=generate_password_hash(password)
        uses=Users(
            full_name=full_name,email_id=email_id,password=hashed_password,phone=phone,address=address,pincode=pincode
        )
        db.session.add(uses)
        db.session.commit()

        return {'message':'registered successfully'},201
    
class Login(Resource):
    def post(self):
        data=request.get_json()
        email_id=data.get('email_id')
        password=data.get('password')

        if not all([email_id,password]):
            return {'message':'require all details'},400
        
        user=Users.query.filter_by(email_id=email_id).first()
        if not user:
            return {"message":'wrong details'},401
        
        if not check_password_hash(user.password,password):
            return {"message":'wrong details'},401
        
        access_token=create_access_token(identity=str(user.id),expires_delta=datetime.timedelta(days=1))
        
        return {'message':'logged in','token':access_token,'role':user.role,'id':user.id},200
