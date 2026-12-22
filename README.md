# Food Ordering System

A premium full-stack web application designed for browsing menu items, building shopping carts, and placing food orders. Styled with a warm, organic Gourmet Bistro theme (featuring terracotta orange, cream, and sans-serif typography), this system provides real-time order status tracking and analytical charts.

---

## Features

### 1. User Roles & Authentication
*   **Kitchen Admin**: Pre-seeded in the database (`ADMIN@gmail.com` / password: `admin`). Manages the menu catalog and updates order statuses.
*   **User**: Register via signup. Allows browsing the menu by categories (starters, main course, desserts, beverages), managing an active cart, and placing orders.
*   **JWT Security**: Secure endpoints using Flask-JWT-Extended token headers.

### 2. Menu Catalog Management (Admin)
*   **CRUD Operations**: Full create, edit, and delete support for menu items (name, description, price, category, image_url).
*   **Availability Toggle**: Easy status toggle to mark items as available or unavailable in the user feed.
*   **Delete Restrictions**: Only dishes that were never ordered can be deleted, so past orders and reports keep their items. Switch a dish off to take it off the menu.

### 3. Kitchen Queue Management (Admin)
*   **Status Progression**: Progressive status update control for active orders (Placed → Preparing → Out for Delivery → Delivered).

### 4. Interactive Ordering & Real-Time Tracking (User)
*   **Category Filters**: Filter menu dynamically by food category.
*   **Shopping Cart**: Add items, adjust quantities (+/-), view calculated total amount, and input delivery address.
*   **Real-Time Status Polling**: The dashboard polls the server every 5 seconds to track order progress visually.
*   **Rating & Reviews**: Submit star ratings (1-5) and reviews for completed orders.

### 5. Async Backend Jobs & Analytics
*   **Reports**: Dynamic Chart.js visualizations showing revenue per category and item popularity.
*   **CSV Exports**: User-triggered background job that processes order history to CSV and lets users download it.

---

## Tech Stack
*   **Backend**: Flask, Flask-SQLAlchemy, Flask-RESTful, Flask-JWT-Extended
*   **Frontend**: Vue 3 (Composition API), Axios, no CSS framework, Chart.js
*   **Database**: SQLite

---

## Installation & Setup

### 1. Backend Setup
1.  Navigate to the backend directory:
    ```bash
    cd backend
    ```
2.  Install Python dependencies:
    ```bash
    pip install -r requirements.txt
    ```
3.  Start the Flask server:
    ```bash
    python -m backend.run
    ```
    *The server runs at `http://localhost:5000` and automatically initializes the SQLite database with the default Admin account.*

### 2. Frontend Setup
1.  Navigate to the frontend directory:
    ```bash
    cd frontend
    ```
2.  Install Node dependencies:
    ```bash
    npm install
    ```
3.  Start the Vite dev server:
    ```bash
    npm run dev
    ```
    *The frontend will run at `http://localhost:5173`.*

---

## API Documentation

### Authentication
*   `POST /register` - Registers a new user (role: 'user').
*   `POST /login` - Log in and receive a JWT access token, user role, and ID.

### Admin Menu & Order Controls
*   `GET /admin/home` - Retrieve all menu items.
*   `POST /admin/add_lot` - Create a new menu item.
*   `PUT /admin/edit_lot/<id>` - Modify menu item details.
*   `DELETE /admin/delete_lot/<id>` - Remove menu item.
*   `PUT /admin/toggle_availability/<id>` - Toggle menu item availability.
*   `PUT /user/release/<id>` - Progress order status.

### User Bookings & Actions
*   `POST /user/book/0` - Checkout and place a new order.
*   `GET /user/home` - Retrieve user's order history.
*   `GET /user/track_order/<id>` - Track specific order status.
*   `POST /user/add_rating` - Rate and review a delivered order.
*   `GET /admin/summary` & `GET /user/summary` - Analytics summary reports.
*   `GET /user/export_csv` - Trigger Celery job for exporting CSV.
*   `GET /user/export_csv/<file_name>` - Download completed CSV export.

### Filtering, paging and admin tools
*   `GET /admin/home?category=desserts&available=true&q=chai&sort=-price` - All filters are optional. `sort` is `name`, `price` or `id`; a leading `-` sorts descending.
*   `GET /user/home?status=placed,preparing&page=1&per_page=20` - Filter order history by status and page it. Paged responses add `page`, `per_page`, `total` and `pages`; without `page`/`per_page` every order is returned as before.
*   `GET /user/track_order/<id>` - Also returns `history`: each status the order reached and when.
*   `GET /admin/users?q=name-or-email&page=1` - Admin only. Registered customers with `order_count` and delivered `total_spent`.
*   `GET /health` - No login. Returns 200 when the database answers, 503 otherwise.

Emails are matched case-insensitively at signup and login. After 5 failed logins in 15 minutes for one email from one address, `/login` returns 429 with a `Retry-After` header; a successful login resets the count.

---

## Tests

```bash
pip install -r backend/requirements.txt pytest ruff
python -m pytest backend/tests
ruff check .
```

CI (`.github/workflows/ci.yml`) runs the lint and tests, and builds the frontend, on every push and pull request.

The tests use a throwaway SQLite file (`FOOD_DB_PATH`). They cover placing orders (which used to fail with a 500 on every request), quantity and price validation, forward-only order status, who may track and rate an order, the CSV export, and (in `test_features.py`) menu filters, order paging, status history, the users list, signup validation, login throttling and `/health`. `test_hardening.py` covers malformed request bodies, the order list's query count, deleting dishes with order history, and atomic CSV exports.

## Interface

A kitchen pass: chilli red for actions, turmeric for orders in progress, leaf green for delivered. The menu is set like a printed menu with dotted leaders to each price, the cart is a receipt with a torn edge, and the kitchen works from a rail of tickets (placed, cooking, on the way, delivered), oldest first. Type is Big Shoulders Display for headings, Manrope for text and DM Mono for prices. Set `VITE_API_URL` if the API is not on `http://localhost:5000`, and `JWT_SECRET_KEY` for anything beyond local use. `FOOD_DB_PATH` moves the SQLite file; see `backend/.env.example` and `frontend/.env.example`.
