#!/usr/bin/env python
"""Simple diagnostic for backend services - no dependencies on app imports."""

import socket
import sys

def test_port(host, port, service_name):
    """Test if a port is open on a host."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        result = sock.connect_ex((host, port))
        sock.close()
        
        if result == 0:
            print(f"✅ {service_name:15} | {host}:{port:5} | Connected")
            return True
        else:
            print(f"❌ {service_name:15} | {host}:{port:5} | NOT Listening")
            return False
    except Exception as e:
        print(f"❌ {service_name:15} | {host}:{port:5} | Error: {str(e)}")
        return False

print("\n" + "="*70)
print("LexiChain Backend Connection Diagnostic")
print("="*70 + "\n")

services = [
    ("localhost", 27017, "MongoDB"),
    ("localhost", 11434, "Ollama"),
    ("localhost", 8000, "FastAPI (this server)"),
    ("localhost", 3000, "Frontend Dev Server"),
]

results = {}
for host, port, name in services:
    results[name] = test_port(host, port, name)

print("\n" + "="*70)
print("Status Summary:")
print("="*70)

if results["MongoDB"]:
    print("✅ Database: Ready for connections")
else:
    print("❌ Database: MISSING - Start MongoDB!")
    print("   • Windows with MongoDB installed: mongod")
    print("   • Docker: docker run -d -p 27017:27017 --name mongo mongo")
    print("   • Or ensure MongoDB Server is running")

print()
if results["Ollama"]:
    print("✅ Ollama: Ready (local LLM fallback available)")
else:
    print("⚠️  Ollama: NOT running (but Gemini API can be used as fallback)")

if results["FastAPI (this server)"]:
    print("✅ FastAPI: Already running on port 8000")
else:
    print("ℹ️  FastAPI: Not running yet (you can start it with: python run.py)")

print("\n" + "="*70)

# Provide action items
action_needed = not results["MongoDB"]

if action_needed:
    print("\n🚨 ACTION REQUIRED:")
    print("────────────────────────────────────────────────────────────────────\n")
    print("MongoDB is not running. You have two options:\n")
    
    print("OPTION 1: Using MongoDB locally (if installed)")
    print("  1. Open a new PowerShell terminal")
    print("  2. Run: mongod")
    print("  3. MongoDB will start on localhost:27017\n")
    
    print("OPTION 2: Using Docker (recommended)")
    print("  1. Ensure Docker is installed")
    print("  2. Run: docker run -d -p 27017:27017 --name lexichain-mongo mongo:latest")
    print("  3. MongoDB will start on localhost:27017\n")
    
    print("After starting MongoDB, restart your backend with: python run.py\n")
else:
    print("✅ All services are ready!")
    print("   You can now connect to http://localhost:8000\n")

print("="*70 + "\n")
