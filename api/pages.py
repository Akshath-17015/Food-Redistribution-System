"""
Three-role page templates for food redistribution system (Restoration Step).
Provides HTML content for role selection, login, and role-based dashboards.
Uses simple HTML/CSS/vanilla JavaScript with no build system.
"""

# ============================================================================
# ROLE SELECTION PAGE
# ============================================================================

ROLE_SELECTION_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Food Redistribution System - Choose Your Role</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 20px;
        }
        .container {
            background: white;
            border-radius: 16px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            max-width: 1000px;
            width: 100%;
            overflow: hidden;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 60px 40px;
            text-align: center;
        }
        .header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
        }
        .header p {
            font-size: 1.1em;
            opacity: 0.9;
        }
        .roles-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 30px;
            padding: 60px 40px;
        }
        .role-card {
            text-align: center;
            padding: 40px 30px;
            border: 2px solid #f0f0f0;
            border-radius: 12px;
            cursor: pointer;
            transition: all 0.3s ease;
            text-decoration: none;
            color: inherit;
            display: block;
        }
        .role-card:hover {
            border-color: #667eea;
            box-shadow: 0 10px 30px rgba(102, 126, 234, 0.2);
            transform: translateY(-5px);
        }
        .role-icon {
            font-size: 3.5em;
            margin-bottom: 20px;
            display: block;
        }
        .role-card h2 {
            font-size: 1.5em;
            margin-bottom: 10px;
            color: #333;
        }
        .role-card p {
            color: #666;
            font-size: 0.95em;
            line-height: 1.6;
            margin-bottom: 20px;
        }
        .role-button {
            display: inline-block;
            padding: 12px 30px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 6px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
            text-decoration: none;
        }
        .role-button:hover {
            transform: scale(1.05);
            box-shadow: 0 5px 15px rgba(102, 126, 234, 0.3);
        }
        .footer {
            background: #f8f9fa;
            padding: 20px 40px;
            text-align: center;
            color: #666;
            font-size: 0.9em;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🍽️ Food Redistribution System</h1>
            <p>Select your role to proceed</p>
        </div>

        <div class="roles-grid">
            <a href="/restaurant/login" class="role-card">
                <span class="role-icon">🏪</span>
                <h2>Restaurant</h2>
                <p>Share surplus food with those in need. Post your available food offers and connect with NGOs.</p>
                <div class="role-button">Enter as Restaurant</div>
            </a>

            <a href="/ngo/login" class="role-card">
                <span class="role-icon">🏢</span>
                <h2>NGO</h2>
                <p>Receive surplus food from restaurants. Browse available offers and manage your beneficiaries.</p>
                <div class="role-button">Enter as NGO</div>
            </a>

            <a href="/logistics/login" class="role-card">
                <span class="role-icon">🚚</span>
                <h2>Logistics</h2>
                <p>Coordinate deliveries between restaurants and NGOs. Track routes and delivery status.</p>
                <div class="role-button">Enter as Logistics</div>
            </a>
        </div>

        <div class="footer">
            <p>🔒 Local Demo Mode - All data stored locally in SQLite | FastAPI Backend</p>
        </div>
    </div>
</body>
</html>
"""

# ============================================================================
# RESTAURANT LOGIN & DASHBOARD
# ============================================================================

# ============================================================================
# RESTAURANT LOGIN & REGISTRATION
# ============================================================================

RESTAURANT_LOGIN_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Restaurant Login - Food Redistribution</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 20px;
        }
        .container {
            background: white;
            border-radius: 16px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            max-width: 500px;
            width: 100%;
            overflow: hidden;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px;
            text-align: center;
        }
        .header h1 { font-size: 2em; margin-bottom: 10px; }
        .content {
            padding: 40px;
        }
        .form-group {
            margin-bottom: 20px;
        }
        label {
            display: block;
            font-weight: 600;
            margin-bottom: 8px;
            color: #333;
        }
        input, select {
            width: 100%;
            padding: 12px;
            border: 1px solid #ddd;
            border-radius: 6px;
            font-size: 1em;
            font-family: inherit;
        }
        input:focus, select:focus {
            outline: none;
            border-color: #667eea;
            box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
        }
        .submit-btn {
            width: 100%;
            padding: 14px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 6px;
            font-weight: 600;
            cursor: pointer;
            font-size: 1em;
            transition: all 0.3s ease;
        }
        .submit-btn:hover { transform: translateY(-2px); box-shadow: 0 5px 15px rgba(102, 126, 234, 0.3); }
        .back-link {
            text-align: center;
            margin-top: 20px;
        }
        .back-link a {
            color: #667eea;
            text-decoration: none;
            font-weight: 600;
        }
        .back-link a:hover { text-decoration: underline; }
        .info {
            background: #f0f4ff;
            padding: 15px;
            border-radius: 6px;
            margin-bottom: 20px;
            color: #333;
            font-size: 0.9em;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🏪 Restaurant Login</h1>
            <p>Donate Surplus Food</p>
        </div>

        <div class="content">
            <div class="info">
                🔑 Enter your registered email and password to log in.
            </div>

            <form id="login-form">
                <div class="form-group">
                    <label for="restaurant-email">Email / Username *</label>
                    <input type="email" id="restaurant-email" placeholder="e.g., donor@restaurant.com" required>
                </div>

                <div class="form-group">
                    <label for="restaurant-password">Password *</label>
                    <input type="password" id="restaurant-password" placeholder="Enter password" required>
                </div>

                <button type="submit" class="submit-btn">Login to Restaurant Portal</button>
            </form>

            <div class="back-link">
                <p style="margin-bottom: 10px;">Don't have an account? <a href="/restaurant/register">Register Restaurant</a></p>
                <a href="/">← Back to Role Selection</a>
            </div>
        </div>
    </div>

    <script>
        document.getElementById('login-form').addEventListener('submit', async (e) => {
            e.preventDefault();
            const email = document.getElementById('restaurant-email').value;
            const password = document.getElementById('restaurant-password').value;
            
            try {
                const res = await fetch('/auth/restaurant/login', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ email, password })
                });

                if (res.ok) {
                    const data = await res.json();
                    sessionStorage.setItem('role', 'restaurant');
                    sessionStorage.setItem('restaurant_id', data.user_id);
                    sessionStorage.setItem('restaurant_name', data.name);
                    window.location.href = '/restaurant';
                } else {
                    const err = await res.json();
                    alert('Login failed: ' + (err.detail || 'Invalid credentials'));
                }
            } catch (e) {
                alert('Error: ' + e.message);
            }
        });
    </script>
</body>
</html>
"""

RESTAURANT_REGISTER_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Restaurant Registration - Food Redistribution</title>
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 20px;
        }
        .container {
            background: white;
            border-radius: 16px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            max-width: 600px;
            width: 100%;
            overflow: hidden;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px;
            text-align: center;
        }
        .header h1 { font-size: 2em; margin-bottom: 10px; }
        .content { padding: 40px; }
        .form-group { margin-bottom: 20px; }
        label { display: block; font-weight: 600; margin-bottom: 8px; color: #333; }
        input, select {
            width: 100%;
            padding: 12px;
            border: 1px solid #ddd;
            border-radius: 6px;
            font-size: 1em;
            font-family: inherit;
        }
        input:focus, select:focus {
            outline: none;
            border-color: #667eea;
            box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
        }
        .form-row { display: flex; gap: 15px; }
        .form-row .form-group { flex: 1; }
        #map {
            height: 250px;
            border-radius: 8px;
            border: 1px solid #ccc;
            margin-top: 8px;
            margin-bottom: 15px;
            z-index: 1;
        }
        .submit-btn {
            width: 100%;
            padding: 14px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 6px;
            font-weight: 600;
            cursor: pointer;
            font-size: 1em;
            transition: all 0.3s ease;
        }
        .submit-btn:hover { transform: translateY(-2px); box-shadow: 0 5px 15px rgba(102, 126, 234, 0.3); }
        .back-link { text-align: center; margin-top: 20px; }
        .back-link a { color: #667eea; text-decoration: none; font-weight: 600; }
        .back-link a:hover { text-decoration: underline; }
        .info {
            background: #f0f4ff;
            padding: 15px;
            border-radius: 6px;
            margin-bottom: 20px;
            color: #333;
            font-size: 0.9em;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🏪 Restaurant Registration</h1>
            <p>Register Your Donor Account</p>
        </div>

        <div class="content">
            <div class="info">
                📝 Register your restaurant and select your location on the map.
            </div>

            <form id="register-form">
                <div class="form-group">
                    <label for="reg-name">Restaurant Name *</label>
                    <input type="text" id="reg-name" placeholder="e.g., Spice Garden" required>
                </div>

                <div class="form-group">
                    <label for="reg-email">Email Address *</label>
                    <input type="email" id="reg-email" placeholder="e.g., donor@restaurant.com" required>
                </div>

                <div class="form-group">
                    <label for="reg-password">Password *</label>
                    <input type="password" id="reg-password" placeholder="Min 4 characters" minlength="4" required>
                </div>

                <div class="form-group">
                    <label for="reg-phone">Contact Phone</label>
                    <input type="tel" id="reg-phone" placeholder="e.g., +1234567890">
                </div>

                <div class="form-group">
                    <label>📍 Restaurant Pickup Location (Interactive Map)</label>
                    <div id="map"></div>
                    <small style="color: #666;">Click or drag the marker to pick your restaurant's location</small>
                </div>

                <div class="form-row">
                    <div class="form-group">
                        <label for="reg-lat">Latitude *</label>
                        <input type="number" id="reg-lat" placeholder="12.97" step="any" min="-90" max="90" value="12.9716" required>
                    </div>

                    <div class="form-group">
                        <label for="reg-lng">Longitude *</label>
                        <input type="number" id="reg-lng" placeholder="77.58" step="any" min="-180" max="180" value="77.5946" required>
                    </div>
                </div>

                <button type="submit" class="submit-btn">Create Restaurant Account</button>
            </form>

            <div class="back-link">
                <p style="margin-bottom: 10px;">Already have an account? <a href="/restaurant/login">Login here</a></p>
                <a href="/">← Back to Role Selection</a>
            </div>
        </div>
    </div>

    <script>
        // Initialize Leaflet Map
        const defaultLat = 12.9716;
        const defaultLng = 77.5946;
        const map = L.map('map').setView([defaultLat, defaultLng], 13);

        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            maxZoom: 19,
            attribution: '© OpenStreetMap'
        }).addTo(map);

        const marker = L.marker([defaultLat, defaultLng], { draggable: true }).addTo(map);

        function updateCoords(lat, lng) {
            document.getElementById('reg-lat').value = parseFloat(lat).toFixed(4);
            document.getElementById('reg-lng').value = parseFloat(lng).toFixed(4);
        }

        marker.on('dragend', function() {
            const pos = marker.getLatLng();
            updateCoords(pos.lat, pos.lng);
        });

        map.on('click', function(e) {
            marker.setLatLng(e.latlng);
            updateCoords(e.latlng.lat, e.latlng.lng);
        });

        document.getElementById('reg-lat').addEventListener('input', syncInputsToMap);
        document.getElementById('reg-lng').addEventListener('input', syncInputsToMap);

        function syncInputsToMap() {
            const lat = parseFloat(document.getElementById('reg-lat').value);
            const lng = parseFloat(document.getElementById('reg-lng').value);
            if (!isNaN(lat) && !isNaN(lng)) {
                marker.setLatLng([lat, lng]);
                map.panTo([lat, lng]);
            }
        }

        document.getElementById('register-form').addEventListener('submit', async (e) => {
            e.preventDefault();
            const name = document.getElementById('reg-name').value;
            const email = document.getElementById('reg-email').value;
            const password = document.getElementById('reg-password').value;
            const phone = document.getElementById('reg-phone').value;
            const lat = document.getElementById('reg-lat').value;
            const lng = document.getElementById('reg-lng').value;

            try {
                const res = await fetch('/auth/restaurant/register', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        name,
                        email,
                        password,
                        phone: phone || null,
                        latitude: parseFloat(lat),
                        longitude: parseFloat(lng)
                    })
                });

                if (res.ok) {
                    const data = await res.json();
                    sessionStorage.setItem('role', 'restaurant');
                    sessionStorage.setItem('restaurant_id', data.id);
                    sessionStorage.setItem('restaurant_name', data.name);
                    sessionStorage.setItem('restaurant_lat', data.latitude);
                    sessionStorage.setItem('restaurant_lng', data.longitude);
                    alert('Registration successful!');
                    window.location.href = '/restaurant';
                } else {
                    const err = await res.json();
                    alert('Registration failed: ' + (err.detail || 'Error registering account'));
                }
            } catch (e) {
                alert('Error: ' + e.message);
            }
        });
    </script>
