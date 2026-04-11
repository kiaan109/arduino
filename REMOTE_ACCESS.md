# Accessing NEXUS From Anywhere

## Option 1: Tailscale (Recommended — Free, Secure, Easy)

Tailscale creates a private VPN between your devices.
You access NEXUS using a fixed internal IP, from anywhere in the world.

### Setup

```bash
# Install Tailscale on the machine running NEXUS
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up

# Start NEXUS web server
python web/run.py

# From any device on your Tailscale network:
# Open browser → http://nexus-machine-tailscale-ip:8080
```

**Pros:** Free, zero config, secure, works behind NAT/firewalls
**Cons:** Requires Tailscale app on all your devices

---

## Option 2: Cloudflare Tunnel (Free, Public URL)

Gives NEXUS a public HTTPS URL with no port forwarding.

```bash
# Install cloudflared
wget https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb
sudo dpkg -i cloudflared-linux-amd64.deb

# Start NEXUS first
python web/run.py &

# Create a tunnel (no account needed for quick testing)
cloudflared tunnel --url http://localhost:8080
# → You get: https://xxxx-xxxx.trycloudflare.com
```

For a permanent domain (free with Cloudflare account):
```bash
cloudflare login
cloudflared tunnel create nexus
cloudflared tunnel route dns nexus nexus.yourdomain.com
cloudflared tunnel run nexus
```

---

## Option 3: ngrok (Easiest for testing)

```bash
# Install ngrok: https://ngrok.com/download
# Start NEXUS
python web/run.py &
# Expose it
ngrok http 8080
# → https://xxxx.ngrok.io (changes each time unless paid)
```

---

## Option 4: Self-hosted with port forwarding

```bash
# Start NEXUS on port 8080
python web/run.py

# On your router: forward external port 8080 → local machine port 8080
# Access via: http://YOUR-PUBLIC-IP:8080

# Add HTTPS with nginx + Let's Encrypt:
sudo apt install nginx certbot python3-certbot-nginx
```

Nginx config (`/etc/nginx/sites-available/nexus`):
```nginx
server {
    server_name nexus.yourdomain.com;
    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }
}
```

---

## Security (important if using public URL)

Add basic authentication to the web server:

```bash
# In your .env file:
NEXUS_API_KEY=your-secret-key-here
```

The server checks `X-API-Key` header or `?key=` param.
All WebSocket connections require the key.

---

## Mobile Access

The NEXUS web UI is fully responsive — works on phones and tablets.
Just open the URL in your mobile browser.

For a PWA (installable as app):
The web interface already has PWA support — just tap
"Add to Home Screen" in your browser.
