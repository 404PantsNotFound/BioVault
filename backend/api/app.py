"""
BioVault API - Application Entry Point
Run this file to start the Flask development server
"""

from backend.api import create_app

if __name__ == "__main__":
    app = create_app()
    print("\n" + "="*70)
    print("BioVault REST API Server Starting")
    print("="*70)
    print("Endpoints:")
    print("  Health: http://localhost:5000/api/health")
    print("  Status: http://localhost:5000/api/sensor/status")
    print("  Fingerprint Capture: POST http://localhost:5000/api/sensor/fingerprint/capture")
    print("  Liveness Detection: POST http://localhost:5000/api/sensor/liveness/detect")
    print("="*70 + "\n")
    
    app.run(debug=True, host="127.0.0.1", port=5000)