</body>
</html>
"""

RESTAURANT_DASHBOARD = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Restaurant Portal - Food Redistribution</title>
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 12px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.2);
            overflow: hidden;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px 40px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .header-left h1 { font-size: 2em; margin-bottom: 5px; }
        .header-info { font-size: 0.9em; opacity: 0.9; }
        .logout-btn {
            background: rgba(255,255,255,0.2);
            color: white;
            border: 1px solid white;
            padding: 8px 16px;
            border-radius: 6px;
            cursor: pointer;
            font-weight: 600;
        }
        .logout-btn:hover { background: rgba(255,255,255,0.3); }
        .content {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            padding: 40px;
        }
        @media (max-width: 768px) { .content { grid-template-columns: 1fr; } }
        .section {
            background: #f8f9fa;
            border-radius: 8px;
            padding: 25px;
            border: 1px solid #e0e0e0;
            margin-bottom: 20px;
        }
        .section h2 {
            color: #667eea;
            margin-bottom: 20px;
            font-size: 1.3em;
            border-bottom: 2px solid #667eea;
            padding-bottom: 10px;
        }
        .form-group {
            margin-bottom: 15px;
        }
        label {
            display: block;
            font-weight: 600;
            margin-bottom: 5px;
            color: #333;
            font-size: 0.9em;
        }
        input, select {
            width: 100%;
            padding: 10px;
            border: 1px solid #ddd;
            border-radius: 4px;
            font-size: 0.95em;
            font-family: inherit;
        }
        input:focus, select:focus {
            outline: none;
            border-color: #667eea;
            box-shadow: 0 0 0 2px rgba(102, 126, 234, 0.1);
        }
        .form-row { display: flex; gap: 15px; }
        .form-row .form-group { flex: 1; }
        #dash-map {
            height: 220px;
            border-radius: 6px;
            border: 1px solid #ccc;
            margin-top: 8px;
            margin-bottom: 12px;
            z-index: 1;
        }
        button {
            width: 100%;
            padding: 12px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 4px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
        }
        button:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3); }
        .btn-secondary {
            background: #6c757d;
            margin-top: 10px;
        }
        .error { background: #fee; border: 1px solid #fcc; color: #c33; padding: 12px; border-radius: 4px; margin-bottom: 15px; }
        .success { background: #efe; border: 1px solid #cfc; color: #3c3; padding: 12px; border-radius: 4px; margin-bottom: 15px; }
        .offer-list { margin-top: 20px; }
        .offer-item {
            background: white;
            padding: 15px;
            margin: 10px 0;
            border-radius: 4px;
            border-left: 3px solid #667eea;
        }
        .offer-item strong { color: #667eea; }
        .empty-state { color: #999; text-align: center; padding: 30px; font-style: italic; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div class="header-left">
                <h1>🏪 Restaurant Portal</h1>
                <div class="header-info" id="header-info">Welcome</div>
            </div>
            <button class="logout-btn" onclick="logout()">Logout</button>
        </div>

        <div class="content">
            <div>
                <div class="section">
                    <h2>📍 Location & Map Picker</h2>
                    <div id="loc-success" class="success" style="display:none;"></div>
                    <div id="loc-error" class="error" style="display:none;"></div>
                    <div id="dash-map"></div>
                    <div class="form-row">
                        <div class="form-group">
                            <label for="dash-lat">Latitude</label>
                            <input type="number" id="dash-lat" step="any" min="-90" max="90">
                        </div>
                        <div class="form-group">
                            <label for="dash-lng">Longitude</label>
                            <input type="number" id="dash-lng" step="any" min="-180" max="180">
                        </div>
                    </div>
                    <button type="button" onclick="saveRestaurantLocation()">Save Location</button>
                </div>

                <div class="section">
                    <h2>Post New Food Offer</h2>
                    <div id="offer-error" class="error" style="display:none;"></div>
                    <div id="offer-success" class="success" style="display:none;"></div>
                    <form id="offer-form">
                        <div class="form-group">
                            <label for="food-name">Food Item Name *</label>
                            <input type="text" id="food-name" placeholder="e.g., Tomatoes, Rice, Paneer Butter Masala, Bread" required>
                            <div style="margin-top: 8px; font-size: 0.9em; color: #555;">
                                🤖 Detected Category: <span id="detected-category-badge" style="font-weight: 700; background: #e0e7ff; color: #3730a3; padding: 3px 10px; border-radius: 12px;">Type food name...</span>
                            </div>
                        </div>

                        <div class="form-group">
                            <label for="quantity">Quantity (kg) *</label>
                            <input type="number" id="quantity" placeholder="e.g. 50, 50.5, 100" step="any" min="0.01" required>
                            <small style="color: #666;">Enter offered food quantity in kg (e.g. 50, 50.5, 100)</small>
                        </div>

                        <div class="form-group">
                            <label>Expiry Specification *</label>
                            <div style="display: flex; gap: 15px; margin-bottom: 8px;">
                                <label style="font-weight: normal; font-size: 0.9em; cursor: pointer;">
                                    <input type="radio" name="expiry-mode-radio" value="hours" checked onclick="toggleExpiryInputMode('hours')"> Hours Duration
                                </label>
                                <label style="font-weight: normal; font-size: 0.9em; cursor: pointer;">
                                    <input type="radio" name="expiry-mode-radio" value="datetime" onclick="toggleExpiryInputMode('datetime')"> Date & Time Picker
                                </label>
                            </div>
                            <div id="expiry-hours-group">
                                <input type="number" id="expiry" placeholder="e.g. 6 (hours until expiry)" step="any" min="0.01" value="6" required>
                            </div>
                            <div id="expiry-datetime-group" style="display:none;">
                                <input type="datetime-local" id="expiry-datetime" onchange="syncDatetimeToHours()">
                                <small style="color:#666;">Calculated Shelf Life: <span id="calc-expiry-badge" style="font-weight:700; color:#667eea;">6.0 hours</span></small>
                            </div>
                        </div>

                        <div class="form-group">
                            <label for="deadline">Pickup / Matching Deadline (hours) *</label>
                            <input type="number" id="deadline" placeholder="e.g. 3.0" value="3.0" step="any" min="0.01" required>
                        </div>

                        <button type="submit">Post Offer</button>
                    </form>
                </div>
            </div>

            <div>
                <div class="section">
                    <h2>Your Food Offers</h2>
                    <div id="offers-list" class="offer-list">
                        <div class="empty-state">No offers created yet</div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        const API_URL = window.location.origin;
        let dashMap, dashMarker, classifyTimeout;

        // Role-based authentication check
        if (sessionStorage.getItem('role') !== 'restaurant') {
            window.location.href = '/restaurant/login';
        }

        function toggleExpiryInputMode(mode) {
            if (mode === 'hours') {
                document.getElementById('expiry-hours-group').style.display = 'block';
                document.getElementById('expiry-datetime-group').style.display = 'none';
                document.getElementById('expiry').required = true;
            } else {
                document.getElementById('expiry-hours-group').style.display = 'none';
                document.getElementById('expiry-datetime-group').style.display = 'block';
                document.getElementById('expiry').required = false;

                if (!document.getElementById('expiry-datetime').value) {
                    const defaultDate = new Date(Date.now() + 6 * 3600 * 1000);
                    const iso = new Date(defaultDate.getTime() - defaultDate.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
                    document.getElementById('expiry-datetime').value = iso;
                    syncDatetimeToHours();
                }
            }
        }

        function syncDatetimeToHours() {
            const val = document.getElementById('expiry-datetime').value;
            if (!val) return;
            const selected = new Date(val);
            const now = new Date();
            const diffHours = (selected - now) / (1000 * 3600);
            const exactHours = Math.max(0.1, parseFloat(diffHours.toFixed(2)));
            document.getElementById('expiry').value = exactHours;
            document.getElementById('calc-expiry-badge').textContent = `${exactHours} hours`;
        }
        
        document.getElementById('food-name').addEventListener('input', function(e) {
            const name = e.target.value.trim();
            if (!name) {
                document.getElementById('detected-category-badge').textContent = "Type food name...";
                return;
            }
            clearTimeout(classifyTimeout);
            classifyTimeout = setTimeout(async () => {
                try {
                    const r = await fetch(`${API_URL}/classify`, {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ food_name: name })
                    });
                    if (r.ok) {
                        const res = await r.json();
                        document.getElementById('detected-category-badge').textContent = res.food_category.toUpperCase();
                    }
                } catch (err) {
                    console.error('Error classifying food:', err);
                }
            }, 300);
        });

        function getRestaurantInfo() {
            const name = sessionStorage.getItem('restaurant_name') || 'Restaurant';
            const id = sessionStorage.getItem('restaurant_id');
            const lat = sessionStorage.getItem('restaurant_lat') || '12.9716';
            const lng = sessionStorage.getItem('restaurant_lng') || '77.5946';
            return { id, name, lat: parseFloat(lat), lng: parseFloat(lng) };
        }

        function updateHeader() {
            const info = getRestaurantInfo();
            document.getElementById('header-info').textContent = `Restaurant: ${info.name} (Location: ${info.lat.toFixed(4)}, ${info.lng.toFixed(4)})`;
        }

        function initDashMap() {
            const info = getRestaurantInfo();
            document.getElementById('dash-lat').value = info.lat.toFixed(4);
            document.getElementById('dash-lng').value = info.lng.toFixed(4);

            dashMap = L.map('dash-map').setView([info.lat, info.lng], 13);
            L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
                maxZoom: 19,
                attribution: '© OpenStreetMap'
            }).addTo(dashMap);

            dashMarker = L.marker([info.lat, info.lng], { draggable: true }).addTo(dashMap);

            dashMarker.on('dragend', function() {
                const pos = dashMarker.getLatLng();
                document.getElementById('dash-lat').value = pos.lat.toFixed(4);
                document.getElementById('dash-lng').value = pos.lng.toFixed(4);
            });

            dashMap.on('click', function(e) {
                dashMarker.setLatLng(e.latlng);
                document.getElementById('dash-lat').value = e.latlng.lat.toFixed(4);
                document.getElementById('dash-lng').value = e.latlng.lng.toFixed(4);
            });

            document.getElementById('dash-lat').addEventListener('input', syncDashMap);
            document.getElementById('dash-lng').addEventListener('input', syncDashMap);
        }

        function syncDashMap() {
            const lat = parseFloat(document.getElementById('dash-lat').value);
            const lng = parseFloat(document.getElementById('dash-lng').value);
            if (!isNaN(lat) && !isNaN(lng)) {
                dashMarker.setLatLng([lat, lng]);
                dashMap.panTo([lat, lng]);
            }
        }

        async function saveRestaurantLocation() {
            const info = getRestaurantInfo();
            const lat = parseFloat(document.getElementById('dash-lat').value);
            const lng = parseFloat(document.getElementById('dash-lng').value);

            if (isNaN(lat) || isNaN(lng)) {
                showError('loc-error', 'Invalid coordinates');
                return;
            }

            if (!info.id) {
                sessionStorage.setItem('restaurant_lat', lat);
                sessionStorage.setItem('restaurant_lng', lng);
                showSuccess('loc-success', 'Location updated in local session');
                updateHeader();
                return;
            }

            try {
                const r = await fetch(`${API_URL}/restaurants/${info.id}/location`, {
                    method: 'PUT',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ latitude: lat, longitude: lng })
                });

                if (r.ok) {
                    const updated = await r.json();
                    sessionStorage.setItem('restaurant_lat', updated.latitude);
                    sessionStorage.setItem('restaurant_lng', updated.longitude);
                    showSuccess('loc-success', 'Location updated successfully!');
                    updateHeader();
                } else {
                    const err = await r.json();
                    showError('loc-error', err.detail || 'Failed to update location');
                }
            } catch (e) {
                showError('loc-error', e.message);
            }
        }

        function loadOffers() {
            fetch(`${API_URL}/offers`)
                .then(r => r.json())
                .then(offers => {
                    const list = document.getElementById('offers-list');
                    if (offers.length === 0) {
                        list.innerHTML = '<div class="empty-state">No offers created yet</div>';
                    } else {
                        list.innerHTML = offers.map(o => `
                            <div class="offer-item" id="offer-card-${o.id}">
                                <div style="display:flex; justify-content:space-between; align-items:start;">
                                    <div>
                                        <strong>${o.food_name || o.food_type}</strong>
                                        <span style="font-size:0.8em; background:#667eea22; color:#667eea; padding:2px 8px; border-radius:10px; margin-left:6px; font-weight:600;">${(o.food_category || o.food_type).toUpperCase()}</span>
                                    </div>
                                    <button style="width:auto; padding:6px 12px; font-size:0.85em; margin:0;" onclick="triggerMatchOffer(${o.id})">⚡ Run AI Match</button>
                                </div>
                                <div style="margin: 8px 0; font-size:0.9em; color:#444;">
                                    Offered: <strong>${o.quantity} kg</strong> • Expires: <strong>${o.expiry_hours}h</strong> • Deadline: <strong>${o.deadline_hours || 3.0}h</strong>
                                </div>
                                <div id="match-status-${o.id}" style="margin-top:8px;"></div>
                                <small style="color:#888;">ID: ${o.id} | Location: (${o.restaurant_location[0]}, ${o.restaurant_location[1]}) | Posted: ${new Date(o.created_at).toLocaleString()}</small>
                            </div>
                        `).join('');
                    }
                })
                .catch(e => console.error('Error loading offers:', e));
        }

        async function triggerMatchOffer(offerId) {
            const statusDiv = document.getElementById(`match-status-${offerId}`);
            if (statusDiv) statusDiv.innerHTML = '<div style="color:#667eea; font-size:0.85em;">Evaluating AI matching & negotiation...</div>';
            try {
                const res = await fetch(`${API_URL}/offers/${offerId}/match`, { method: 'POST' });
                if (res.ok) {
                    const data = await res.json();
                    if (data.matched) {
                        const method = data.decision_method === 'ai' ? '🤖 AI Decision' : '⚖️ Fallback';
                        const score = data.match_score !== null ? (data.match_score * 100).toFixed(1) : (data.confidence_score * 100).toFixed(1);
                        statusDiv.innerHTML = `
                            <div style="background:#f0fff4; border:1px solid #9ae6b4; padding:10px; border-radius:6px; font-size:0.88em; color:#22543d;">
                                <div><strong>✅ Matched with NGO:</strong> ${data.ngo_name} (ID: ${data.ngo_id})</div>
                                <div><strong>Allocated Quantity:</strong> ${data.quantity_matched} kg • <strong>Distance:</strong> ${data.distance_km ? data.distance_km.toFixed(2) + ' km' : 'N/A'}</div>
                                <div><strong>Score / Confidence:</strong> ${score}% (${method}) • <strong>Rounds:</strong> ${data.negotiation_rounds || 1}</div>
                                <div><strong>Status:</strong> ${data.reason}</div>
                                ${data.explanation ? `<div style="font-size:0.82em; color:#276749; margin-top:4px;">${data.explanation}</div>` : ''}
                            </div>
                        `;
                    } else {
                        statusDiv.innerHTML = `
                            <div style="background:#fffaf0; border:1px solid #feebc8; padding:8px; border-radius:6px; font-size:0.85em; color:#744210;">
                                <strong>⚠️ No Feasible NGO:</strong> ${data.reason}
                            </div>
                        `;
                    }
                }
            } catch (err) {
                if (statusDiv) statusDiv.innerHTML = `<div style="color:#c53030; font-size:0.85em;">Match error: ${err.message}</div>`;
            }
        }

        function showError(id, msg) {
            const el = document.getElementById(id);
            el.textContent = msg;
            el.style.display = 'block';
            setTimeout(() => el.style.display = 'none', 4000);
        }

        function showSuccess(id, msg) {
            const el = document.getElementById(id);
            el.textContent = msg;
            el.style.display = 'block';
            setTimeout(() => el.style.display = 'none', 4000);
        }

        function logout() {
            sessionStorage.clear();
            window.location.href = '/';
        }

        document.getElementById('offer-form').addEventListener('submit', async (e) => {
            e.preventDefault();
            const info = getRestaurantInfo();
            const lat = parseFloat(document.getElementById('dash-lat').value) || info.lat;
            const lng = parseFloat(document.getElementById('dash-lng').value) || info.lng;
            const foodName = document.getElementById('food-name').value.trim();
            const quantity = parseFloat(document.getElementById('quantity').value);
            const expiry = parseFloat(document.getElementById('expiry').value);
            const deadline = parseFloat(document.getElementById('deadline').value) || 3.0;

            if (isNaN(quantity) || quantity <= 0) {
                showError('offer-error', 'Quantity must be a positive number greater than 0');
                return;
            }

            if (isNaN(expiry) || expiry <= 0) {
                showError('offer-error', 'Expiry must be a positive duration greater than 0 hours');
                return;
            }

            if (isNaN(deadline) || deadline <= 0) {
                showError('offer-error', 'Deadline must be a positive duration greater than 0 hours');
                return;
            }

            const data = {
                food_name: foodName,
                quantity: quantity,
                expiry_hours: expiry,
                restaurant_location: [lat, lng],
                deadline_hours: deadline
            };

            try {
                const r = await fetch(`${API_URL}/offers`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(data)
                });
                if (r.ok) {
                    const result = await r.json();
                    showSuccess('offer-success', `Offer posted! ID: ${result.id}`);
                    document.getElementById('offer-form').reset();
                    document.getElementById('detected-category-badge').textContent = "Type food name...";
                    loadOffers();
                } else {
                    const err = await r.json();
                    showError('offer-error', err.detail || 'Error posting offer');
                }
            } catch (e) {
                showError('offer-error', e.message);
            }
        });

        updateHeader();
        initDashMap();
        loadOffers();
    </script>
</body>
</html>
"""

