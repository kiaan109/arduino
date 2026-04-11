#!/usr/bin/env python3
"""
NEXUS — One-command launcher.
Starts the web server. Open on phone at http://YOUR-IP:8080
"""
import sys, os, asyncio
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.makedirs("data/memories", exist_ok=True)
os.makedirs("data/experiences", exist_ok=True)
os.makedirs("data/knowledge", exist_ok=True)
os.makedirs("data/skills", exist_ok=True)

import uvicorn, socket

def get_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "localhost"

ip = get_ip()
port = int(os.getenv("PORT", "8080"))

print(f"""
╔══════════════════════════════════════════════╗
║              NEXUS  IS  LIVE                 ║
╠══════════════════════════════════════════════╣
║                                              ║
║  Open on your PHONE:                         ║
║  http://{ip}:{port:<35}║
║                                              ║
║  Open on this computer:                      ║
║  http://localhost:{port:<28}║
║                                              ║
║  Press Ctrl+C to stop                        ║
╚══════════════════════════════════════════════╝
""")

from web.server import app
uvicorn.run(app, host="0.0.0.0", port=port, log_level="warning")
