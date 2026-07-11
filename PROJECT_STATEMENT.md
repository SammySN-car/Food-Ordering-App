# Modern Application Development II
## Project Statement

# Food Ordering App - V2

It is a multi-user app (one requires an administrator and other users) that manages a food ordering platform where the admin manages the menu and order processing, while users browse the menu, add items to a cart, place orders, and track order status in real-time.

---

## Frameworks to be used

These are the mandatory frameworks on which the project has to be built.

- **Flask** for API
- **VueJS** for UI
- **VueJS Advanced with CLI** (only if required, not necessary)
- **Jinja2 templates** if using CDN only for entry point (Not to be used for UI)
- **Bootstrap** for HTML generation and styling (No other CSS framework is allowed)
- **SQLite** for database (No other database is permitted)
- **Redis** for caching
- **Redis and Celery** for batch jobs

> **Note:** All demos should be possible on your local machine.

---

## Roles

The platform will have two roles:

### Admin - root access - It is the superuser of the app and requires no registration

- Admin is also known as the superuser
- There can be only one admin for the app
- Admin can manage the food menu (add/edit/delete menu items)
- Each menu item has a name, description, category, price, image, and availability status
- Admin can view and process incoming orders (update order status)
- Order status progresses: Placed → Preparing → Out for Delivery → Delivered
- Admin can view all registered users
- Admin can view summary charts (revenue per category, daily orders, popular items)

### User - Can browse and order food

- Register/Login
- Browse the menu by category
- Add items to a shopping cart with quantity
- Place an order from the cart
- Track order status in real-time (polling-based updates)
- View order history

---

## Terminologies

**User:** The user will register/login and order food from the platform.

**Admin:** The superuser with full control over the menu, orders, and users. No registration is required, i.e. the admin should exist whenever the database is created.

**Menu Item:** A food item available for ordering. The menu item may contain the following attributes:

- `id` - primary key
- `name`
- `description`
- `category` (e.g., Starters, Main Course, Desserts, Beverages)
- `price`
- `image_url`
- `is_available` (boolean)
- `created_at`
- etc: Additional fields (if any)

**Order:** A user's food order containing one or more items. The order may contain the following attributes:

- `id` - primary key
- `user_id` (foreign key - users)
- `total_amount`
- `status` (placed/preparing/out_for_delivery/delivered)
- `order_timestamp`
- `delivery_timestamp`
- `delivery_address`
- etc: Additional fields (if any)

**Order Item:** An individual item within an order. The order item may contain the following attributes:

- `id` - primary key
- `order_id` (foreign key - order)
- `menu_item_id` (foreign key - menu item)
- `quantity`
- `item_price`
- etc: Additional fields (if any)

**Rating:** A user's rating/review for a completed order. This may contain the following attributes:

- `id` - primary key
- `order_id` (foreign key - order)
- `user_id` (foreign key - users)
- `rating` (1-5 stars)
- `review_text`
- `created_at`
- etc: Additional fields (if any)

> **Note:** The above tables and fields are not exhaustive, students can add more tables and fields as per their requirements.

---

## Similar apps
- https://www.swiggy.com/
- https://www.zomato.com/

---

## Application Wireframe

Food Ordering System

*(See wireframe image: `Food Ordering System.png`)*

> **Note:**
> The provided wireframe is intended only to illustrate the application's flow and demonstrate what should appear when a user navigates between pages.
> Replication of the exact views is NOT mandatory.
> Students are encouraged to work on their front-end ideas and designs while maintaining the application's intended functionality and flow.

---

## Core Functionalities

### 1. Admin login and User login

- A login/register form with fields like name, email, password, phone, address for the user and a login form for the admin
- The application should have only one admin identified by its role
- You can either use Flask security (session or token) or JWT based Token based authentication to implement role-based access control
- The app must have a suitable model to store and differentiate all types of users
- Admin is pre-seeded, signup always creates role='user'

### 2. Admin Dashboard - for the Admin

- The admin should be added, whenever a new database is created.
- The admin creates/edits/deletes menu items. Each item has a name, description, category, price, and availability toggle. **Note:** Delete only if the item is not part of any active (non-delivered) order.
- The admin can toggle item availability (mark as available/unavailable).
- The admin can view the order queue showing all orders with their status and update the status progressively (Placed → Preparing → Out for Delivery → Delivered).
- The admin can view all registered users.
- The admin can view the summary charts showing revenue per category, orders per day, and most popular items.

### 3. User Dashboard - for the User

