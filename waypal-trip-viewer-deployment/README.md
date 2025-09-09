# Waypal Trip Viewer

AI-powered travel planning assistant with dynamic itinerary management.

## Features

- 🗺️ Interactive trip visualization with maps
- 📱 Responsive design for mobile and desktop
- 👤 User preference management by Telegram User ID
- 🏨 Category views (transportation, accommodations, visa)
- 🔄 Real-time trip updates
- 📊 Comprehensive trip analytics

## Tech Stack

- **Backend**: FastAPI, Python 3.11+
- **Frontend**: HTML5, CSS3, JavaScript (ES6+)
- **Maps**: Leaflet.js
- **Deployment**: Render
- **Domain**: waypal.ai

## API Endpoints

### Trip Management
- `GET /` - Main page
- `GET /trip/{trip_id}` - View specific trip
- `GET /api/trips/{trip_id}` - Get trip data as JSON
- `GET /api/trips/{trip_id}/map` - Get trip map data
- `GET /api/trips/{trip_id}/categories/{category}` - Get items by category

### User Preferences
- `GET /api/user/{telegram_user_id}/preferences` - Get user preferences
- `POST /api/user/{telegram_user_id}/preferences` - Update user preferences
- `POST /api/user/{telegram_user_id}/preferences/tags` - Add custom tag
- `DELETE /api/user/{telegram_user_id}/preferences/tags/{tag}` - Remove custom tag

### Admin
- `GET /api/admin/preferences/statistics` - Get preference statistics
- `GET /health` - Health check

## Deployment

This application is deployed on Render and accessible at https://waypal.ai

## Development

### Local Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Run development server
python trip_viewer_production.py
```

### Environment Variables
- `PORT` - Server port (default: 8000)

## Usage

The web application integrates with a Telegram bot for dynamic trip planning and provides a comprehensive interface for viewing and managing travel itineraries.












