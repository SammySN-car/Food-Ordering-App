from backend.utils.db import db
from flask import current_app, request
from flask_restful import Resource
from sqlalchemy import func
from werkzeug.security import generate_password_hash,check_password_hash
import datetime
import re
import time
from flask_jwt_extended import create_access_token
from backend.models.models import Users
from backend.utils.request_data import json_body,optional_text,text_field

EMAIL_RE=re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
LOGIN_MAX_FAILURES=5
LOGIN_WINDOW_SECONDS=15*60
LOGIN_TRACKED_MAX=10000

# (client address, email) -> times of recent failed logins. In-process only, which is enough
# to slow password guessing against this single-process app.
_failed_logins={}


def _find_user(email_id):
    return Users.query.filter(func.lower(Users.email_id)==email_id.lower()).first()


def _recent_failures(key,now):
    window=current_app.config.get('LOGIN_WINDOW_SECONDS',LOGIN_WINDOW_SECONDS)
    recent=[t for t in _failed_logins.pop(key,[]) if now-t<window]
    if recent:
        _failed_logins[key]=recent
    return recent,window


def _record_failure(key,now,window):
    _failed_logins.setdefault(key,[]).append(now)
    # Entries are otherwise only cleaned when the same (address, email) tries again, so guesses
    # against many different emails would grow this dict without bound.
    if len(_failed_logins)>current_app.config.get('LOGIN_TRACKED_MAX',LOGIN_TRACKED_MAX):
        for stale in [k for k,times in _failed_logins.items() if now-times[-1]>=window]:
            del _failed_logins[stale]


class Register(Resource):
    def post(self):
        """Create a customer account: 400 on missing or invalid fields, 409 if the email is taken."""
        data=json_body()
        full_name=text_field(data,'full_name')
        email_id=text_field(data,'email_id')
        password=data.get('password') if isinstance(data.get('password'),str) else ''
        phone=optional_text(data,'phone')
        address=text_field(data,'address')
        pincode=data.get('pincode')

        if not all([full_name,email_id,password,address,pincode]):
            return {'message':'Require all details'},400
        if not EMAIL_RE.match(email_id):
            return {'message':'enter a valid email address'},400
        try:
            pincode=int(pincode)
        except (TypeError,ValueError):
            return {'message':'pincode must be a number'},400
        if pincode<=0:
            return {'message':'pincode must be a number'},400

        if _find_user(email_id):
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
        data=json_body()
        email_id=text_field(data,'email_id')
        password=data.get('password') if isinstance(data.get('password'),str) else ''

        if not all([email_id,password]):
            return {'message':'require all details'},400

        key=(request.remote_addr,email_id.lower())
        now=time.monotonic()
        recent,window=_recent_failures(key,now)
        if len(recent)>=current_app.config.get('LOGIN_MAX_FAILURES',LOGIN_MAX_FAILURES):
            retry_after=int(window-(now-recent[0]))+1
            return {'message':'too many failed logins, try again later'},429,{'Retry-After':str(retry_after)}

        user=_find_user(email_id)
        if not user or not check_password_hash(user.password,password):
            _record_failure(key,now,window)
            return {"message":'wrong details'},401
        _failed_logins.pop(key,None)

        access_token=create_access_token(identity=str(user.id),expires_delta=datetime.timedelta(days=1))

        return {'message':'logged in','token':access_token,'role':user.role,'id':user.id},200
