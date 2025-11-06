"""
Simple metrics dashboard endpoint.

Provides a web UI to visualize metrics without needing Grafana.
"""

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

dashboard_router = APIRouter()


@dashboard_router.get("/dashboard", response_class=HTMLResponse)
async def dashboard():
    """
    Simple metrics dashboard.
    
    Shows:
    - Request rate
    - Latency percentiles
    - Model usage distribution
    - Error rates
    """
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Switchboard Dashboard</title>
        <style>
            body {
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
                max-width: 1200px;
                margin: 0 auto;
                padding: 20px;
                background: #f5f5f5;
            }
            h1 {
                color: #333;
            }
            .metric-card {
                background: white;
                border-radius: 8px;
                padding: 20px;
                margin: 20px 0;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }
            .metric-value {
                font-size: 32px;
                font-weight: bold;
                color: #2196F3;
            }
            .metric-label {
                color: #666;
                font-size: 14px;
                margin-top: 5px;
            }
            pre {
                background: #f0f0f0;
                padding: 15px;
                border-radius: 4px;
                overflow-x: auto;
                font-size: 12px;
            }
            .grid {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
                gap: 20px;
            }
            button {
                background: #2196F3;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 4px;
                cursor: pointer;
                font-size: 14px;
            }
            button:hover {
                background: #1976D2;
            }
        </style>
    </head>
    <body>
        <h1>🎯 Switchboard Metrics Dashboard</h1>
        
        <button onclick="refreshMetrics()">🔄 Refresh</button>
        
        <div class="grid" id="metrics-grid">
            <div class="metric-card">
                <div class="metric-value" id="total-requests">-</div>
                <div class="metric-label">Total Requests</div>
            </div>
            <div class="metric-card">
                <div class="metric-value" id="avg-latency">-</div>
                <div class="metric-label">Avg Latency (ms)</div>
            </div>
            <div class="metric-card">
                <div class="metric-value" id="error-rate">-</div>
                <div class="metric-label">Error Rate (%)</div>
            </div>
            <div class="metric-card">
                <div class="metric-value" id="uptime">-</div>
                <div class="metric-label">Uptime (hours)</div>
            </div>
        </div>
        
        <div class="metric-card">
            <h3>Model Usage</h3>
            <div id="model-usage"></div>
        </div>
        
        <div class="metric-card">
            <h3>Raw Prometheus Metrics</h3>
            <pre id="raw-metrics">Loading...</pre>
        </div>
        
        <script>
            async function refreshMetrics() {
                try {
                    // Fetch Prometheus metrics
                    const response = await fetch('/metrics');
                    const text = await response.text();
                    
                    // Display raw metrics
                    document.getElementById('raw-metrics').textContent = text;
                    
                    // Parse metrics (simple parsing)
                    const lines = text.split('\\n');
                    const metrics = {};
                    
                    lines.forEach(line => {
                        if (line.startsWith('#') || line.trim() === '') return;
                        const [key, value] = line.split(' ');
                        if (key && value) {
                            metrics[key] = parseFloat(value);
                        }
                    });
                    
                    // Calculate total requests
                    let totalRequests = 0;
                    Object.keys(metrics).forEach(key => {
                        if (key.startsWith('switchboard_requests_total')) {
                            totalRequests += metrics[key];
                        }
                    });
                    document.getElementById('total-requests').textContent = totalRequests;
                    
                    // Get uptime
                    const uptime = metrics['switchboard_system_info'] || 0;
                    document.getElementById('uptime').textContent = 
                        ((Date.now() / 1000 - uptime) / 3600).toFixed(1);
                    
                    // Calculate average latency (simplified)
                    let latencySum = 0;
                    let latencyCount = 0;
                    Object.keys(metrics).forEach(key => {
                        if (key.includes('request_latency_seconds_sum')) {
                            latencySum = metrics[key];
                        }
                        if (key.includes('request_latency_seconds_count')) {
                            latencyCount = metrics[key];
                        }
                    });
                    const avgLatency = latencyCount > 0 ? 
                        (latencySum / latencyCount * 1000).toFixed(2) : 0;
                    document.getElementById('avg-latency').textContent = avgLatency;
                    
                    // Calculate error rate
                    let errorCount = 0;
                    Object.keys(metrics).forEach(key => {
                        if (key.startsWith('switchboard_errors_total')) {
                            errorCount += metrics[key];
                        }
                    });
                    const errorRate = totalRequests > 0 ? 
                        ((errorCount / totalRequests) * 100).toFixed(2) : 0;
                    document.getElementById('error-rate').textContent = errorRate;
                    
                    // Model usage breakdown
                    const modelUsage = {};
                    Object.keys(metrics).forEach(key => {
                        if (key.startsWith('switchboard_requests_total{')) {
                            const modelMatch = key.match(/model="([^"]+)"/);
                            if (modelMatch) {
                                const model = modelMatch[1];
                                modelUsage[model] = (modelUsage[model] || 0) + metrics[key];
                            }
                        }
                    });
                    
                    let modelHtml = '<ul>';
                    Object.entries(modelUsage).forEach(([model, count]) => {
                        const percentage = totalRequests > 0 ? 
                            ((count / totalRequests) * 100).toFixed(1) : 0;
                        modelHtml += `<li><strong>${model}</strong>: ${count} requests (${percentage}%)</li>`;
                    });
                    modelHtml += '</ul>';
                    document.getElementById('model-usage').innerHTML = modelHtml;
                    
                } catch (error) {
                    console.error('Failed to fetch metrics:', error);
                    document.getElementById('raw-metrics').textContent = 
                        'Error loading metrics: ' + error.message;
                }
            }
            
            // Auto-refresh every 5 seconds
            setInterval(refreshMetrics, 5000);
            
            // Initial load
            refreshMetrics();
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)