- The user can browse the menu categorized by type (Starters, Main Course, Desserts, Beverages).
- The user can add items to a shopping cart, adjust quantities (+/-), and remove items.
- The user can place an order from the cart. Upon placing, the cart is cleared and the order is created with status "Placed."
- The user can track the real-time status of active orders using polling (the frontend polls the API every few seconds to check for status updates). The status progress shows: Placed → Preparing → Out for Delivery → Delivered.
- The user can view order history with details and status.
- The user can rate and review completed orders.
- Shows summary charts on ordering history and spending.

> **Note:** The database must be created programmatically (via table creation or model code) or through shell. Manual database creation, such as using DB Browser for SQLite, is NOT allowed.

---

### 4. Backend Jobs

#### a. Scheduled Job - Daily reminders
The application should send daily reminders to users on g-chat using Google Chat Webhooks or SMS or mail.

- Check if a user has not ordered recently or if new menu items have been added
- If yes, then send the alert asking them to check out the latest menu
- The reminder can be sent in the evening, every day (students can choose the time)

#### b. Scheduled Job - Monthly Activity Report
Devise a monthly report for the user created using HTML and sent via mail.

- The activity report can include orders placed per month, most ordered items, total amount spent, favorite category, or any relevant information to the user etc.
- For the monthly report to be sent, start a job on the first day of every month → create a report using the above parameters → send it as an email

#### c. User Triggered Async Job - Export as CSV
Devise a CSV format details for the order history of the user till date.

- This export is meant to download the order details (order_id, items, quantities, total_amount, order_date, delivery_date, status, rating etc.)
- Have a dashboard from where the user can trigger the export
- This should trigger a batch job, and send an alert once done

#### d. Celery Background Task - Order Status Auto-Progression (Optional)
Implement a Celery task that automatically progresses order status after a configurable delay.

- When an order is placed, schedule a background task
- The task automatically moves the order: Placed → Preparing (after 2 min) → Out for Delivery (after 5 min) → Delivered (after 8 min)
- This simulates real-world order processing

---

### 5. Performance and Caching

- Add caching where required to increase the performance (e.g., cache the menu items list)
- Add cache expiry
- API Performance

---

## Recommended and/or Optional functionalities

- Well-designed PDF reports for Monthly activity reports (Students can choose between HTML and PDF reports)
- External APIs/libraries for creating charts, e.g. ChartJS
- Single Responsive UI for both Mobile and Desktop
- Unified UI that works across devices
- Add to desktop feature
- Implementing frontend validation on all the form fields using HTML5 form validation or JavaScript
- Implementing backend validation within your APIs
- Provide styling and aesthetics to your application by creating a beautiful and responsive front end using simple CSS or Bootstrap
- Incorporate a proper login system to prevent unauthorized access to the app using Flask extensions like flask_login, flask_security etc.
- Implement a dummy payment portal (just a view taking payment details from user)
- Real-time order status tracking with polling
- Any additional feature you feel is appropriate for the application.

---

## Evaluation

Students have to create and submit a project report (not more than 5 pages) on the portal, along with the actual project submission.

The report must include the following things:
- Student details
- Project details, including the question statement and how you approached the problem statement
- Frameworks and libraries used
- ER diagram of your database, including all the tables and their relations
- API resource endpoints (if any)
- Drive link of the presentation video
- If a student has used any form of AI/LLM for the project, you will need to mention the extent of use in your report

---

## Possible folder structure:

```
food-ordering/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── models.py
│   │   └── resources/
│   │       ├── __init__.py
│   │       ├── auth.py
│   │       ├── menu.py
│   │       ├── order.py
│   │       └── rating.py
│   ├── celery_tasks.py
│   ├── config.py
│   ├── requirements.txt
│   └── run.py
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── App.vue
│       ├── main.js
│       ├── router.js
│       ├── style.css
│       ├── api/
│       │   ├── auth.js
│       │   └── client.js
│       ├── components/
│       │   ├── AdminMenu.vue
│       │   ├── AdminOrders.vue
│       │   ├── AdminSummary.vue
│       │   ├── UserBrowse.vue
│       │   ├── UserCart.vue
│       │   ├── UserTracker.vue
│       │   └── UserOrders.vue
│       └── views/
│           ├── AdminDashboard.vue
│           ├── UserDashboard.vue
│           ├── Login.vue
│           └── Signup.vue
```

---

## Video Presentation Guidelines (Advised):

1. A short Intro (not more than 30 sec)
2. How did you approach the problem statement? (30 sec)
3. Highlight key features of the application (90 sec)
4. Any Additional feature(s) implemented other than core requirements (30 sec)

> **Note:**
> 1. The final video must not exceed 5-10 minutes.
> 2. Keeping your video feed on during recording (like in a screencast) is optional but recommended.
