<script setup>
import { ref, onMounted, onBeforeUnmount, computed } from 'vue'
import { useRouter } from 'vue-router'
import axios from 'axios'
import { Chart, BarController, BarElement, CategoryScale, LinearScale, PieController, ArcElement, Tooltip, Legend } from 'chart.js'

Chart.register(BarController, BarElement, CategoryScale, LinearScale, PieController, ArcElement, Tooltip, Legend)

const router = useRouter()
const currentTab = ref('browse')
const token = ref('')
const message = ref('')
const isSuccess = ref(false)

// Data arrays
const menuItems = ref([])
const orders = ref([])
const cart = ref([]) // cart item format: { menu_item_id, name, price, quantity }
const deliveryAddress = ref('')

// Categorized display
const activeCategory = ref('starters')

// Rating states
const ratingData = ref({ order_id: null, rating: 5, review_text: '' })
const showRatingForm = ref(false)

// CSV & Charts
const spendingChartRef = ref(null)
const spendingChartInstance = ref(null)
const totalOrders = ref(0)
const totalSpent = ref(0)
const avgRating = ref(0)

const exportMessage = ref('')
const downl = ref('')
const downR = ref(false)
let starpoll = null
let orderStatusPoll = null

onMounted(() => {
    token.value = localStorage.getItem('token')
    const role = localStorage.getItem('role')
    if (!token.value || role !== 'user') {
        router.push('/')
        return
    }
    fetchMenu()
    
    // Poll orders status every 5 seconds
    fetchOrders()
    orderStatusPoll = setInterval(fetchOrders, 5000)

    const file_name = localStorage.getItem('file_name')
    if (file_name && file_name !== 'none') {
        stpoll()
    }
})

onBeforeUnmount(() => {
    if (orderStatusPoll) clearInterval(orderStatusPoll)
    if (starpoll) clearInterval(starpoll)
})

const switchTab = (tab) => {
    currentTab.value = tab
    message.value = ''
    if (tab === 'browse') fetchMenu()
    if (tab === 'track') fetchOrders()
    if (tab === 'summary') {
        fetchOrders()
        fetchSummary()
    }
}

// 1. Browse Menu & Cart functions
const fetchMenu = async () => {
    try {
        const res = await axios.get('http://localhost:5000/admin/home', {
            headers: { Authorization: `Bearer ${token.value}` }
        })
        menuItems.value = res.data.all_items.filter(item => item.is_available)
    } catch (err) {
        message.value = 'Failed to load menu items'
        isSuccess.value = false
    }
}

const addToCart = (item) => {
    const existing = cart.value.find(c => c.menu_item_id === item.id)
    if (existing) {
        existing.quantity += 1
    } else {
        cart.value.push({
            menu_item_id: item.id,
            name: item.name,
            price: item.price,
            quantity: 1
        })
    }
    message.value = `${item.name} added to cart!`
    isSuccess.value = true
}

const updateCartQuantity = (item, amt) => {
    item.quantity += amt
    if (item.quantity <= 0) {
        cart.value = cart.value.filter(c => c.menu_item_id !== item.menu_item_id)
    }
}

const checkoutTotal = computed(() => {
    return cart.value.reduce((sum, item) => sum + item.price * item.quantity, 0)
})

const placeOrder = async () => {
    if (cart.value.length === 0) return
    if (!deliveryAddress.value) {
        message.value = 'Please provide a delivery address'
        isSuccess.value = false
        return
    }

    try {
        const res = await axios.post('http://localhost:5000/user/book/0', {
            items: cart.value,
            delivery_address: deliveryAddress.value
        }, {
            headers: { Authorization: `Bearer ${token.value}` }
        })
        message.value = res.data.message || 'Order placed successfully!'
        isSuccess.value = true
        cart.value = []
        deliveryAddress.value = ''
        fetchOrders()
        switchTab('track')
    } catch (err) {
        message.value = err.response?.data?.message || 'Failed to place order'
        isSuccess.value = false
    }
}

// 2. Track & Rate Orders functions
const fetchOrders = async () => {
    try {
        const res = await axios.get('http://localhost:5000/user/home', {
            headers: { Authorization: `Bearer ${token.value}` }
        })
        orders.value = res.data.all_orders
    } catch (err) {
        // fail silently in background polling
    }
}

const openRating = (order) => {
    ratingData.value = { order_id: order.id, rating: 5, review_text: '' }
    showRatingForm.value = true
    message.value = ''
}