# ============================================================================
# NGO LOGIN & DASHBOARD
# ============================================================================

# ============================================================================
# NGO LOGIN & REGISTRATION
# ============================================================================

NGO_LOGIN_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>NGO Login - Food Redistribution</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 20px;
        }
        .container {
            background: white;
            border-radius: 16px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            max-width: 500px;
            width: 100%;
            overflow: hidden;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px;
            text-align: center;
        }
        .header h1 { font-size: 2em; margin-bottom: 10px; }
        .content { padding: 40px; }
        .form-group { margin-bottom: 20px; }
        label { display: block; font-weight: 600; margin-bottom: 8px; color: #333; }
        input, select {
            width: 100%;
            padding: 12px;
            border: 1px solid #ddd;
            border-radius: 6px;
            font-size: 1em;
            font-family: inherit;
        }
        input:focus, select:focus {
            outline: none;
            border-color: #667eea;
            box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
        }
        .submit-btn {
            width: 100%;
            padding: 14px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 6px;
            font-weight: 600;
            cursor: pointer;
            font-size: 1em;
            transition: all 0.3s ease;
        }
        .submit-btn:hover { transform: translateY(-2px); box-shadow: 0 5px 15px rgba(102, 126, 234, 0.3); }
        .back-link { text-align: center; margin-top: 20px; }
        .back-link a { color: #667eea; text-decoration: none; font-weight: 600; }
        .back-link a:hover { text-decoration: underline; }
        .info {
            background: #f0f4ff;
            padding: 15px;
            border-radius: 6px;
            margin-bottom: 20px;
            color: #333;
            font-size: 0.9em;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🏢 NGO Login</h1>
            <p>Receive Food Donations</p>
        </div>

        <div class="content">
            <div class="info">
                🔑 Enter your registered email and password to log in.
            </div>

            <form id="login-form">
                <div class="form-group">
                    <label for="ngo-email">Email / Username *</label>
                    <input type="email" id="ngo-email" placeholder="e.g., info@foodbank.org" required>
                </div>

                <div class="form-group">
                    <label for="ngo-password">Password *</label>
                    <input type="password" id="ngo-password" placeholder="Enter password" required>
                </div>

                <button type="submit" class="submit-btn">Login to NGO Portal</button>
            </form>

            <div class="back-link">
                <p style="margin-bottom: 10px;">Don't have an account? <a href="/ngo/register">Register NGO</a></p>
                <a href="/">← Back to Role Selection</a>
            </div>
        </div>
    </div>

    <script>
        document.getElementById('login-form').addEventListener('submit', async (e) => {
            e.preventDefault();
            const email = document.getElementById('ngo-email').value;
            const password = document.getElementById('ngo-password').value;
            
            try {
                const res = await fetch('/auth/ngo/login', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ email, password })
                });

                if (res.ok) {
                    const data = await res.json();
                    sessionStorage.setItem('role', 'ngo');
                    sessionStorage.setItem('ngo_id', data.user_id);
                    sessionStorage.setItem('ngo_name', data.name);
                    window.location.href = '/ngo';
                } else {
                    const err = await res.json();
                    alert('Login failed: ' + (err.detail || 'Invalid credentials'));
                }
            } catch (e) {
                alert('Error: ' + e.message);
            }
        });
    </script>
