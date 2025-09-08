// Trip Viewer JavaScript - Ultra Simple Version
console.log('🚀 Loading trip_viewer.js v2...');

// Force immediate execution
(function() {
    console.log('🚀 Starting immediate execution...');
    
    // Wait for DOM to be ready
    function waitForDOM() {
        if (document.readyState === 'loading') {
            console.log('📄 DOM still loading, waiting...');
            setTimeout(waitForDOM, 100);
            return;
        }
        
        console.log('📄 DOM ready, initializing...');
        initializeApp();
    }
    
    function initializeApp() {
        console.log('🚀 Initializing app...');
        
        // Initialize tabs
        initTabs();
        
        // Initialize map
        initMap();
        
        console.log('✅ App initialization complete');
    }
    
    function initTabs() {
        console.log('📑 Initializing tabs...');
        
        const tabButtons = document.querySelectorAll('.tab-btn');
        const tabContents = document.querySelectorAll('.tab-content');

        console.log(`Found ${tabButtons.length} tab buttons and ${tabContents.length} tab contents`);

        tabButtons.forEach((button, index) => {
            console.log(`Setting up tab button ${index}:`, button.getAttribute('data-tab'));
            
            // Remove any existing event listeners
            button.onclick = null;
            
            button.addEventListener('click', function(e) {
                e.preventDefault();
                e.stopPropagation();
                
                const tabId = button.getAttribute('data-tab');
                console.log(`Tab clicked: ${tabId}`);
                
                // Remove active class from all buttons and contents
                tabButtons.forEach(btn => btn.classList.remove('active'));
                tabContents.forEach(content => content.classList.remove('active'));
                
                // Add active class to clicked button and corresponding content
                button.classList.add('active');
                const targetContent = document.getElementById(tabId);
                if (targetContent) {
                    targetContent.classList.add('active');
                    console.log(`✅ Activated tab: ${tabId}`);
                } else {
                    console.log(`❌ Tab content not found: ${tabId}`);
                }
                
                // Update map based on tab type
                if (tabId.startsWith('day')) {
                    const dayNumber = parseInt(tabId.replace('day', ''));
                    updateMapForDay(dayNumber);
                } else if (tabId === 'overview') {
                    // Show all markers for overview
                    loadTripMapData();
                } else {
                    // For other tabs (transportation, accommodations, etc.), show all markers
                    loadTripMapData();
                }
            });
        });
    }
    
    let map = null;
    let markers = [];
    let polylines = [];
    
    function initMap() {
        console.log('🗺️ Initializing map...');
        
        // Check if Leaflet is loaded
        if (typeof L === 'undefined') {
            console.error('❌ Leaflet not loaded!');
            return;
        }
        
        console.log('✅ Leaflet loaded successfully');
        
        try {
            // Initialize Leaflet Map
            map = L.map('map').setView([35.6762, 139.6503], 6);

            // Add OpenStreetMap tiles
            L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
                attribution: '© OpenStreetMap contributors',
                maxZoom: 18
            }).addTo(map);

            console.log('✅ Map initialized');
            
            // Load trip map data
            loadTripMapData();
            
        } catch (error) {
            console.error('❌ Map initialization failed:', error);
        }
    }
    
    function loadTripMapData() {
        // Get trip ID from URL
        const pathParts = window.location.pathname.split('/');
        const tripId = pathParts[pathParts.length - 1];
        
        if (!tripId || tripId === '') {
            console.error('❌ No trip ID found in URL');
            return;
        }
        
        console.log('📡 Loading map data for trip:', tripId);
        
        fetch(`/api/trips/${tripId}/map`)
            .then(response => {
                console.log('📡 API response status:', response.status);
                if (!response.ok) {
                    throw new Error(`HTTP ${response.status}: ${response.statusText}`);
                }
                return response.json();
            })
            .then(data => {
                console.log('✅ Map data loaded:', data);
                console.log('📊 Days count:', data.days ? data.days.length : 0);
                if (data.days) {
                    data.days.forEach((day, index) => {
                        console.log(`📅 Day ${index + 1}: ${day.items ? day.items.length : 0} items`);
                    });
                }
                updateMapWithData(data);
            })
            .catch(error => {
                console.error('❌ Failed to load map data:', error);
                console.log('🔄 Adding fallback marker...');
                // Add fallback marker
                addFallbackMarker();
            });
    }
    
    function updateMapWithData(mapData) {
        if (!map) {
            console.error('❌ Map not initialized');
            return;
        }
        
        console.log('🗺️ Updating map with data...');
        
        // Clear existing markers and polylines
        clearMarkers();
        clearPolylines();
        
        let totalMarkers = 0;
        let coordinates = [];
        
        // Add markers for each day
        if (mapData.days) {
            mapData.days.forEach(day => {
                console.log(`📅 Processing day ${day.day_number} with ${day.items ? day.items.length : 0} items`);
                if (day.items) {
                    day.items.forEach(item => {
                        if (item.location && item.location.coordinates) {
                            const coords = item.location.coordinates;
                            if (coords.lat && coords.lng) {
                                console.log(`📍 Adding marker for: ${item.title} at [${coords.lat}, ${coords.lng}]`);
                                addMarker(coords.lat, coords.lng, item.title, day.day_number);
                                coordinates.push([coords.lat, coords.lng]);
                                totalMarkers++;
                            } else {
                                console.log(`⚠️ Invalid coordinates for: ${item.title}`, coords);
                            }
                        } else {
                            console.log(`⚠️ No location/coordinates for: ${item.title}`);
                        }
                    });
                }
            });
        } else {
            console.log('⚠️ No days data in mapData');
        }
        
        console.log(`✅ Total markers added: ${totalMarkers}`);
        
        // Add polylines to connect the points
        if (coordinates.length > 1) {
            const polyline = L.polyline(coordinates, {
                color: '#3388ff',
                weight: 3,
                opacity: 0.7,
                smoothFactor: 1
            }).addTo(map);
            polylines.push(polyline);
            console.log(`🔗 Added polyline connecting ${coordinates.length} points`);
        }
        
        // Fit map to show all markers
        if (markers.length > 0) {
            const group = new L.featureGroup(markers);
            map.fitBounds(group.getBounds().pad(0.1));
            console.log('🗺️ Map bounds updated to show all markers');
        } else {
            console.log('⚠️ No markers to display');
        }
    }
    
    function addMarker(lat, lng, title, dayNumber) {
        if (!map) return;
        
        const marker = L.marker([lat, lng]).addTo(map);
        marker.bindPopup(`<b>DAY ${dayNumber}</b><br/>${title}`);
        markers.push(marker);
        
        console.log(`✅ Added marker for DAY ${dayNumber}: ${title} at [${lat}, ${lng}]`);
    }
    
    function clearMarkers() {
        markers.forEach(marker => {
            map.removeLayer(marker);
        });
        markers = [];
    }
    
    function clearPolylines() {
        polylines.forEach(polyline => map.removeLayer(polyline));
        polylines = [];
    }
    
    function addFallbackMarker() {
        if (!map) return;
        
        const marker = L.marker([35.6762, 139.6503]).addTo(map)
            .bindPopup('Tokyo Test Marker')
            .openPopup();
        markers.push(marker);
    }
    
    function updateMapForDay(dayNumber) {
        console.log(`🗺️ Updating map for DAY ${dayNumber}`);
        
        // Get trip ID from URL
        const pathParts = window.location.pathname.split('/');
        const tripId = pathParts[pathParts.length - 1];
        
        if (!tripId || tripId === '') {
            console.error('❌ No trip ID found in URL');
            return;
        }
        
        fetch(`/api/trips/${tripId}/map`)
            .then(response => response.json())
            .then(data => {
                if (data.days) {
                    const day = data.days.find(d => d.day_number === dayNumber);
                    if (day) {
                        // Clear existing markers
                        clearMarkers();
                        
                        // Add markers for this day only
                        day.items.forEach(item => {
                            if (item.location && item.location.coordinates) {
                                const coords = item.location.coordinates;
                                if (coords.lat && coords.lng) {
                                    addMarker(coords.lat, coords.lng, item.title, dayNumber);
                                }
                            }
                        });
                        
                        // Fit map to show markers for this day
                        if (markers.length > 0) {
                            const group = new L.featureGroup(markers);
                            map.fitBounds(group.getBounds().pad(0.1));
                        } else {
                            // If no markers for this day, show all days
                            updateMapWithData(data);
                        }
                    }
                }
            })
            .catch(error => {
                console.error('❌ Failed to update map for day:', error);
            });
    }
    
    // Start the process
    waitForDOM();
})();

console.log('🚀 trip_viewer.js v2 loaded');