const submitRating = async () => {
    try {
        const res = await axios.post('http://localhost:5000/user/add_rating', ratingData.value, {
            headers: { Authorization: `Bearer ${token.value}` }
        })
        message.value = res.data.message || 'Rating submitted!'
        isSuccess.value = true
        showRatingForm.value = false
        fetchOrders()
    } catch (err) {
        message.value = err.response?.data?.message || 'Failed to submit rating'
        isSuccess.value = false
    }
}

// 3. CSV & Summary reports functions
const fetchSummary = async () => {
    try {
        const res = await axios.get('http://localhost:5000/user/summary', {
            headers: { Authorization: `Bearer ${token.value}` }
        })
        const data = res.data
        totalOrders.value = data.total_orders
        totalSpent.value = data.total_spent
        avgRating.value = data.avg_rating
        
        const spending = data.spending_data || []
        if (spending.length > 0) {
            if (spendingChartInstance.value) spendingChartInstance.value.destroy()
            spendingChartInstance.value = new Chart(spendingChartRef.value, {
                type: 'pie',
                data: {
                    labels: spending.map(s => s.category.toUpperCase().replace('_', ' ')),
                    datasets: [{
                        data: spending.map(s => s.amount),
                        backgroundColor: ['rgba(255, 99, 132, 0.7)', 'rgba(54, 162, 235, 0.7)', 'rgba(255, 206, 86, 0.7)', 'rgba(75, 192, 192, 0.7)']
                    }]
                },
                options: { responsive: true, maintainAspectRatio: false }
            })
        }
    } catch (err) {
        // fail silently
    }
}

// CSV Export Methods
const triggerExport = async () => {
    try {
        const pat = await axios.get('http://localhost:5000/user/export_csv', {
            headers: { Authorization: `Bearer ${token.value}` }
        })
        const file_name = pat.data.file_name
        localStorage.setItem('file_name', file_name)
        exportMessage.value = 'CSV Export has been scheduled and is processing...'
        stpoll()
    } catch (err) {
        exportMessage.value = 'Failed to schedule CSV export'
    }
}

const checkdownl = async () => {
    const file_name = localStorage.getItem('file_name')
    if (!file_name || file_name === 'none') return

    try {
        const pat = await axios.get(`http://localhost:5000/user/export_csv/${file_name}`, {
            headers: { Authorization: `Bearer ${token.value}` },
            responseType: 'blob'
        })
        if (pat.status === 200) {
            downl.value = URL.createObjectURL(pat.data)
            downR.value = true
            exportMessage.value = 'CSV Export complete! Ready for download.'
            if (starpoll) {
                clearInterval(starpoll)
                starpoll = null
            }
        }
    } catch (e) {
        // Not ready yet
    }
}

const stpoll = () => {
    if (starpoll) clearInterval(starpoll)
    starpoll = setInterval(checkdownl, 3000)
}

