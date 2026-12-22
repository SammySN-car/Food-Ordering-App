"""Tests for the newer API features. Run from the repository root: python -m pytest backend/tests"""
from sqlalchemy import text

from backend.run import app
from backend.tests.test_api import admin, client, customer, dish  # noqa: F401  (fixtures)
from backend.utils.db import db


def test_hot_lookup_columns_are_indexed():
    with app.app_context():
        names = {r[0] for r in db.session.execute(text("SELECT name FROM sqlite_master WHERE type='index'"))}
    assert {'ix_orders_user_id', 'ix_orders_status', 'ix_order_item_order_id', 'ix_rating_order_id'} <= names
