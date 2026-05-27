/**
 * AI Drone Vision System - Frontend Controller
 * Handles UI interactions, telemetry updates, and video feed management.
 */

class DroneVisionController {
    constructor() {
        // DOM Elements
        this.videoFeed = document.getElementById('video-feed');
        this.videoPlaceholder = document.getElementById('video-placeholder');
        this.startBtn = document.getElementById('start-btn');
        this.stopBtn = document.getElementById('stop-btn');
        this.snapshotBtn = document.getElementById('snapshot-btn');
        this.resetBatteryBtn = document.getElementById('reset-battery-btn');
        this.statusDot = document.getElementById('status-dot');
        this.systemStatusText = document.getElementById('system-status-text');
        this.recIndicator = document.getElementById('rec-indicator');
        
        // State
        this.cameraActive = false;
        this.telemetryInterval = null;
        this.radarAngle = 0;
        this.detectionLog = [];
        
        // Initialize
        this.init();
    }
    
    init() {
        // Bind event listeners
        this.startBtn.addEventListener('click', () => this.startCamera());
        this.stopBtn.addEventListener('click', () => this.stopCamera());
        this.snapshotBtn.addEventListener('click', () => this.captureSnapshot());
        this.resetBatteryBtn.addEventListener('click', () => this.resetBattery());
        
        // Start clock
        this.updateClock();
        setInterval(() => this.updateClock(), 1000);
        
        // Start telemetry polling
        this.startTelemetryPolling();
        
        // Initialize radar
        this.initRadar();
        
        // Add initial log entry
        this.addLogEntry('System initialized');
    }
    
    updateClock() {
        const now = new Date();
        const timeStr = now.toLocaleTimeString('en-US', { hour12: false });
        const dateStr = now.toLocaleDateString('en-US', { 
            year: 'numeric', 
            month: '2-digit', 
            day: '2-digit' 
        });
        
        document.getElementById('current-time').textContent = timeStr;
        document.getElementById('current-date').textContent = dateStr;
    }
    
    async startCamera() {
        try {
            this.startBtn.disabled = true;
            this.systemStatusText.textContent = 'CONNECTING...';
            
            const response = await fetch('/api/start_camera', { method: 'POST' });
            const data = await response.json();
            
            if (data.status === 'success') {
                this.cameraActive = true;
                
                // Show video feed
                this.videoFeed.src = '/video_feed';
                this.videoFeed.classList.remove('hidden');
                this.videoPlaceholder.classList.add('hidden');
                
                // Update UI state
                this.stopBtn.disabled = false;
                this.snapshotBtn.disabled = false;
                this.statusDot.classList.add('active');
                this.statusDot.classList.remove('offline');
                this.systemStatusText.textContent = 'SURVEILLANCE ACTIVE';
                this.recIndicator.textContent = '⬤ REC';
                this.recIndicator.classList.add('active');
                document.getElementById('drone-status').textContent = 'STATUS: SURVEILLANCE MODE';
                
                this.addLogEntry('Camera feed started');
            }
        } catch (error) {
            console.error('Failed to start camera:', error);
            this.startBtn.disabled = false;
            this.systemStatusText.textContent = 'CONNECTION FAILED';
            this.addLogEntry('ERROR: Camera start failed');
        }
    }
    
    async stopCamera() {
        try {
            this.stopBtn.disabled = true;
            
            const response = await fetch('/api/stop_camera', { method: 'POST' });
            const data = await response.json();
            
            if (data.status === 'success') {
                this.cameraActive = false;
                
                // Hide video feed
                this.videoFeed.src = '';
                this.videoFeed.classList.add('hidden');
                this.videoPlaceholder.classList.remove('hidden');
                
                // Update UI state
                this.startBtn.disabled = false;
                this.snapshotBtn.disabled = true;
                this.statusDot.classList.remove('active');
                this.systemStatusText.textContent = 'STANDBY';
                this.recIndicator.textContent = '⬤ STANDBY';
                this.recIndicator.classList.remove('active');
                document.getElementById('drone-status').textContent = 'STATUS: STANDBY';
                
                this.addLogEntry('Camera feed stopped');
            }
        } catch (error) {
            console.error('Failed to stop camera:', error);
            this.stopBtn.disabled = false;
            this.addLogEntry('ERROR: Camera stop failed');
        }
    }
    