const cleardownl = () => {
    localStorage.removeItem('file_name')
    downR.value = false
    exportMessage.value = ''
    if (downl.value) {
        URL.revokeObjectURL(downl.value)
        downl.value = ''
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
            <h2>Food Ordering Dashboard</h2>
            <span class="badge bg-primary">Guest Mode</span>
        </div>
        
        <nav class="nav nav-pills flex-column flex-sm-row mb-4 p-2 bg-light rounded shadow-sm">
            <button class="flex-sm-fill text-sm-center nav-link border-0" :class="{ active: currentTab === 'browse' }" @click="switchTab('browse')">Browse Menu</button>
            <button class="flex-sm-fill text-sm-center nav-link border-0" :class="{ active: currentTab === 'track' }" @click="switchTab('track')">Track Orders</button>
            <button class="flex-sm-fill text-sm-center nav-link border-0" :class="{ active: currentTab === 'summary' }" @click="switchTab('summary')">Order Analysis</button>
            <button class="flex-sm-fill text-sm-center nav-link border-0 text-danger" @click="logout">Logout</button>
        </nav>

        <div v-if="message" class="alert mb-3" :class="isSuccess ? 'alert-success' : 'alert-danger'" role="alert">
            {{ message }}
        </div>

        <div class="card shadow-sm border-0">
            <div class="card-body p-4">

                <!-- BROWSE MENU TAB -->
                <div v-if="currentTab === 'browse'">
                    <div class="row">
                        <!-- Categories and list -->
                        <div class="col-md-8">
                            <h4 class="mb-3">Our Menu</h4>
                            <div class="btn-group mb-3 w-100">
                                <button class="btn" :class="activeCategory === 'starters' ? 'btn-danger' : 'btn-outline-danger'" @click="activeCategory = 'starters'">Starters</button>
                                <button class="btn" :class="activeCategory === 'main_course' ? 'btn-danger' : 'btn-outline-danger'" @click="activeCategory = 'main_course'">Main Course</button>
                                <button class="btn" :class="activeCategory === 'desserts' ? 'btn-danger' : 'btn-outline-danger'" @click="activeCategory = 'desserts'">Desserts</button>
                                <button class="btn" :class="activeCategory === 'beverages' ? 'btn-danger' : 'btn-outline-danger'" @click="activeCategory = 'beverages'">Beverages</button>
                            </div>

                            <div class="row row-cols-1 row-cols-md-2 g-3">
                                <div class="col" v-for="item in menuItems.filter(i => i.category === activeCategory)" :key="item.id">
                                    <div class="card h-100 shadow-sm border border-light">
                                        <img v-if="item.image_url" :src="item.image_url" @error="$event.target.src='https://images.unsplash.com/photo-1498837167922-ddd27525d352?w=500'" class="card-img-top" style="height: 140px; object-fit: cover;" alt="food">
                                        <div class="card-body">
                                            <div class="d-flex justify-content-between align-items-center">
                                                <h6 class="card-title fw-bold mb-0">{{ item.name }}</h6>
                                                <span class="badge bg-secondary">${{ item.price }}</span>
                                            </div>
                                            <p class="card-text text-muted small mt-2 text-truncate">{{ item.description || 'Tasty and fresh!' }}</p>
                                            <button class="btn btn-sm btn-danger w-100 mt-2" @click="addToCart(item)">Add to Cart</button>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <!-- Cart column -->
                        <div class="col-md-4 mt-4 mt-md-0">
                            <div class="card bg-light border-0 shadow-sm">
                                <div class="card-body">
                                    <h5 class="card-title text-primary">Shopping Cart</h5>
                                    <div v-if="cart.length === 0" class="text-muted text-center py-4">Your cart is empty.</div>
                                    <div v-else>
                                        <div v-for="c in cart" :key="c.menu_item_id" class="d-flex justify-content-between align-items-center mb-3">
                                            <div>
                                                <h6 class="mb-0">{{ c.name }}</h6>
                                                <small class="text-muted">${{ c.price }} each</small>
                                            </div>
                                            <div class="d-flex align-items-center gap-2">
                                                <button class="btn btn-sm btn-outline-secondary py-0 px-2" @click="updateCartQuantity(c, -1)">-</button>
                                                <span>{{ c.quantity }}</span>
                                                <button class="btn btn-sm btn-outline-secondary py-0 px-2" @click="updateCartQuantity(c, 1)">+</button>
                                            </div>
                                        </div>
                                        <hr>
                                        <div class="d-flex justify-content-between align-items-center mb-3 fw-bold">
                                            <span>Total Amount:</span>
                                            <span>${{ checkoutTotal }}</span>
                                        </div>
                                        
                                        <div class="mb-3">
                                            <label class="form-label small">Delivery Address</label>
                                            <input type="text" class="form-control form-control-sm" v-model="deliveryAddress" placeholder="Enter delivery address" required>
                                        </div>

                                        <button class="btn btn-primary w-100 py-2" @click="placeOrder">
                                            Checkout & Order
                                        </button>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- TRACK ORDERS TAB -->
                <div v-if="currentTab === 'track'">
                    <h4 class="mb-3">Track Your Orders</h4>
                    
                    <!-- Rating Modal/Form overlay -->
                    <div v-if="showRatingForm" class="card bg-light mb-4 border border-warning shadow-sm">
                        <div class="card-body">
                            <h5>Rate Order #{{ ratingData.order_id }}</h5>
                            <form @submit.prevent="submitRating">
                                <div class="row g-3 align-items-center">
                                    <div class="col-md-3">
                                        <label class="form-label">Rating (1 to 5 Stars)</label>
                                        <select class="form-select" v-model.number="ratingData.rating">
                                            <option :value="5">⭐⭐⭐⭐⭐ (5)</option>
                                            <option :value="4">⭐⭐⭐⭐ (4)</option>
                                            <option :value="3">⭐⭐⭐ (3)</option>
                                            <option :value="2">⭐⭐ (2)</option>
                                            <option :value="1">⭐ (1)</option>
                                        </select>
                                    </div>
                                    <div class="col-md-9">
                                        <label class="form-label">Review text</label>
                                        <input type="text" class="form-control" v-model="ratingData.review_text" placeholder="Explain your experience">
                                    </div>
                                </div>
                                <div class="mt-3">
                                    <button type="submit" class="btn btn-warning me-2 btn-sm">Submit Review</button>
                                    <button type="button" class="btn btn-secondary btn-sm" @click="showRatingForm = false">Cancel</button>
                                </div>
                            </form>
                        </div>
                    </div>

                    <!-- Orders table -->
                    <div class="table-responsive">
                        <table class="table table-striped align-middle">
                            <thead>
                                <tr>
                                    <th>Order ID</th>
                                    <th>Address</th>
                                    <th>Items</th>
                                    <th>Amount</th>
                                    <th>Timestamp</th>
                                    <th>Status (Tracking)</th>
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
                                    <td><small>{{ o.order_timestamp }}</small></td>
                                    <td>
                                        <!-- Visual status progression bar -->
                                        <div class="d-flex flex-column">
                                            <span class="badge text-uppercase mb-1" :class="{
                                                'bg-info text-dark': o.status === 'placed',
                                                'bg-warning text-dark': o.status === 'preparing',
                                                'bg-primary': o.status === 'out_for_delivery',
                                                'bg-success': o.status === 'delivered'
                                            }">{{ o.status }}</span>
                                            
                                            <!-- Progress representation -->
                                            <div class="progress" style="height: 6px; width: 120px;">
                                                <div class="progress-bar bg-success" role="progressbar" :style="{
                                                    width: o.status === 'placed' ? '25%' :
                                                           o.status === 'preparing' ? '50%' :
                                                           o.status === 'out_for_delivery' ? '75%' : '100%'
                                                }"></div>
                                            </div>
                                        </div>
                                    </td>
                                    <td>
                                        <button v-if="o.status === 'delivered'" class="btn btn-sm btn-outline-warning" @click="openRating(o)">
                                            Rate Order
                                        </button>
                                        <span v-else class="text-muted small">In cooking...</span>
                                    </td>
                                </tr>
                                <tr v-if="orders.length === 0">
                                    <td colspan="7" class="text-center text-muted py-3">No orders placed yet. Go to Browse Menu to order!</td>
                                </tr>
                            </tbody>
                        </table>
                    </div>
                </div>

                <!-- SUMMARY REPORTS & EXPORTS TAB -->
                <div v-if="currentTab === 'summary'">
                    <h4 class="mb-3">Your Spending & Activity</h4>
                    
                    <div class="row mb-4">
                        <div class="col-md-4">
                            <div class="card bg-danger text-white shadow-sm border-0">
                                <div class="card-body">
                                    <h6>Total Spent</h6>
                                    <h3>${{ totalSpent }}</h3>
                                </div>
                            </div>
                        </div>
                        <div class="col-md-4">
                            <div class="card bg-info text-white shadow-sm border-0">
                                <div class="card-body">
                                    <h6>Orders Placed</h6>
                                    <h3>{{ totalOrders }}</h3>
                                </div>
                            </div>
                        </div>
                        <div class="col-md-4">
                            <div class="card bg-success text-white shadow-sm border-0">
                                <div class="card-body">
                                    <h6>Your Average Rating Given</h6>
                                    <h3>{{ avgRating }} / 5</h3>
                                </div>
                            </div>
                        </div>
                    </div>

                    <div class="row mb-4">
                        <div class="col-md-6 offset-md-3">
                            <div class="card shadow-sm border-0">
                                <div class="card-body">
                                    <h6 class="card-title text-center">Spending by Food Category</h6>
                                    <div style="height: 240px;">
                                        <canvas ref="spendingChartRef"></canvas>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>

                    <!-- CSV Export Section -->
                    <hr class="my-4">
                    <div class="d-flex align-items-center flex-wrap gap-3">
                        <button class="btn btn-outline-primary" @click="triggerExport">Export Order History (CSV)</button>
                        <button v-if="downR" class="btn btn-secondary text-sm" @click="cleardownl">Clear Export</button>
                    </div>

                    <div v-if="exportMessage" class="alert mt-3" :class="downR ? 'alert-success' : 'alert-info'" role="alert">
                        {{ exportMessage }}
                        <div v-if="downR" class="mt-2">
                            <a :href="downl" target="_blank" class="btn btn-success btn-sm" download="order_history.csv">Download CSV</a>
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
