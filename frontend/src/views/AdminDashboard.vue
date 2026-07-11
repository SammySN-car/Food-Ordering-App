<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import axios from 'axios'
import { Chart, BarController, BarElement, CategoryScale, LinearScale, PieController, ArcElement, Tooltip, Legend } from 'chart.js'

Chart.register(BarController, BarElement, CategoryScale, LinearScale, PieController, ArcElement, Tooltip, Legend)

const router = useRouter()
const currentTab = ref('menu')
const token = ref('')
const message = ref('')
const isSuccess = ref(false)

// Data arrays
const menuItems = ref([])
const orders = ref([])

// Form states
const showAddForm = ref(false)
const showEditForm = ref(false)
const newMenuItem = ref({ name: '', description: '', category: 'starters', price: '', image_url: '' })
const editMenuItemData = ref({ id: null, name: '', description: '', category: 'starters', price: '', image_url: '', is_available: 1 })

// Charts
const categoryChartRef = ref(null)
const popularChartRef = ref(null)
const categoryChartInstance = ref(null)
const popularChartInstance = ref(null)

onMounted(() => {
    token.value = localStorage.getItem('token')
    const role = localStorage.getItem('role')
    if (!token.value || role !== 'admin') {
        router.push('/')
        return
    }
    fetchMenu()
})

const switchTab = (tab) => {
    currentTab.value = tab
    message.value = ''
    if (tab === 'menu') fetchMenu()
    if (tab === 'orders') fetchOrders()
    if (tab === 'summary') fetchSummary()
}

// 1. Manage Menu functions
const fetchMenu = async () => {
    try {
        const res = await axios.get('http://localhost:5000/admin/home', {
            headers: { Authorization: `Bearer ${token.value}` }
        })
        menuItems.value = res.data.all_items
    } catch (err) {
        message.value = 'Failed to load menu catalog'
        isSuccess.value = false
    }
}

const addMenuItem = async () => {
    try {
        const res = await axios.post('http://localhost:5000/admin/add_lot', newMenuItem.value, {
            headers: { Authorization: `Bearer ${token.value}` }
        })
        message.value = res.data.message || 'Menu item added'
        isSuccess.value = true
        showAddForm.value = false
        newMenuItem.value = { name: '', description: '', category: 'starters', price: '', image_url: '' }
        fetchMenu()
    } catch (err) {
        message.value = err.response?.data?.message || 'Failed to add item'
        isSuccess.value = false
    }
}

const editMenuItem = (item) => {
    editMenuItemData.value = { ...item }
    showEditForm.value = true
    showAddForm.value = false
}

const updateMenuItem = async () => {
    try {
        const res = await axios.put(`http://localhost:5000/admin/edit_lot/${editMenuItemData.value.id}`, editMenuItemData.value, {
            headers: { Authorization: `Bearer ${token.value}` }
        })
        message.value = res.data.message || 'Menu item updated'
        isSuccess.value = true
        showEditForm.value = false
        fetchMenu()
    } catch (err) {
        message.value = err.response?.data?.message || 'Failed to update item'
        isSuccess.value = false
    }
}

const toggleAvailability = async (item) => {
    try {
        const res = await axios.put(`http://localhost:5000/admin/toggle_availability/${item.id}`, {}, {
            headers: { Authorization: `Bearer ${token.value}` }
        })
        message.value = res.data.message || 'Availability toggled'
        isSuccess.value = true
        fetchMenu()
    } catch (err) {
        message.value = err.response?.data?.message || 'Failed to toggle availability'
        isSuccess.value = false
    }
}

const deleteMenuItem = async (itemId) => {
    if (!confirm('Are you sure you want to delete this menu item?')) return
    try {
        const res = await axios.delete(`http://localhost:5000/admin/delete_lot/${itemId}`, {
            headers: { Authorization: `Bearer ${token.value}` }
        })
        message.value = res.data.message || 'Item deleted'
        isSuccess.value = true
        fetchMenu()
    } catch (err) {
        message.value = err.response?.data?.message || 'Failed to delete item (active orders exist)'
        isSuccess.value = false
    }
}

