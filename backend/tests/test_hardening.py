"""Regression tests for crashes and data-loss bugs. Run from the repository root: python -m pytest backend/tests"""
import pytest

from backend.tests.test_api import admin, client, customer, dish  # noqa: F401  (fixtures)

BAD_BODIES = [
    ['a', 'list'],
    'just a string',
    {'full_name': 7, 'email_id': ['x'], 'password': 123, 'address': {}, 'pincode': 1},
]


@pytest.mark.parametrize('body', BAD_BODIES)
def test_odd_json_bodies_are_rejected_not_crashed(client, admin, body):
    # Each of these used to raise AttributeError/TypeError inside the view and return a 500.
    user = customer(client, 'a@example.com')
    for path, headers in [('/register', None), ('/login', None), ('/admin/add_lot', admin),
                          ('/orders', user), ('/user/add_rating', user)]:
        res = client.post(path, headers=headers, json=body)
        assert res.status_code == 400, (path, body, res.status_code)


def test_non_json_body_is_a_400(client):
    res = client.post('/register', data='full_name=x', content_type='application/x-www-form-urlencoded')
    assert res.status_code == 400


def test_non_string_name_and_address_fields(client, admin):
    assert client.post('/admin/add_lot', headers=admin,
                       json={'name': 5, 'category': 'starters', 'price': 10}).status_code == 400
    assert client.post('/admin/add_lot', headers=admin,
                       json={'name': 'X', 'category': ['starters'], 'price': 10}).status_code == 400
    user = customer(client, 'a@example.com')
    item = dish(client, admin)
    res = client.post('/orders', headers=user, json={'items': [{'menu_item_id': item}], 'delivery_address': 42})
    assert res.status_code == 400
    assert client.post('/user/add_rating', headers=user, json={'order_id': 'abc', 'rating': 3}).status_code == 400


def test_status_update_with_odd_body(client, admin):
    user = customer(client, 'a@example.com')
    item = dish(client, admin)
    order = client.post('/orders', headers=user,
                        json={'items': [{'menu_item_id': item}], 'delivery_address': 'x'}).get_json()['order_id']
    for body in (['preparing'], {'status': ['preparing']}):
        assert client.put(f'/admin/orders/{order}/status', headers=admin, json=body).status_code == 400


def _count_selects(fn):
    from sqlalchemy import event

    from backend.run import app
    from backend.utils.db import db
    seen = []

    def before(conn, cursor, statement, *args):
        if statement.lstrip().upper().startswith('SELECT'):
            seen.append(statement)
    with app.app_context():
        engine = db.engine
    event.listen(engine, 'before_cursor_execute', before)
    try:
        fn()
    finally:
        event.remove(engine, 'before_cursor_execute', before)
    return len(seen)


def test_order_list_query_count_does_not_grow_with_orders(client, admin):
    user = customer(client, 'a@example.com')
    items = [dish(client, admin, name=f'Dish {i}') for i in range(3)]
    body = {'items': [{'menu_item_id': i} for i in items], 'delivery_address': 'x'}
    client.post('/orders', headers=user, json=body)
    one = _count_selects(lambda: client.get('/user/home', headers=admin))
    for _ in range(5):
        client.post('/orders', headers=user, json=body)
    six = _count_selects(lambda: client.get('/user/home', headers=admin))
    # Used to issue one query for each order's items and one per dish and customer (N+1).
    assert six == one, (one, six)


def test_token_for_a_missing_account_gets_401_not_500(client):
    from flask_jwt_extended import create_access_token

    from backend.run import app
    with app.app_context():
        token = create_access_token(identity='999999')  # e.g. the database was reset after login
    res = client.get('/user/home', headers={'Authorization': f'Bearer {token}'})
    assert res.status_code == 401


def test_deleting_a_dish_does_not_erase_past_orders(client, admin):
    user = customer(client, 'a@example.com')
    item = dish(client, admin)
    order = client.post('/orders', headers=user,
                        json={'items': [{'menu_item_id': item, 'quantity': 2}], 'delivery_address': 'x'}).get_json()
    client.put(f"/admin/orders/{order['order_id']}/status", headers=admin, json={'status': 'delivered'})
    # Used to succeed and cascade-delete the ORDER_ITEM rows: the delivered order lost its items
    # and its revenue vanished from the admin report.
    res = client.delete(f'/admin/delete_lot/{item}', headers=admin)
    assert res.status_code == 409 and 'Switch it off' in res.get_json()['message']
    orders = client.get('/user/home', headers=user).get_json()['all_orders']
    assert orders[0]['items'][0]['quantity'] == 2
    revenue = client.get('/admin/summary', headers=admin).get_json()['category_revenue']
    assert revenue == [{'category': 'starters', 'revenue': 440}]


def test_a_dish_nobody_ordered_can_still_be_deleted(client, admin):
    item = dish(client, admin)
    assert client.delete(f'/admin/delete_lot/{item}', headers=admin).status_code == 200
    assert client.delete(f'/admin/delete_lot/{item}', headers=admin).status_code == 404


def test_successful_login_resets_the_failure_count(client):
    customer(client, 'typo@example.com')
    wrong = {'email_id': 'typo@example.com', 'password': 'nope'}
    for _ in range(4):
        assert client.post('/login', json=wrong).status_code == 401
    assert client.post('/login', json={'email_id': 'typo@example.com', 'password': 'pw'}).status_code == 200
    # Used to count the four earlier typos too, locking the user out for 15 minutes on the next one.
    assert client.post('/login', json=wrong).status_code == 401
    assert client.post('/login', json={'email_id': 'typo@example.com', 'password': 'pw'}).status_code == 200


def test_failed_login_tracking_is_bounded(client, monkeypatch):
    from backend.app.resources import auth
    from backend.run import app
    monkeypatch.setitem(app.config, 'LOGIN_TRACKED_MAX', 50)
    monkeypatch.setitem(app.config, 'LOGIN_WINDOW_SECONDS', 0)  # every earlier failure is already stale
    for i in range(200):
        client.post('/login', json={'email_id': f'nobody{i}@example.com', 'password': 'x'})
    assert len(auth._failed_logins) <= 51


def test_failed_export_keeps_the_previous_file(client, admin, tmp_path, monkeypatch):
    from backend.app.resources import summary
    monkeypatch.setattr(summary, 'EXPORTS_DIR', str(tmp_path))
    user = customer(client, 'a@example.com')
    client.post('/orders', headers=user, json={'items': [{'menu_item_id': dish(client, admin)}], 'delivery_address': 'x'})
    name = client.get('/user/export_csv', headers=user).get_json()['file_name']
    before = (tmp_path / name).read_bytes()
    assert b'Paneer Tikka' in before

    real_writer = summary.csv.writer

    def failing_writer(fh):
        w = real_writer(fh)

        class Writer:
            calls = 0

            def writerow(self, row):
                Writer.calls += 1
                if Writer.calls > 1:
                    raise RuntimeError('disk full')
                w.writerow(row)
        return Writer()
    monkeypatch.setattr(summary.csv, 'writer', failing_writer)
    with pytest.raises(RuntimeError):
        summary.write_export(name.split('_')[1])
    # Used to truncate the file in place, leaving a header-only CSV for the next download.
    assert (tmp_path / name).read_bytes() == before
    assert [p.name for p in tmp_path.iterdir()] == [name]
