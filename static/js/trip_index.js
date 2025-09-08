// Trip Index JavaScript
class TripIndex {
    constructor() {
        this.init();
    }

    init() {
        this.loadTrips();
        this.initEventListeners();
    }

    loadTrips() {
        // Load trips from API
        fetch('/api/user/123/trips') // Replace with actual user ID
            .then(response => response.json())
            .then(trips => {
                this.renderTrips(trips);
            })
            .catch(error => {
                console.error('Error loading trips:', error);
                this.showEmptyState();
            });
    }

    renderTrips(trips) {
        const tripGrid = document.getElementById('tripGrid');
        const emptyState = document.getElementById('emptyState');

        if (trips.length === 0) {
            this.showEmptyState();
            return;
        }

        tripGrid.innerHTML = trips.map(trip => this.createTripCard(trip)).join('');
        emptyState.style.display = 'none';
    }

    createTripCard(trip) {
        return `
            <div class="trip-card" data-trip-id="${trip.trip_id}">
                <div class="trip-header">
                    <div class="trip-title">${trip.trip_name}</div>
                    <div class="trip-status ${trip.status}">${this.getStatusText(trip.status)}</div>
                </div>
                <div class="trip-meta">
                    <div class="meta-item">
                        <i class="fas fa-calendar"></i>
                        <span>${trip.days_count}天行程</span>
                    </div>
                    <div class="meta-item">
                        <i class="fas fa-yen-sign"></i>
                        <span>${trip.budget_per_person}</span>
                    </div>
                    <div class="meta-item">
                        <i class="fas fa-map-marker-alt"></i>
                        <span>${trip.departure_info.departure_city} → ${trip.departure_info.arrival_airport}</span>
                    </div>
                </div>
                <div class="trip-preview">
                    <div class="day-preview">
                        <span class="day-number">DAY 1</span>
                        <span class="day-route">${trip.departure_info.departure_city} → ${trip.departure_info.arrival_airport}</span>
                    </div>
                    <div class="day-preview">
                        <span class="day-number">DAY 2</span>
                        <span class="day-route">市区游览</span>
                    </div>
                    <div class="day-preview">
                        <span class="day-number">DAY 3</span>
                        <span class="day-route">周边景点</span>
                    </div>
                </div>
                <div class="trip-actions">
                    <button class="btn btn-outline" onclick="window.location.href='/trip/sample'">查看详情</button>
                    <button class="btn btn-primary" onclick="window.location.href='/trip/sample'">继续规划</button>
                </div>
            </div>
        `;
    }

    getStatusText(status) {
        const statusMap = {
            'active': '进行中',
            'completed': '已完成',
            'draft': '草稿',
            'cancelled': '已取消'
        };
        return statusMap[status] || status;
    }

    showEmptyState() {
        const tripGrid = document.getElementById('tripGrid');
        const emptyState = document.getElementById('emptyState');
        
        tripGrid.innerHTML = '';
        emptyState.style.display = 'block';
    }

    initEventListeners() {
        // Add event listeners for buttons and interactions
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('btn-primary') && e.target.textContent.includes('创建')) {
                this.createNewTrip();
            }
        });
    }

    createNewTrip() {
        // Redirect to trip creation or open modal
        console.log('Creating new trip...');
        // Implementation for creating new trip
    }
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    new TripIndex();
});