// 2. Order Queue functions
const fetchOrders = async () => {
    try {
        const res = await axios.get('http://localhost:5000/user/home', {
            headers: { Authorization: `Bearer ${token.value}` }
        })
        orders.value = res.data.all_orders
    } catch (err) {
        message.value = 'Failed to load order queue'
        isSuccess.value = false
    }
}

const progressOrder = async (orderId, currentStatus) => {
    let nextStatus = ''
    if (currentStatus === 'placed') nextStatus = 'preparing'
    else if (currentStatus === 'preparing') nextStatus = 'out_for_delivery'
    else if (currentStatus === 'out_for_delivery') nextStatus = 'delivered'
    else return

    try {
        const res = await axios.put(`http://localhost:5000/user/release/${orderId}`, { status: nextStatus }, {
            headers: { Authorization: `Bearer ${token.value}` }
        })
        message.value = `Order status updated to ${nextStatus}`
        isSuccess.value = true
        fetchOrders()
    } catch (err) {
        message.value = err.response?.data?.message || 'Failed to update order status'
        isSuccess.value = false
    }
}

// 3. Summary reports functions
const fetchSummary = async () => {
    try {
        const res = await axios.get('http://localhost:5000/admin/summary', {
            headers: { Authorization: `Bearer ${token.value}` }
        })
        const data = res.data
        const categoryRev = data.category_revenue || []
        const popular = data.popular_items || []

        if (categoryRev.length > 0) {
            if (categoryChartInstance.value) categoryChartInstance.value.destroy()
            categoryChartInstance.value = new Chart(categoryChartRef.value, {
                type: 'pie',
                data: {
                    labels: categoryRev.map(c => c.category.toUpperCase().replace('_', ' ')),
                    datasets: [{
                        data: categoryRev.map(c => c.revenue),
                        backgroundColor: ['rgba(255, 99, 132, 0.7)', 'rgba(54, 162, 235, 0.7)', 'rgba(255, 206, 86, 0.7)', 'rgba(75, 192, 192, 0.7)']
                    }]
                },
                options: { responsive: true, maintainAspectRatio: false }
            })
        }

        if (popular.length > 0) {
            if (popularChartInstance.value) popularChartInstance.value.destroy()
            popularChartInstance.value = new Chart(popularChartRef.value, {
                type: 'bar',
                data: {
                    labels: popular.map(p => p.name),
                    datasets: [{
                        label: 'Quantity Ordered',
                        data: popular.map(p => p.order_count),
                        backgroundColor: 'rgba(75, 192, 192, 0.7)'
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: { y: { beginAtZero: true, ticks: { precision: 0 } } }
                }
            })
        }
    } catch (err) {
        message.value = 'Failed to load summary stats'
        isSuccess.value = false
    }
}

const logout = () => {
    localStorage.removeItem('token')
    localStorage.removeItem('role')
    localStorage.removeItem('id')
    router.push('/')
}
</script>

<template>
    <div class="container mt-4">
        <div class="d-flex justify-content-between align-items-center mb-3">
            <h2>Food Kitchen Admin</h2>
            <span class="badge bg-danger">Chef Mode</span>
        </div>
        
        <nav class="nav nav-pills flex-column flex-sm-row mb-4 p-2 bg-light rounded shadow-sm">
            <button class="flex-sm-fill text-sm-center nav-link border-0" :class="{ active: currentTab === 'menu' }" @click="switchTab('menu')">Manage Menu</button>
            <button class="flex-sm-fill text-sm-center nav-link border-0" :class="{ active: currentTab === 'orders' }" @click="switchTab('orders')">Active Orders</button>
            <button class="flex-sm-fill text-sm-center nav-link border-0" :class="{ active: currentTab === 'summary' }" @click="switchTab('summary')">Kitchen Reports</button>
            <button class="flex-sm-fill text-sm-center nav-link border-0 text-danger" @click="logout">Logout</button>
        </nav>

        <div v-if="message" class="alert mb-3" :class="isSuccess ? 'alert-success' : 'alert-danger'" role="alert">
            {{ message }}
        </div>

        <div class="card shadow-sm border-0">
            <div class="card-body p-4">
                
                <!-- MENU TAB -->
                <div v-if="currentTab === 'menu'">
                    <div class="d-flex justify-content-between align-items-center mb-3">
                        <h4>Menu Catalog</h4>
                        <button class="btn btn-success btn-sm" @click="showAddForm = !showAddForm; showEditForm = false">
                            {{ showAddForm ? 'Cancel' : 'Add Item' }}
                        </button>
                    </div>

                    <!-- Add Item Form -->
                    <div v-if="showAddForm" class="card bg-light mb-4 shadow-sm border-0">
                        <div class="card-body">
                            <h5>Add New Menu Item</h5>
                            <form @submit.prevent="addMenuItem">
                                <div class="row g-3">
                                    <div class="col-md-6">
                                        <label class="form-label">Item Name</label>
                                        <input type="text" class="form-control" v-model="newMenuItem.name" required>
                                    </div>
                                    <div class="col-md-3">
                                        <label class="form-label">Category</label>
                                        <select class="form-select" v-model="newMenuItem.category">
                                            <option value="starters">Starters</option>
                                            <option value="main_course">Main Course</option>
                                            <option value="desserts">Desserts</option>
                                            <option value="beverages">Beverages</option>
                                        </select>
                                    </div>
                                    <div class="col-md-3">
                                        <label class="form-label">Price ($)</label>
                                        <input type="number" class="form-control" v-model.number="newMenuItem.price" required min="0">
                                    </div>
                                    <div class="col-md-12">
                                        <label class="form-label">Description</label>
                                        <textarea class="form-control" v-model="newMenuItem.description" rows="2"></textarea>
                                    </div>
                                    <div class="col-md-12">
                                        <label class="form-label">Image URL</label>
                                        <input type="text" class="form-control" v-model="newMenuItem.image_url" placeholder="Optional URL">
                                    </div>
                                </div>
                                <button type="submit" class="btn btn-primary mt-3 btn-sm">Add Item</button>
                            </form>
                        </div>
                    </div>

                    <!-- Edit Item Form -->
                    <div v-if="showEditForm" class="card bg-light mb-4 shadow-sm border-0 border-start border-primary border-4">
                        <div class="card-body">
                            <h5>Edit Menu Item: {{ editMenuItemData.name }}</h5>
                            <form @submit.prevent="updateMenuItem">
                                <div class="row g-3">
                                    <div class="col-md-6">
                                        <label class="form-label">Item Name</label>
                                        <input type="text" class="form-control" v-model="editMenuItemData.name" required>
                                    </div>
                                    <div class="col-md-3">
                                        <label class="form-label">Category</label>
                                        <select class="form-select" v-model="editMenuItemData.category">
                                            <option value="starters">Starters</option>
                                            <option value="main_course">Main Course</option>
                                            <option value="desserts">Desserts</option>
                                            <option value="beverages">Beverages</option>
                                        </select>
                                    </div>
                                    <div class="col-md-3">
                                        <label class="form-label">Price ($)</label>
                                        <input type="number" class="form-control" v-model.number="editMenuItemData.price" required min="0">
                                    </div>
                                    <div class="col-md-12">
                                        <label class="form-label">Description</label>
                                        <textarea class="form-control" v-model="editMenuItemData.description" rows="2"></textarea>
                                    </div>
                                    <div class="col-md-12">
                                        <label class="form-label">Image URL</label>
                                        <input type="text" class="form-control" v-model="editMenuItemData.image_url">
                                    </div>
                                </div>
                                <div class="mt-3">
                                    <button type="submit" class="btn btn-primary me-2 btn-sm">Save Changes</button>
                                    <button type="button" class="btn btn-secondary btn-sm" @click="showEditForm = false">Cancel</button>
                                </div>
                            </form>
                        </div>
                    </div>

                    <!-- Items Grid -->
                    <div class="row row-cols-1 row-cols-md-3 g-3">
                        <div class="col" v-for="item in menuItems" :key="item.id">
                            <div class="card h-100 shadow-sm border">
                                <img v-if="item.image_url" :src="item.image_url" @error="$event.target.src='https://images.unsplash.com/photo-1498837167922-ddd27525d352?w=500'" class="card-img-top" style="height: 160px; object-fit: cover;" alt="food image">
                                <div class="card-body">
                                    <div class="d-flex justify-content-between align-items-center mb-2">
                                        <h5 class="card-title mb-0">{{ item.name }}</h5>
                                        <span class="badge bg-secondary">${{ item.price }}</span>
                                    </div>
                                    <span class="badge bg-light text-dark mb-2 border">{{ item.category.toUpperCase().replace('_', ' ') }}</span>
                                    <p class="card-text text-muted text-truncate">{{ item.description || 'No description' }}</p>
                                    
                                    <div class="d-flex justify-content-between align-items-center mt-3">
                                        <span class="badge" :class="item.is_available ? 'bg-success' : 'bg-warning text-dark'">
                                            {{ item.is_available ? 'Available' : 'Unavailable' }}
                                        </span>
                                        <div class="btn-group">
                                            <button class="btn btn-sm btn-outline-secondary" @click="toggleAvailability(item)">Toggle</button>
                                            <button class="btn btn-sm btn-outline-primary" @click="editMenuItem(item)">Edit</button>
                                            <button class="btn btn-sm btn-outline-danger" @click="deleteMenuItem(item.id)">Delete</button>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- ORDERS TAB -->
                <div v-if="currentTab === 'orders'">
                    <h4 class="mb-3">Order Queue</h4>
                    <div class="table-responsive">
                        <table class="table table-striped align-middle">
                            <thead>
                                <tr>
                                    <th>Order ID</th>
                                    <th>Delivery Address</th>
                                    <th>Items Ordered</th>
                                    <th>Total Amount</th>
                                    <th>Status</th>
                                    <th>Timestamp</th>
                                    <th>Action</th>
                                </tr>
                            </thead>
                            <tbody>
                                <tr v-for="o in orders" :key="o.id">
                                    <td>#{{ o.id }}</td>
                                    <td>{{ o.delivery_address }}</td>
                                    <td>
                                        <ul class="mb-0 ps-3">
                                            <li v-for="item in o.items" :key="item.menu_item_name">
                                                {{ item.menu_item_name }} x{{ item.quantity }}
                                            </li>
                                        </ul>
                                    </td>
                                    <td>${{ o.total_amount }}</td>
                                    <td>
                                        <span class="badge text-uppercase" :class="{
                                            'bg-info text-dark': o.status === 'placed',
                                            'bg-warning text-dark': o.status === 'preparing',
                                            'bg-primary': o.status === 'out_for_delivery',
                                            'bg-success': o.status === 'delivered'
                                        }">{{ o.status }}</span>
                                    </td>
                                    <td><small>{{ o.order_timestamp }}</small></td>
                                    <td>
                                        <button v-if="o.status !== 'delivered'" class="btn btn-sm btn-success" @click="progressOrder(o.id, o.status)">
                                            Progress Status
                                        </button>
                                        <span v-else class="text-muted">Completed</span>
                                    </td>
                                </tr>
                                <tr v-if="orders.length === 0">
                                    <td colspan="7" class="text-center text-muted py-3">No active or historical orders found.</td>
                                </tr>
                            </tbody>
                        </table>
                    </div>
                </div>

                <!-- REPORTS TAB -->
                <div v-if="currentTab === 'summary'">
                    <h4 class="mb-3">Kitchen Analysis</h4>
                    <div class="row">
                        <div class="col-md-6 mb-4">
                            <div class="card shadow-sm border-0">
                                <div class="card-body">
                                    <h6 class="card-title">Revenue by Category ($)</h6>
                                    <div style="height: 280px;">
                                        <canvas ref="categoryChartRef"></canvas>
                                    </div>
                                </div>
                            </div>
                        </div>
                        <div class="col-md-6 mb-4">
                            <div class="card shadow-sm border-0">
                                <div class="card-body">
                                    <h6 class="card-title">Most Ordered Items (Popularity)</h6>
                                    <div style="height: 280px;">
                                        <canvas ref="popularChartRef"></canvas>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

            </div>
        </div>
    </div>
</template>

<style scoped>
.nav-link {
    cursor: pointer;
    font-weight: 500;
}
.nav-link.active {
    background-color: #dc3545 !important;
    color: white !important;
}
</style>
