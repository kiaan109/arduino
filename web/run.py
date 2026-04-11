#!/usr/bin/env python3
"""
Start the NEXUS Web Server.

Usage:
    python web/run.py                    # Default port 8080
    python web/run.py --port 9000        # Custom port
    python web/run.py --host 0.0.0.0     # Bind all interfaces (required for remote access)
    NEXUS_MODEL=phi3 python web/run.py   # Use specific model
    NEXUS_AUTONOMOUS=true python web/run.py  # Enable autonomous background learning
"""

import sys
import os
import argparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

parser = argparse.ArgumentParser(description="NEXUS Web Server")
parser.add_argument("--host", default="0.0.0.0", help="Bind address (default: 0.0.0.0 = all interfaces)")
parser.add_argument("--port", "-p", type=int, default=8080, help="Port (default: 8080)")
parser.add_argument("--reload", action="store_true", help="Auto-reload on code changes (dev mode)")
parser.add_argument("--log-level", default="info", choices=["debug","info","warning","error"])
args = parser.parse_args()

os.makedirs("data", exist_ok=True)

print(f"""
╔══════════════════════════════════════════╗
║         NEXUS Web Server                 ║
╠══════════════════════════════════════════╣
║  URL:   http://localhost:{args.port:<16}  ║
║  LAN:   http://<your-ip>:{args.port:<13}  ║
║  Model: {os.getenv('NEXUS_MODEL','llama3.2'):<33}  ║
╚══════════════════════════════════════════╝
""")

import uvicorn
uvicorn.run(
    "web.server:app",
    host=args.host,
    port=args.port,
    reload=args.reload,
    log_level=args.log_level,
)