</body>
</html>
"""

NGO_REGISTER_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>NGO Registration - Food Redistribution</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 20px;
        }
        .container {
            background: white;
            border-radius: 16px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            max-width: 600px;
            width: 100%;
            overflow: hidden;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px;
            text-align: center;
        }
        .header h1 { font-size: 2em; margin-bottom: 10px; }
        .content { padding: 40px; }
        .form-group { margin-bottom: 20px; }
        label { display: block; font-weight: 600; margin-bottom: 8px; color: #333; }
        input, select {
            width: 100%;
            padding: 12px;
            border: 1px solid #ddd;
            border-radius: 6px;
            font-size: 1em;
            font-family: inherit;
        }
        input:focus, select:focus {
            outline: none;
            border-color: #667eea;
            box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
        }
        .form-row { display: flex; gap: 15px; }
        .form-row .form-group { flex: 1; }
        .submit-btn {
            width: 100%;
            padding: 14px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 6px;
            font-weight: 600;
            cursor: pointer;
            font-size: 1em;
            transition: all 0.3s ease;
        }
        .submit-btn:hover { transform: translateY(-2px); box-shadow: 0 5px 15px rgba(102, 126, 234, 0.3); }
        .back-link { text-align: center; margin-top: 20px; }
        .back-link a { color: #667eea; text-decoration: none; font-weight: 600; }
        .back-link a:hover { text-decoration: underline; }
        .info {
            background: #f0f4ff;
            padding: 15px;
            border-radius: 6px;
            margin-bottom: 20px;
            color: #333;
            font-size: 0.9em;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🏢 NGO Registration</h1>
            <p>Register Your NGO Account</p>
        </div>

        <div class="content">
            <div class="info">
                📝 Register your NGO profile to receive food donation matches.
            </div>

            <form id="register-form">
                <div class="form-group">
                    <label for="ngo-name">NGO Name *</label>
                    <input type="text" id="ngo-name" placeholder="e.g., Community Food Bank" required>
                </div>

                <div class="form-group">
                    <label for="ngo-email">Email Address *</label>
                    <input type="email" id="ngo-email" placeholder="e.g., info@foodbank.org" required>
                </div>

                <div class="form-group">
                    <label for="ngo-password">Password *</label>
                    <input type="password" id="ngo-password" placeholder="Min 4 characters" minlength="4" required>
                </div>

                <div class="form-group">
                    <label for="ngo-phone">Contact Phone</label>
                    <input type="tel" id="ngo-phone" placeholder="e.g., +1234567890">
                </div>

                <div class="form-row">
                    <div class="form-group">
                        <label for="ngo-lat">Latitude *</label>
                        <input type="number" id="ngo-lat" placeholder="12.97" step="any" min="-90" max="90" value="12.97" required>
                    </div>

                    <div class="form-group">
                        <label for="ngo-lng">Longitude *</label>
                        <input type="number" id="ngo-lng" placeholder="77.58" step="any" min="-180" max="180" value="77.58" required>
                    </div>
                </div>

                <div class="form-row">
                    <div class="form-group">
                        <label for="ngo-capacity">Max Capacity (kg) *</label>
                        <input type="number" id="ngo-capacity" placeholder="e.g., 100, 150.5" step="any" min="0.01" value="100" required>
                    </div>

                    <div class="form-group">
                        <label for="ngo-distance">Max Distance Radius (km)</label>
                        <input type="number" id="ngo-distance" placeholder="e.g., 15" step="any" min="0.1" value="15">
                    </div>
                </div>

                <div class="form-group">
                    <label for="ngo-food-types">Requested Food Types (comma-separated)</label>
                    <input type="text" id="ngo-food-types" placeholder="e.g., vegetables,dairy,cooked_meals" value="vegetables,cooked_meals">
                </div>

                <button type="submit" class="submit-btn">Create NGO Account</button>
            </form>

            <div class="back-link">
                <p style="margin-bottom: 10px;">Already have an account? <a href="/ngo/login">Login here</a></p>
                <a href="/">← Back to Role Selection</a>
            </div>
        </div>
    </div>

    <script>
        document.getElementById('register-form').addEventListener('submit', async (e) => {
            e.preventDefault();
            const name = document.getElementById('ngo-name').value;
            const email = document.getElementById('ngo-email').value;
            const password = document.getElementById('ngo-password').value;
            const phone = document.getElementById('ngo-phone').value;
            const lat = document.getElementById('ngo-lat').value;
            const lng = document.getElementById('ngo-lng').value;
            const capacity = document.getElementById('ngo-capacity').value;
            const distance = document.getElementById('ngo-distance').value;
            const foodTypes = document.getElementById('ngo-food-types').value;

            try {
                const res = await fetch('/auth/ngo/register', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        name,
                        email,
                        password,
                        phone: phone || null,
                        latitude: parseFloat(lat),
                        longitude: parseFloat(lng),
                        max_capacity: parseFloat(capacity),
                        max_distance_km: parseFloat(distance) || 15.0,
                        requested_food_types: foodTypes || ""
                    })
                });

                if (res.ok) {
                    const data = await res.json();
                    sessionStorage.setItem('role', 'ngo');
                    sessionStorage.setItem('ngo_id', data.id);
                    sessionStorage.setItem('ngo_name', data.name);
                    sessionStorage.setItem('ngo_lat', data.latitude);
                    sessionStorage.setItem('ngo_lng', data.longitude);
                    alert('Registration successful!');
                    window.location.href = '/ngo';
                } else {
                    const err = await res.json();
                    alert('Registration failed: ' + (err.detail || 'Error registering account'));
                }
            } catch (e) {
                alert('Error: ' + e.message);
            }
        });
    </script>
</body>
</html>
"""