    async captureSnapshot() {
        try {
            this.snapshotBtn.disabled = true;
            
            const response = await fetch('/api/snapshot', { method: 'POST' });
            const data = await response.json();
            
            if (data.status === 'success') {
                this.addLogEntry(`Snapshot saved: ${data.filename}`);
                
                // Visual feedback
                this.videoFeed.style.filter = 'brightness(2)';
                setTimeout(() => {
                    this.videoFeed.style.filter = '';
                }, 100);
            }
        } catch (error) {
            console.error('Failed to capture snapshot:', error);
            this.addLogEntry('ERROR: Snapshot failed');
        } finally {
            setTimeout(() => {
                this.snapshotBtn.disabled = false;
            }, 500);
        }
    }
    
    async resetBattery() {
        try {
            const response = await fetch('/api/reset_battery', { method: 'POST' });
            const data = await response.json();
            
            if (data.status === 'success') {
                this.addLogEntry('Battery recharged');
            }
        } catch (error) {
            console.error('Failed to reset battery:', error);
        }
    }
    
    startTelemetryPolling() {
        this.telemetryInterval = setInterval(() => this.updateTelemetry(), 500);
    }
    
    async updateTelemetry() {
        try {
            const response = await fetch('/api/telemetry');
            const data = await response.json();
            
            // Update telemetry displays
            document.getElementById('altitude').textContent = data.altitude?.toFixed(0) || '---';
            document.getElementById('speed').textContent = data.speed?.toFixed(1) || '---';
            document.getElementById('heading').textContent = data.heading?.toFixed(0) || '---';
            document.getElementById('temperature').textContent = data.temperature?.toFixed(1) || '---';
            document.getElementById('latitude').textContent = data.latitude?.toFixed(4) || '---.----';
            document.getElementById('longitude').textContent = data.longitude?.toFixed(4) || '---.----';
            document.getElementById('fps').textContent = data.fps || '--';
            document.getElementById('detection-count').textContent = `DETECTIONS: ${data.active_detections || 0}`;
            
            // Update battery
            const batteryPercent = data.battery || 0;
            document.getElementById('battery-percent').textContent = `${batteryPercent.toFixed(0)}%`;
            const batteryFill = document.getElementById('battery-fill');
            batteryFill.style.width = `${batteryPercent}%`;
            if (batteryPercent < 20) {
                batteryFill.classList.add('low');
            } else {
                batteryFill.classList.remove('low');
            }
            
            // Update signal strength
            const signalStrength = data.signal_strength || 0;
            document.getElementById('signal-percent').textContent = `${signalStrength.toFixed(0)}%`;
            this.updateSignalBars(signalStrength);
            
            // Update object counts
            this.updateObjectCounts(data.object_counts || {});
            
            // Update threat level based on detections
            this.updateThreatLevel(data.active_detections || 0, data.object_counts || {});
            
        } catch (error) {
            console.error('Telemetry update failed:', error);
        }
    }
    
    updateSignalBars(strength) {
        const bars = document.querySelectorAll('.signal-bar');
        const level = Math.ceil(strength / 20);
        
        bars.forEach((bar, index) => {
            if (index < level) {
                bar.classList.add('active');
            } else {
                bar.classList.remove('active');
            }
        });
    }
    
    updateObjectCounts(counts) {
        const container = document.getElementById('object-counts');
        
        if (Object.keys(counts).length === 0) {
            container.innerHTML = '<div class="no-detections">NO ACTIVE DETECTIONS</div>';
            return;
        }
        
        let html = '';
        for (const [object, count] of Object.entries(counts)) {
            html += `
                <div class="object-count-item">
                    <span class="object-name">${object}</span>
                    <span class="object-count">${count}</span>
                </div>
            `;
        }
        container.innerHTML = html;
    }
    
