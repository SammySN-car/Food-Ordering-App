from flask_jwt_extended import get_jwt_identity,verify_jwt_in_request
from functools import wraps
from backend.models.models import Users

def _role_required(role,denied):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args,**kwargs):
            verify_jwt_in_request()
            user=Users.query.get(get_jwt_identity())
            if user is None:
                return {'message':'account not found, please log in again'},401
            if user.role!=role:
                return {'message':denied},403
            return fn(*args,**kwargs)
        return wrapper
    return decorator

admin_required=_role_required('admin','admins only')
user_required=_role_required('user','users only')