NGO_DASHBOARD = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>NGO Portal - Food Redistribution</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 12px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.2);
            overflow: hidden;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px 40px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .header-left h1 { font-size: 2em; margin-bottom: 5px; }
        .header-info { font-size: 0.9em; opacity: 0.9; }
        .logout-btn {
            background: rgba(255,255,255,0.2);
            color: white;
            border: 1px solid white;
            padding: 8px 16px;
            border-radius: 6px;
            cursor: pointer;
            font-weight: 600;
        }
        .logout-btn:hover { background: rgba(255,255,255,0.3); }
        .content {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            padding: 40px;
        }
        @media (max-width: 900px) { .content { grid-template-columns: 1fr; } }
        .section {
            background: #f8f9fa;
            border-radius: 8px;
            padding: 25px;
            border: 1px solid #e0e0e0;
            margin-bottom: 20px;
        }
        .section h2 {
            color: #667eea;
            margin-bottom: 20px;
            font-size: 1.3em;
            border-bottom: 2px solid #667eea;
            padding-bottom: 10px;
        }
        .form-group { margin-bottom: 15px; }
        label { display: block; font-weight: 600; margin-bottom: 5px; color: #333; font-size: 0.9em; }
        input, select {
            width: 100%;
            padding: 10px;
            border: 1px solid #ddd;
            border-radius: 6px;
            font-size: 0.95em;
            font-family: inherit;
        }
        input:focus, select:focus { outline: none; border-color: #667eea; }
        button {
            width: 100%;
            padding: 12px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 6px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
            margin-top: 10px;
        }
        button:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3); }
        .btn-cancel {
            background: #e53e3e;
            padding: 6px 12px;
            font-size: 0.85em;
            width: auto;
            margin-top: 5px;
        }
        .btn-cancel:hover { background: #c53030; }
        .success { background: #efe; border: 1px solid #cfc; color: #2e7d32; padding: 12px; border-radius: 4px; margin-bottom: 15px; }
        .offer-list, .request-list { margin-top: 15px; max-height: 360px; overflow-y: auto; }
        .offer-item, .request-item {
            background: white;
            padding: 15px;
            margin: 10px 0;
            border-radius: 6px;
            border-left: 4px solid #667eea;
            box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        }
        .offer-item { cursor: pointer; transition: all 0.2s ease; }
        .offer-item:hover { box-shadow: 0 4px 8px rgba(0,0,0,0.1); }
        .offer-item strong, .request-item strong { color: #667eea; display: block; margin-bottom: 5px; }
        .empty-state { color: #999; text-align: center; padding: 25px; font-style: italic; }
        .badge {
            display: inline-block;
            padding: 3px 8px;
            border-radius: 12px;
            font-size: 0.8em;
            font-weight: 600;
            text-transform: uppercase;
        }
        .badge-critical { background: #fed7d7; color: #9b2c2c; }
        .badge-high { background: #feebc8; color: #9c4221; }
        .badge-medium { background: #e2e8f0; color: #4a5568; }
        .badge-low { background: #e6fffa; color: #234e52; }
        .badge-active { background: #c6f6d5; color: #22543d; }
        .badge-fulfilled { background: #bee3f8; color: #2b6cb0; }
        .badge-partial { background: #fefcbf; color: #744210; }
        .match-result {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 8px;
            margin-top: 15px;
        }
        .match-result h3 { margin-bottom: 10px; }
        .match-field { margin: 8px 0; padding: 8px; background: rgba(255,255,255,0.1); border-radius: 4px; }
        .no-match {
            background: #fff3cd;
            border: 1px solid #ffc107;
            color: #856404;
            padding: 15px;
            border-radius: 4px;
            margin-top: 15px;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div class="header-left">
                <h1>🏢 NGO Portal</h1>
                <div class="header-info" id="header-info">Welcome</div>
            </div>
            <button class="logout-btn" onclick="logout()">Logout</button>
        </div>

        <div class="content">
            <!-- Left Column: Demand Requests -->
            <div>
                <div class="section">
                    <h2>📋 Create Food Demand Request</h2>
                    <div id="request-msg" class="success" style="display:none;"></div>
                    <form id="create-request-form">
                        <div class="form-group">
                            <label for="req-food-name">Food Item / Category Needed</label>
                            <input type="text" id="req-food-name" placeholder="e.g. Tomatoes, Bread, Cooked Rice, Vegetables" required oninput="previewCategory(this.value)">
                            <small id="cat-preview" style="color: #667eea; display: block; margin-top: 4px;"></small>
                        </div>
                        <div class="form-group">
                            <label for="req-qty">Quantity Needed (kg)</label>
                            <input type="number" id="req-qty" step="any" min="0.1" placeholder="e.g. 30" required>
                        </div>
                        <div class="form-group">
                            <label for="req-urgency">Urgency</label>
                            <select id="req-urgency">
                                <option value="medium">Medium</option>
                                <option value="high">High</option>
                                <option value="critical">Critical</option>
                                <option value="low">Low</option>
                            </select>
                        </div>
                        <button type="submit">Submit Food Request</button>
                    </form>
                </div>

                <div class="section">
                    <h2>📦 Your Food Requests</h2>
                    <div id="requests-list" class="request-list">
                        <div class="empty-state">Loading your demand requests...</div>
                    </div>
                </div>
            </div>

            <!-- Right Column: Matching & Available Offers -->
            <div>
                <div class="section">
                    <h2>🍱 Available Food Offers</h2>
                    <div id="offers-list" class="offer-list">
                        <div class="empty-state">Loading offers...</div>
                    </div>
                </div>

                <div class="section">
                    <h2>🤝 Matching & Negotiation</h2>
                    <div id="success-msg" class="success" style="display:none;"></div>
                    <div id="match-result">
                        <p style="color: #999; text-align: center; padding: 30px;">Select an offer to run AI matching & negotiation</p>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        const API_URL = window.location.origin;
        let selectedOfferId = null;

        // Role-based authentication check
        if (sessionStorage.getItem('role') !== 'ngo') {
            window.location.href = '/ngo/login';
        }

        function getNGOInfo() {
            return {
                id: parseInt(sessionStorage.getItem('ngo_id') || '1'),
                name: sessionStorage.getItem('ngo_name') || 'NGO',
                lat: parseFloat(sessionStorage.getItem('ngo_lat') || '0'),
                lng: parseFloat(sessionStorage.getItem('ngo_lng') || '0')
            };
        }

        async function previewCategory(foodName) {
            if (!foodName || foodName.trim().length < 2) {
                document.getElementById('cat-preview').textContent = '';
                return;
            }
            try {
                const r = await fetch(`${API_URL}/classify`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ food_name: foodName })
                });
                if (r.ok) {
                    const data = await r.json();
                    document.getElementById('cat-preview').textContent = `Detected Category: ${data.food_category}`;
                }
            } catch (e) {}
        }

        async function updateHeader() {
            const ngo = getNGOInfo();
            document.getElementById('header-info').textContent = `${ngo.name} (ID: ${ngo.id}) - (${ngo.lat}, ${ngo.lng})`;
            if (ngo.id) {
                try {
                    const r = await fetch(`${API_URL}/ngos/${ngo.id}/trust`);
                    if (r.ok) {
                        const trustData = await r.json();
                        document.getElementById('header-info').innerHTML = `
                            <strong>${ngo.name}</strong> (ID: ${ngo.id}) | Location: (${ngo.lat.toFixed(4)}, ${ngo.lng.toFixed(4)})<br/>
                            🛡️ <strong>Trust Score:</strong> ${(trustData.trust_score * 100).toFixed(1)}% <span style="font-size:0.85em; opacity:0.85; background:rgba(255,255,255,0.2); padding:2px 8px; border-radius:10px;">Calculated automatically</span>
                        `;
                    }
                } catch (e) {
                    console.error('Error fetching trust score:', e);
                }
            }
        }

        document.getElementById('create-request-form').addEventListener('submit', async (e) => {
            e.preventDefault();
            const ngo = getNGOInfo();
            const foodName = document.getElementById('req-food-name').value;
            const quantity = parseFloat(document.getElementById('req-qty').value);
            const urgency = document.getElementById('req-urgency').value;

            try {
                const res = await fetch(`${API_URL}/requests`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        ngo_id: ngo.id,
                        food_name: foodName,
                        requested_quantity: quantity,
                        urgency: urgency
                    })
                });
                if (res.ok) {
                    const reqMsg = document.getElementById('request-msg');
                    reqMsg.textContent = '✅ Food request created successfully!';
                    reqMsg.style.display = 'block';
                    setTimeout(() => { reqMsg.style.display = 'none'; }, 3000);
                    document.getElementById('create-request-form').reset();
                    document.getElementById('cat-preview').textContent = '';
                    loadRequests();
                } else {
                    const err = await res.json();
                    alert('Error: ' + (err.detail || 'Could not create request'));
                }
            } catch (err) {
                alert('Request failed: ' + err.message);
            }
        });

        async function loadRequests() {
            const ngo = getNGOInfo();
            try {
                const res = await fetch(`${API_URL}/requests?ngo_id=${ngo.id}`);
                if (res.ok) {
                    const requests = await res.json();
                    const list = document.getElementById('requests-list');
                    if (requests.length === 0) {
                        list.innerHTML = '<div class="empty-state">No active demand requests</div>';
                        return;
                    }
                    list.innerHTML = requests.map(r => {
                        let statusBadge = `<span class="badge badge-active">${r.status}</span>`;
                        if (r.status === 'fulfilled') statusBadge = `<span class="badge badge-fulfilled">fulfilled</span>`;
                        if (r.status === 'partially_fulfilled') statusBadge = `<span class="badge badge-partial">partially fulfilled</span>`;

                        const cancelBtn = (r.status === 'active' || r.status === 'partially_fulfilled')
                            ? `<button class="btn-cancel" onclick="cancelRequest(${r.id})">Cancel Request</button>`
                            : '';

                        return `
                            <div class="request-item">
                                <strong>${r.food_name || r.food_category} (${r.food_category})</strong>
                                <span class="badge badge-${r.urgency}">${r.urgency} urgency</span> ${statusBadge}<br/>
                                <div style="margin: 6px 0; font-size: 0.9em;">
                                    Requested: <strong>${r.requested_quantity} kg</strong> |
                                    Fulfilled: <strong>${r.fulfilled_quantity} kg</strong> |
                                    Remaining: <strong>${r.remaining_quantity} kg</strong>
                                </div>
                                ${cancelBtn}
                            </div>
                        `;
                    }).join('');
                }
            } catch (e) {
                console.error('Error loading requests:', e);
            }
        }

        async function cancelRequest(requestId) {
            if (!confirm('Are you sure you want to cancel this food request?')) return;
            try {
                const res = await fetch(`${API_URL}/requests/${requestId}/cancel`, { method: 'POST' });
                if (res.ok) {
                    loadRequests();
                }
            } catch (e) {
                alert('Error cancelling request: ' + e.message);
            }
        }

        function loadOffers() {
            fetch(`${API_URL}/offers`)
                .then(r => r.json())
                .then(offers => {
                    const list = document.getElementById('offers-list');
                    if (offers.length === 0) {
                        list.innerHTML = '<div class="empty-state">No food offers available</div>';
                    } else {
                        list.innerHTML = offers.map(o => `
                            <div class="offer-item" onclick="selectOffer(${o.id})">
                                <strong>${o.food_name || o.food_type}</strong>
                                ${o.quantity}kg • Expires in ${o.expiry_hours}h<br/>
                                <small>ID: ${o.id} | Category: ${o.food_category || o.food_type}</small>
                            </div>
                        `).join('');
                    }
                })
                .catch(e => console.error('Error loading offers:', e));
        }

        function selectOffer(offerId) {
            selectedOfferId = offerId;
            runMatch(offerId);
        }

        function runMatch(offerId) {
            fetch(`${API_URL}/offers/${offerId}/match`, { method: 'POST' })
                .then(r => r.json())
                .then(result => {
                    const resultDiv = document.getElementById('match-result');
                    if (result.matched) {
                        const methodBadge = result.decision_method === 'ai' ? '🤖 AI Decision' : '⚖️ Fallback';
                        resultDiv.innerHTML = `
                            <div class="match-result">
                                <h3>✅ Match Score: ${((result.match_score || result.confidence_score) * 100).toFixed(1)}% (${methodBadge})</h3>
                                <div class="match-field"><strong>Selected NGO:</strong> ${result.ngo_name} (ID: ${result.ngo_id})</div>
                                <div class="match-field"><strong>Distance:</strong> ${result.distance_km.toFixed(2)} km</div>
                                <div class="match-field"><strong>Matched Quantity:</strong> ${result.quantity_matched} kg</div>
                                <div class="match-field"><strong>Negotiation Status:</strong> ${result.reason}</div>
                                ${result.explanation ? `<div class="match-field"><strong>Explanation:</strong> ${result.explanation}</div>` : ''}
                                <button onclick="acceptMatch(${result.ngo_id}, ${offerId})">Accept This Allocation</button>
                            </div>
                        `;
                    } else {
                        resultDiv.innerHTML = `
                            <div class="no-match">
                                <strong>❌ No Match Found</strong><br/>
                                Reason: ${result.reason}
                            </div>
                        `;
                    }
                })
                .catch(e => console.error('Error matching:', e));
        }

        function acceptMatch(ngoId, offerId) {
            const ngo = getNGOInfo();
            if (ngo.id == ngoId) {
                showSuccess('✅ Match accepted! Your NGO has been allocated this food offer.');
                loadRequests();
            } else {
                showSuccess('⚠️ This offer has been matched to another NGO.');
            }
        }

        function showSuccess(msg) {
            const el = document.getElementById('success-msg');
            el.textContent = msg;
            el.style.display = 'block';
            setTimeout(() => { el.style.display = 'none'; }, 4000);
        }

        function logout() {
            sessionStorage.clear();
            window.location.href = '/';
        }

        updateHeader();
        loadRequests();
        loadOffers();
        setInterval(() => {
            loadOffers();
            loadRequests();
        }, 5000);
    </script>
</body>
</html>
"""

# ============================================================================
# LOGISTICS LOGIN & DASHBOARD
# ============================================================================

LOGISTICS_LOGIN_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Logistics Login - Food Redistribution</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 20px;
        }
        .container {
            background: white;
            border-radius: 16px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            max-width: 500px;
            width: 100%;
            overflow: hidden;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px;
            text-align: center;
        }
        .header h1 { font-size: 2em; margin-bottom: 10px; }
        .content {
            padding: 40px;
        }
        .info {
            background: #f0f4ff;
            padding: 20px;
            border-radius: 6px;
            margin-bottom: 20px;
            color: #333;
            font-size: 0.95em;
            line-height: 1.6;
        }
        .submit-btn {
            width: 100%;
            padding: 14px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 6px;
            font-weight: 600;
            cursor: pointer;
            font-size: 1em;
            transition: all 0.3s ease;
        }
        .submit-btn:hover { transform: translateY(-2px); box-shadow: 0 5px 15px rgba(102, 126, 234, 0.3); }
        .back-link {
            text-align: center;
            margin-top: 20px;
        }
        .back-link a {
            color: #667eea;
            text-decoration: none;
            font-weight: 600;
        }
        .back-link a:hover { text-decoration: underline; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚚 Logistics Portal</h1>
            <p>Coordinate Deliveries</p>
        </div>

        <div class="content">
            <div class="info">
                <strong>📋 Logistics Coordinator</strong><br/>
                Monitor matched deliveries between restaurants and NGOs. Track routes and delivery status in real-time.
            </div>

            <form id="login-form">
                <button type="submit" class="submit-btn">Enter Logistics Dashboard</button>
            </form>

            <div class="back-link">
                <a href="/">← Back to Role Selection</a>
            </div>
        </div>
    </div>

    <script>
        document.getElementById('login-form').addEventListener('submit', (e) => {
            e.preventDefault();
            sessionStorage.setItem('role', 'logistics');
            window.location.href = '/logistics';
        });
    </script>
</body>
</html>
"""

LOGISTICS_DASHBOARD = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Logistics Dashboard - Food Redistribution</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 12px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.2);
            overflow: hidden;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px 40px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .header h1 { font-size: 2em; }
        .logout-btn {
            background: rgba(255,255,255,0.2);
            color: white;
            border: 1px solid white;
            padding: 8px 16px;
            border-radius: 6px;
            cursor: pointer;
            font-weight: 600;
        }
        .logout-btn:hover { background: rgba(255,255,255,0.3); }
        .content {
            padding: 40px;
        }
        .section {
            background: #f8f9fa;
            border-radius: 8px;
            padding: 25px;
            border: 1px solid #e0e0e0;
            margin-bottom: 20px;
        }
        .section h2 {
            color: #667eea;
            margin-bottom: 20px;
            font-size: 1.3em;
            border-bottom: 2px solid #667eea;
            padding-bottom: 10px;
        }
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }
        .stat-card {
            background: white;
            padding: 20px;
            border-radius: 8px;
            text-align: center;
            border: 1px solid #ddd;
        }
        .stat-number {
            font-size: 2.5em;
            font-weight: 700;
            color: #667eea;
            margin-bottom: 5px;
        }
        .stat-label {
            color: #666;
            font-size: 0.9em;
        }
        .offer-list { }
        .offer-item {
            background: white;
            padding: 15px;
            margin-bottom: 10px;
            border-radius: 4px;
            border-left: 3px solid #667eea;
        }
        .offer-item strong { color: #667eea; }
        .empty-state { color: #999; text-align: center; padding: 30px; font-style: italic; }
        .status-badge {
            display: inline-block;
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 0.85em;
            font-weight: 600;
            margin-left: 10px;
        }
        .status-matched { background: #d4edda; color: #155724; }
        .status-pending { background: #fff3cd; color: #856404; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚚 Logistics Dashboard</h1>
            <button class="logout-btn" onclick="logout()">Logout</button>
        </div>

        <div class="content">
            <div class="section">
                <h2>System Statistics</h2>
                <div class="stats-grid">
                    <div class="stat-card">
                        <div class="stat-number" id="total-offers">0</div>
                        <div class="stat-label">Total Offers</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-number" id="total-ngos">0</div>
                        <div class="stat-label">Registered NGOs</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-number" id="total-quantity">0</div>
                        <div class="stat-label">Total Quantity (kg)</div>
                    </div>
                </div>
            </div>

            <div class="section">
                <h2>All Offers</h2>
                <div id="offers-list" class="offer-list">
                    <div class="empty-state">Loading offers...</div>
                </div>
            </div>

            <div class="section">
                <h2>Registered NGOs</h2>
                <div id="ngos-list" class="offer-list">
                    <div class="empty-state">Loading NGOs...</div>
                </div>
            </div>
        </div>
    </div>

    <script>
        const API_URL = window.location.origin;

        function loadData() {
            Promise.all([
                fetch(`${API_URL}/offers`).then(r => r.json()),
                fetch(`${API_URL}/ngos`).then(r => r.json())
            ]).then(([offers, ngos]) => {
                updateStats(offers, ngos);
                displayOffers(offers);
                displayNGOs(ngos);
            }).catch(e => console.error('Error loading data:', e));
        }

        function updateStats(offers, ngos) {
            const totalQty = offers.reduce((sum, o) => sum + o.quantity, 0);
            document.getElementById('total-offers').textContent = offers.length;
            document.getElementById('total-ngos').textContent = ngos.length;
            document.getElementById('total-quantity').textContent = totalQty.toFixed(1);
        }

        function displayOffers(offers) {
            const list = document.getElementById('offers-list');
            if (offers.length === 0) {
                list.innerHTML = '<div class="empty-state">No offers</div>';
            } else {
                list.innerHTML = offers.map(o => `
                    <div class="offer-item">
                        <strong>${o.food_type}</strong>
                        <span class="status-badge status-pending">Pending Match</span><br/>
                        ${o.quantity}kg • Expires in ${o.expiry_hours}h<br/>
                        <small>ID: ${o.id} | From: (${o.restaurant_location[0]}, ${o.restaurant_location[1]})</small>
                    </div>
                `).join('');
            }
        }

        function displayNGOs(ngos) {
            const list = document.getElementById('ngos-list');
            if (ngos.length === 0) {
                list.innerHTML = '<div class="empty-state">No NGOs registered</div>';
            } else {
                list.innerHTML = ngos.map(n => `
                    <div class="offer-item">
                        <strong>${n.name}</strong> (ID: ${n.id})<br/>
                        Trust: ${(n.trust_score * 100).toFixed(0)}% • Capacity: ${n.max_capacity}kg • Distance Radius: ${n.max_distance_km}km<br/>
                        <small>Location: (${n.latitude}, ${n.longitude})</small>
                    </div>
                `).join('');
            }
        }

        function logout() {
            sessionStorage.clear();
            window.location.href = '/';
        }

        loadData();
        setInterval(loadData, 5000);
    </script>
</body>
</html>
"""
