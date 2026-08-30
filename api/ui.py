"""
Minimal browser-based demo UI for the food redistribution backend (Step 39).
Served from GET / endpoint with embedded HTML/CSS/JavaScript.
"""

HTML_CONTENT = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Food Redistribution Demo</title>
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
            padding: 40px 20px;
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
        .content {
            display: grid;
            grid-template-columns: 1fr 1fr 1fr;
            gap: 20px;
            padding: 30px;
        }
        @media (max-width: 1024px) {
            .content { grid-template-columns: 1fr; }
        }
        .section {
            background: #f8f9fa;
            border-radius: 8px;
            padding: 20px;
            border: 1px solid #e0e0e0;
        }
        .section h2 {
            color: #667eea;
            margin-bottom: 15px;
            font-size: 1.3em;
            border-bottom: 2px solid #667eea;
            padding-bottom: 10px;
        }
        .form-group {
            margin-bottom: 12px;
        }
        label {
            display: block;
            font-weight: 500;
            margin-bottom: 5px;
            color: #333;
            font-size: 0.9em;
        }
        input, select, textarea {
            width: 100%;
            padding: 10px;
            border: 1px solid #ddd;
            border-radius: 4px;
            font-size: 0.95em;
            font-family: inherit;
        }
        input:focus, select:focus, textarea:focus {
            outline: none;
            border-color: #667eea;
            box-shadow: 0 0 0 2px rgba(102, 126, 234, 0.1);
        }
        button {
            width: 100%;
            padding: 12px;
            background: #667eea;
            color: white;
            border: none;
            border-radius: 4px;
            font-weight: 600;
            cursor: pointer;
            font-size: 0.95em;
            transition: all 0.3s ease;
        }
        button:hover {
            background: #5568d3;
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
        }
        button:active {
            transform: translateY(0);
        }
        .button-secondary {
            background: #764ba2;
            margin-top: 8px;
            font-size: 0.85em;
            padding: 8px;
        }
        .button-secondary:hover {
            background: #653a8a;
        }
        .list-item {
            background: white;
            padding: 12px;
            margin: 10px 0;
            border-radius: 4px;
            border-left: 3px solid #667eea;
            font-size: 0.9em;
        }
        .list-item strong {
            color: #667eea;
        }
        .error {
            background: #fee;
            border: 1px solid #fcc;
            color: #c33;
            padding: 12px;
            border-radius: 4px;
            margin-bottom: 15px;
            font-size: 0.9em;
        }
        .success {
            background: #efe;
            border: 1px solid #cfc;
            color: #3c3;
            padding: 12px;
            border-radius: 4px;
            margin-bottom: 15px;
            font-size: 0.9em;
        }
        .results-section {
            background: white;
            padding: 30px;
            border-top: 2px solid #e0e0e0;
            margin-top: 20px;
        }
        .match-result {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 25px;
            border-radius: 8px;
            margin-top: 15px;
        }
        .match-result h3 {
            margin-bottom: 15px;
            font-size: 1.3em;
        }
        .match-field {
            margin: 10px 0;
            padding: 8px;
            background: rgba(255,255,255,0.1);
            border-radius: 4px;
        }
        .match-field strong {
            color: #ffd700;
        }
        .no-match {
            background: #fff3cd;
            border: 1px solid #ffc107;
            color: #856404;
            padding: 15px;
            border-radius: 4px;
            margin-top: 15px;
        }
        .loading {
            display: inline-block;
            width: 16px;
            height: 16px;
            border: 2px solid #f3f3f3;
            border-top: 2px solid #667eea;
            border-radius: 50%;
            animation: spin 1s linear infinite;
            margin-left: 8px;
        }
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        .workflow-steps {
            background: #f0f4ff;
            padding: 15px;
            border-radius: 4px;
            margin-bottom: 20px;
            font-size: 0.9em;
            color: #333;
        }
        .workflow-steps ol {
            margin-left: 20px;
        }
        .workflow-steps li {
            margin: 5px 0;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🍽️ Food Redistribution Demo</h1>
            <p>Create NGOs, Add Food Offers, and Watch Confidence-Ranked Matching in Action</p>
        </div>

        <div class="content">
            <!-- NGO Creation Section -->
            <div class="section">
                <h2>Step 1: Create NGO</h2>
                <div class="workflow-steps">
                    <ol>
                        <li>Fill in NGO details</li>
                        <li>Click Create NGO</li>
                        <li>See it in the list below</li>
                    </ol>
                </div>
                <div id="ngo-error" class="error" style="display:none;"></div>
                <div id="ngo-success" class="success" style="display:none;"></div>
                <form id="ngo-form">
                    <div class="form-group">
                        <label for="ngo-name">NGO Name *</label>
                        <input type="text" id="ngo-name" placeholder="e.g., Food For All" required>
                    </div>
                    <div class="form-group">
                        <label for="ngo-lat">Latitude *</label>
                        <input type="number" id="ngo-lat" placeholder="12.97" step="any" min="-90" max="90" required>
                    </div>
                    <div class="form-group">
                        <label for="ngo-lng">Longitude *</label>
                        <input type="number" id="ngo-lng" placeholder="77.58" step="any" min="-180" max="180" required>
                    </div>
                    <div class="form-group">
                        <label for="ngo-trust">Trust Score (0-1)</label>
                        <input type="number" id="ngo-trust" placeholder="0.8" step="any" min="0" max="1" value="0.5">
                    </div>
                    <div class="form-group">
                        <label for="ngo-distance">Max Distance (km)</label>
                        <input type="number" id="ngo-distance" placeholder="15" step="any" min="0" value="15">
                    </div>
                    <div class="form-group">
                        <label for="ngo-capacity">Max Capacity (kg)</label>
                        <input type="number" id="ngo-capacity" placeholder="100" step="any" min="0" value="100">
                    </div>
                    <div class="form-group">
                        <label for="ngo-types">Food Types</label>
                        <input type="text" id="ngo-types" placeholder="vegetables,dairy,cooked_meals">
                    </div>
                    <button type="submit">Create NGO</button>
                </form>
                <h3 style="margin-top: 20px; color: #333; font-size: 1em;">Registered NGOs:</h3>
                <div id="ngo-list"></div>
            </div>

            <!-- Offer Creation Section -->
            <div class="section">
                <h2>Step 2: Create Offer</h2>
                <div class="workflow-steps">
                    <ol>
                        <li>Fill in food offer details</li>
                        <li>Click Create Offer</li>
                        <li>See it in the list below</li>
                    </ol>
                </div>
                <div id="offer-error" class="error" style="display:none;"></div>
                <div id="offer-success" class="success" style="display:none;"></div>
                <form id="offer-form">
                    <div class="form-group">
                        <label for="offer-type">Food Type *</label>
                        <select id="offer-type" required>
                            <option value="">Select food type</option>
                            <option value="vegetables">Vegetables</option>
                            <option value="dairy">Dairy</option>
                            <option value="cooked_meals">Cooked Meals</option>
                            <option value="bakery">Bakery</option>
                        </select>
                    </div>
                    <div class="form-group">
                        <label for="offer-qty">Quantity (kg) *</label>
                        <input type="number" id="offer-qty" placeholder="50" step="any" min="0.01" required>
                    </div>
                    <div class="form-group">
                        <label for="offer-expiry">Expiry (hours) *</label>
                        <input type="number" id="offer-expiry" placeholder="6" step="any" min="0.01" required>
                    </div>
                    <div class="form-group">
                        <label for="offer-lat">Restaurant Latitude *</label>
                        <input type="number" id="offer-lat" placeholder="12.97" step="any" min="-90" max="90" required>
                    </div>
                    <div class="form-group">
                        <label for="offer-lng">Restaurant Longitude *</label>
                        <input type="number" id="offer-lng" placeholder="77.58" step="any" min="-180" max="180" required>
                    </div>
                    <div class="form-group">
                        <label for="offer-deadline">Deadline (hours)</label>
                        <input type="number" id="offer-deadline" placeholder="3" step="any" min="0.01" value="3">
                    </div>
                    <button type="submit">Create Offer</button>
                </form>
                <h3 style="margin-top: 20px; color: #333; font-size: 1em;">Food Offers:</h3>
                <div id="offer-list"></div>
            </div>

            <!-- Matching Section -->
            <div class="section">
                <h2>Step 3: Match Offer</h2>
                <div class="workflow-steps">
                    <ol>
                        <li>Select an offer above</li>
                        <li>Click Match Offer</li>
                        <li>See result below</li>
                    </ol>
                </div>
                <div id="match-error" class="error" style="display:none;"></div>
                <form id="match-form">
                    <div class="form-group">
                        <label for="match-offer-id">Select Offer *</label>
                        <select id="match-offer-id" required>
                            <option value="">-- No offers created yet --</option>
                        </select>
                    </div>
                    <button type="submit">Match Offer to NGO</button>
                </form>
            </div>
        </div>

        <!-- Results Section -->
        <div class="results-section">
            <h2 style="color: #667eea; margin-bottom: 20px;">🎯 Matching Results</h2>
            <div id="match-results" style="display:none;">
                <div id="match-content"></div>
            </div>
            <div id="no-results" style="text-align: center; color: #999; padding: 40px;">
                <p>No matching results yet. Create NGOs and offers, then click "Match Offer to NGO".</p>
            </div>
        </div>
    </div>

    <script>
        const API_BASE = window.location.origin;

        // Load NGOs on page load
        function loadNGOs() {
            fetch(API_BASE + '/ngos')
                .then(r => r.json())
                .then(ngos => {
                    const list = document.getElementById('ngo-list');
                    const select = document.getElementById('match-offer-id');
                    list.innerHTML = ngos.length ? ngos.map(n => `
                        <div class="list-item">
                            <strong>${n.name}</strong><br>
                            Location: (${n.latitude}, ${n.longitude})<br>
                            Trust: ${n.trust_score} | Distance: ${n.max_distance_km}km | Capacity: ${n.max_capacity}kg
                        </div>
                    `).join('') : '<p style="color:#999;">No NGOs created yet</p>';
                });
        }

        // Load offers and update match select
        function loadOffers() {
            fetch(API_BASE + '/offers')
                .then(r => {
                    if (!r.ok) throw new Error('Could not load offers');
                    return r.json();
                })
                .then(offers => {
                    if (Array.isArray(offers)) {
                        const list = document.getElementById('offer-list');
                        const select = document.getElementById('match-offer-id');
                        
                        list.innerHTML = offers.length ? offers.map(o => `
                            <div class="list-item">
                                <strong>${o.food_type}</strong> - ${o.quantity}kg<br>
                                Location: (${o.restaurant_location[0]}, ${o.restaurant_location[1]})<br>
                                Expiry: ${o.expiry_hours}h
                            </div>
                        `).join('') : '<p style="color:#999;">No offers created yet</p>';
                        
                        select.innerHTML = '<option value="">-- Select offer --</option>' + offers.map(o => 
                            `<option value="${o.id}">${o.id}: ${o.food_type} (${o.quantity}kg)</option>`
                        ).join('');
                    }
                })
                .catch(e => console.log('Note: GET /offers not yet implemented'));
        }

        // Create NGO
        document.getElementById('ngo-form').addEventListener('submit', async (e) => {
            e.preventDefault();
            const data = {
                name: document.getElementById('ngo-name').value,
                latitude: parseFloat(document.getElementById('ngo-lat').value),
                longitude: parseFloat(document.getElementById('ngo-lng').value),
                trust_score: parseFloat(document.getElementById('ngo-trust').value),
                max_distance_km: parseFloat(document.getElementById('ngo-distance').value),
                max_capacity: parseFloat(document.getElementById('ngo-capacity').value),
                requested_food_types: document.getElementById('ngo-types').value,
            };

            try {
                const r = await fetch(API_BASE + '/ngos', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(data),
                });
                if (r.ok) {
                    showSuccess('ngo-success', `NGO "${data.name}" created!`);
                    document.getElementById('ngo-form').reset();
                    loadNGOs();
                    document.getElementById('ngo-trust').value = '0.5';
                    document.getElementById('ngo-distance').value = '15';
                    document.getElementById('ngo-capacity').value = '100';
                } else {
                    const err = await r.json();
                    showError('ngo-error', err.detail || 'Error creating NGO');
                }
            } catch (e) {
                showError('ngo-error', e.message);
            }
        });

        // Create Offer
        document.getElementById('offer-form').addEventListener('submit', async (e) => {
            e.preventDefault();
            const data = {
                food_type: document.getElementById('offer-type').value,
                quantity: parseFloat(document.getElementById('offer-qty').value),
                expiry_hours: parseFloat(document.getElementById('offer-expiry').value),
                restaurant_location: [
                    parseFloat(document.getElementById('offer-lat').value),
                    parseFloat(document.getElementById('offer-lng').value),
                ],
                deadline_hours: parseFloat(document.getElementById('offer-deadline').value),
            };

            try {
                const r = await fetch(API_BASE + '/offers', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(data),
                });
                if (r.ok) {
                    const offer = await r.json();
                    showSuccess('offer-success', `Offer created: ${data.food_type} (${data.quantity}kg, ID: ${offer.id})`);
                    document.getElementById('offer-form').reset();
                    document.getElementById('offer-deadline').value = '3';
                    loadOffers();
                } else {
                    const err = await r.json();
                    showError('offer-error', err.detail || 'Error creating offer');
                }
            } catch (e) {
                showError('offer-error', e.message);
            }
        });

        // Match offer
        document.getElementById('match-form').addEventListener('submit', async (e) => {
            e.preventDefault();
            const offerId = document.getElementById('match-offer-id').value;
            if (!offerId) {
                showError('match-error', 'Please select an offer');
                return;
            }

            try {
                const r = await fetch(API_BASE + `/offers/${offerId}/match`, { method: 'POST' });
                if (r.ok) {
                    const result = await r.json();
                    displayMatchResult(result);
                } else {
                    showError('match-error', 'Error matching offer');
                }
            } catch (e) {
                showError('match-error', e.message);
            }
        });

        function displayMatchResult(result) {
            const content = document.getElementById('match-content');
            document.getElementById('no-results').style.display = 'none';
            document.getElementById('match-results').style.display = 'block';

            if (result.matched) {
                content.innerHTML = `
                    <div class="match-result">
                        <h3>✅ Match Found!</h3>
                        <div class="match-field"><strong>NGO:</strong> ${result.ngo_name} (ID: ${result.ngo_id})</div>
                        <div class="match-field"><strong>Confidence Score:</strong> ${(result.confidence_score * 100).toFixed(1)}%</div>
                        <div class="match-field"><strong>Distance:</strong> ${result.distance_km.toFixed(2)} km</div>
                        <div class="match-field"><strong>Quantity Matched:</strong> ${result.quantity_matched} kg</div>
                        <div class="match-field"><strong>Status:</strong> ${result.reason}</div>
                    </div>
                `;
            } else {
                content.innerHTML = `
                    <div class="no-match">
                        <strong>❌ No Match Found</strong><br>
                        Reason: ${result.reason}
                    </div>
                `;
            }
        }

        function showError(id, msg) {
            const el = document.getElementById(id);
            el.textContent = msg;
            el.style.display = 'block';
            setTimeout(() => { el.style.display = 'none'; }, 5000);
        }

        function showSuccess(id, msg) {
            const el = document.getElementById(id);
            el.textContent = msg;
            el.style.display = 'block';
            setTimeout(() => { el.style.display = 'none'; }, 3000);
        }

        // Initial load
        loadNGOs();
        loadOffers();
        
        // Refresh every 5 seconds
        setInterval(() => { loadNGOs(); loadOffers(); }, 5000);
    </script>
</body>
</html>
"""