    updateThreatLevel(detections, counts) {
        const threatFill = document.getElementById('threat-fill');
        const threatLabel = document.getElementById('threat-label');
        
        // Calculate threat based on person detections
        const personCount = counts.person || 0;
        let threatLevel = 10;
        let label = 'MINIMAL';
        let className = '';
        
        if (personCount > 3) {
            threatLevel = 80;
            label = 'HIGH';
            className = 'high';
        } else if (personCount > 1) {
            threatLevel = 50;
            label = 'MODERATE';
            className = 'moderate';
        } else if (personCount === 1) {
            threatLevel = 30;
            label = 'LOW';
            className = '';
        }
        
        threatFill.style.width = `${threatLevel}%`;
        threatFill.className = 'threat-fill' + (className ? ` ${className}` : '');
        threatLabel.textContent = label;
    }
    
    addLogEntry(message) {
        const log = document.getElementById('detection-log');
        const now = new Date();
        const timeStr = now.toLocaleTimeString('en-US', { hour12: false });
        
        const entry = document.createElement('div');
        entry.className = 'log-entry';
        entry.innerHTML = `
            <span class="log-time">${timeStr}</span>
            <span class="log-message">${message}</span>
        `;
        
        log.insertBefore(entry, log.firstChild);
        
        // Keep only last 20 entries
        while (log.children.length > 20) {
            log.removeChild(log.lastChild);
        }
    }
    
    initRadar() {
        const canvas = document.getElementById('radar-canvas');
        const ctx = canvas.getContext('2d');
        
        const drawRadar = () => {
            const centerX = canvas.width / 2;
            const centerY = canvas.height / 2;
            const radius = Math.min(centerX, centerY) - 10;
            
            // Clear canvas
            ctx.fillStyle = 'rgba(10, 10, 15, 0.3)';
            ctx.fillRect(0, 0, canvas.width, canvas.height);
            
            // Draw radar circles
            ctx.strokeStyle = 'rgba(0, 255, 136, 0.3)';
            ctx.lineWidth = 1;
            
            for (let i = 1; i <= 4; i++) {
                ctx.beginPath();
                ctx.arc(centerX, centerY, (radius / 4) * i, 0, Math.PI * 2);
                ctx.stroke();
            }
            
            // Draw crosshairs
            ctx.beginPath();
            ctx.moveTo(centerX, centerY - radius);
            ctx.lineTo(centerX, centerY + radius);
            ctx.moveTo(centerX - radius, centerY);
            ctx.lineTo(centerX + radius, centerY);
            ctx.stroke();
            
            // Draw sweep
            if (this.cameraActive) {
                const gradient = ctx.createConicGradient(
                    this.radarAngle * Math.PI / 180,
                    centerX,
                    centerY
                );
                gradient.addColorStop(0, 'rgba(0, 255, 136, 0.5)');
                gradient.addColorStop(0.1, 'rgba(0, 255, 136, 0)');
                gradient.addColorStop(1, 'rgba(0, 255, 136, 0)');
                
                ctx.fillStyle = gradient;
                ctx.beginPath();
                ctx.moveTo(centerX, centerY);
                ctx.arc(centerX, centerY, radius, 0, Math.PI * 2);
                ctx.fill();
                
                // Draw sweep line
                ctx.strokeStyle = 'rgba(0, 255, 136, 0.8)';
                ctx.lineWidth = 2;
                ctx.beginPath();
                ctx.moveTo(centerX, centerY);
                const sweepX = centerX + radius * Math.cos(this.radarAngle * Math.PI / 180);
                const sweepY = centerY + radius * Math.sin(this.radarAngle * Math.PI / 180);
                ctx.lineTo(sweepX, sweepY);
                ctx.stroke();
                
                this.radarAngle = (this.radarAngle + 3) % 360;
            }
            
            // Draw center dot
            ctx.fillStyle = '#00ff88';
            ctx.beginPath();
            ctx.arc(centerX, centerY, 3, 0, Math.PI * 2);
            ctx.fill();
            
            requestAnimationFrame(drawRadar);
        };
        
        drawRadar();
    }
}

// Initialize controller when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.droneController = new DroneVisionController();
});
