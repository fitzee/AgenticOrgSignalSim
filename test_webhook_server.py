#!/usr/bin/env python3
"""
Simple webhook server for testing signal reception from AgenticOrgSignalSim.
Run this in a separate terminal to receive signals in real-time.
"""

from flask import Flask, request, jsonify
import json
from datetime import datetime

app = Flask(__name__)

# Store received signals
received_signals = []

@app.route('/webhook', methods=['POST'])
def webhook():
    """Receive signals from the simulation."""
    signal = request.json
    
    # Add timestamp for when we received it
    signal['received_at'] = datetime.now().isoformat()
    received_signals.append(signal)
    
    # Print the signal
    print(f"\n📡 Received Signal at {signal['received_at']}:")
    print(f"   Type: {signal.get('type', 'unknown')}")
    print(f"   Actor: {signal.get('tags', {}).get('actor', 'system')}")
    print(f"   Service: {signal.get('tags', {}).get('service_name', 'unknown')}")
    print(f"   Timestamp: {signal.get('timestamp', 'unknown')}")
    
    if signal.get('type') == 'customer_complaint':
        print(f"   🎭 Customer: {signal.get('tags', {}).get('customer_persona', 'unknown')}")
        print(f"   📢 Demand: {signal.get('tags', {}).get('demand', 'unknown')}")
    
    if signal.get('type') == 'executive_directive':
        print(f"   👔 Executive: {signal.get('tags', {}).get('exec_persona', 'unknown')}")
        print(f"   📋 Directive: {signal.get('tags', {}).get('directive_type', 'unknown')}")
    
    print(f"   Total signals received: {len(received_signals)}")
    print("-" * 50)
    
    return jsonify({"status": "received", "signal_count": len(received_signals)})

@app.route('/signals', methods=['GET'])
def get_signals():
    """Get all received signals."""
    return jsonify({
        "total_signals": len(received_signals),
        "signals": received_signals
    })

@app.route('/stats', methods=['GET'])
def get_stats():
    """Get statistics about received signals."""
    signal_types = {}
    actors = {}
    
    for signal in received_signals:
        signal_type = signal.get('type', 'unknown')
        signal_types[signal_type] = signal_types.get(signal_type, 0) + 1
        
        actor = signal.get('tags', {}).get('actor', 'system')
        actors[actor] = actors.get(actor, 0) + 1
    
    return jsonify({
        "total_signals": len(received_signals),
        "signal_types": signal_types,
        "actors": actors
    })

if __name__ == '__main__':
    print("🚀 Starting test webhook server...")
    print("📡 Webhook endpoint: http://localhost:5151/webhook")
    print("📊 Stats endpoint: http://localhost:5151/stats")
    print("📋 Signals endpoint: http://localhost:5151/signals")
    print("=" * 60)
    app.run(host='0.0.0.0', port=5151, debug=True) 