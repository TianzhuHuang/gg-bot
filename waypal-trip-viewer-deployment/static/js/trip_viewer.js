// Trip Viewer JavaScript
class TripViewer {
    constructor() {
        this.map = null;
        this.currentTab = 'overview';
        this.tripData = window.tripData || {};
        this.init();
    }

    init() {
        this.initMap();
        this.initTabs();
        this.initFullscreen();
        this.loadTripData();
    }

    initMap() {
        // Initialize Leaflet map
        this.map = L.map('map').setView([35.6762, 139.6503], 6); // Default to Tokyo

        // Add tile layer
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '© OpenStreetMap contributors'
        }).addTo(this.map);

        // Add route markers and polyline
        this.addRouteMarkers();
    }

    addRouteMarkers() {
        if (!this.tripData.overview_map || !this.tripData.overview_map.coordinates) {
            return;
        }

        const coordinates = this.tripData.overview_map.coordinates;
        const markers = [];
        const bounds = L.latLngBounds();

        // Add markers for each day
        Object.keys(coordinates).forEach(dayKey => {
            const coord = coordinates[dayKey];
            if (coord.lat && coord.lng) {
                const marker = L.marker([coord.lat, coord.lng])
                    .bindPopup(`<b>${dayKey}</b><br>${coord.city || ''}`)
                    .addTo(this.map);
                
                markers.push(marker);
                bounds.extend([coord.lat, coord.lng]);
            }
        });

        // Add polyline if available
        if (this.tripData.overview_map.route_polyline) {
            try {
                const polyline = L.polyline(L.PolylineUtil.decode(this.tripData.overview_map.route_polyline))
                    .addTo(this.map);
            } catch (e) {
                console.warn('Could not decode polyline:', e);
            }
        } else {
            // Create simple polyline from markers
            if (markers.length > 1) {
                const latlngs = markers.map(marker => marker.getLatLng());
                L.polyline(latlngs, { color: '#667eea', weight: 3 }).addTo(this.map);
            }
        }

        // Fit map to show all markers
        if (markers.length > 0) {
            this.map.fitBounds(bounds, { padding: [20, 20] });
        }
    }

    initTabs() {
        const tabButtons = document.querySelectorAll('.tab-btn');
        const tabContents = document.querySelectorAll('.tab-content');

        tabButtons.forEach(button => {
            button.addEventListener('click', () => {
                const tabId = button.dataset.tab;
                
                // Remove active class from all tabs
                tabButtons.forEach(btn => btn.classList.remove('active'));
                tabContents.forEach(content => content.classList.remove('active'));
                
                // Add active class to clicked tab
                button.classList.add('active');
                const targetContent = document.getElementById(tabId);
                if (targetContent) {
                    targetContent.classList.add('active');
                }

                this.currentTab = tabId;
                this.onTabChange(tabId);
            });
        });
    }

    onTabChange(tabId) {
        // Update map when switching to day tabs
        if (tabId.startsWith('day')) {
            const dayNumber = parseInt(tabId.replace('day', ''));
            this.highlightDayOnMap(dayNumber);
        } else if (tabId === 'overview') {
            this.showFullRoute();
        }
    }

    highlightDayOnMap(dayNumber) {
        // Clear existing highlights
        this.map.eachLayer(layer => {
            if (layer instanceof L.CircleMarker) {
                this.map.removeLayer(layer);
            }
        });

        // Find the day data
        const day = this.tripData.days?.find(d => d.day_number === dayNumber);
        if (day && day.items) {
            // Add highlights for day activities
            day.items.forEach(item => {
                if (item.location && item.location.coordinates) {
                    const coord = item.location.coordinates;
                    L.circleMarker([coord.lat, coord.lng], {
                        radius: 8,
                        fillColor: '#ff6b6b',
                        color: '#fff',
                        weight: 2,
                        opacity: 1,
                        fillOpacity: 0.8
                    }).bindPopup(`<b>${item.title}</b>`).addTo(this.map);
                }
            });
        }
    }

    showFullRoute() {
        // Clear highlights and show full route
        this.map.eachLayer(layer => {
            if (layer instanceof L.CircleMarker) {
                this.map.removeLayer(layer);
            }
        });
        this.addRouteMarkers();
    }

    initFullscreen() {
        const fullscreenBtn = document.getElementById('fullscreenBtn');
        if (fullscreenBtn) {
            fullscreenBtn.addEventListener('click', () => {
                this.toggleFullscreen();
            });
        }
    }

    toggleFullscreen() {
        const mapContainer = document.getElementById('mapContainer');
        if (!document.fullscreenElement) {
            mapContainer.requestFullscreen().then(() => {
                setTimeout(() => {
                    this.map.invalidateSize();
                }, 100);
            });
        } else {
            document.exitFullscreen().then(() => {
                setTimeout(() => {
                    this.map.invalidateSize();
                }, 100);
            });
        }
    }

    loadTripData() {
        // Load trip data and update UI
        console.log('Trip data loaded:', this.tripData);
        
        // Update page title
        if (this.tripData.trip_name) {
            document.title = `${this.tripData.trip_name} - Waypal`;
        }
    }

    // Method to update trip data (for real-time updates)
    updateTripData(newData) {
        this.tripData = { ...this.tripData, ...newData };
        this.loadTripData();
        
        // Refresh map if needed
        if (newData.overview_map) {
            this.addRouteMarkers();
        }
    }
}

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
                    <button class="btn btn-outline" onclick="window.location.href='/trip/${trip.trip_id}'">查看详情</button>
                    <button class="btn btn-primary" onclick="window.location.href='/trip/${trip.trip_id}'">继续规划</button>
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

// Initialize based on current page
document.addEventListener('DOMContentLoaded', () => {
    if (document.getElementById('map')) {
        // Trip viewer page
        new TripViewer();
    } else if (document.getElementById('tripGrid')) {
        // Trip index page
        new TripIndex();
    }
});

// WebSocket connection for real-time updates
class TripWebSocket {
    constructor(tripId) {
        this.tripId = tripId;
        this.ws = null;
        this.init();
    }

    init() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws/trips/${this.tripId}`;
        
        this.ws = new WebSocket(wsUrl);
        
        this.ws.onopen = () => {
            console.log('WebSocket connected');
        };
        
        this.ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            this.handleUpdate(data);
        };
        
        this.ws.onclose = () => {
            console.log('WebSocket disconnected');
            // Reconnect after 3 seconds
            setTimeout(() => this.init(), 3000);
        };
    }

    handleUpdate(data) {
        if (data.type === 'trip_update' && window.tripViewer) {
            window.tripViewer.updateTripData(data.updates);
        }
    }
}

// Export for global access
window.TripViewer = TripViewer;
window.TripIndex = TripIndex;
window.TripWebSocket = TripWebSocket;
