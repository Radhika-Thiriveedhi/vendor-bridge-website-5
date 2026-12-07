# Production Deployment Checklist

## Environment Variables
- `FLASK_CONFIG=production`
- `SECRET_KEY`: Cryptographically random 64-character hex string
- `DATABASE_URL`: PostgreSQL or managed relational connection string
- `SESSION_COOKIE_SECURE=true` (when served over HTTPS)

## WSGI Server Startup
```bash
gunicorn -w 4 -b 0.0.0.0:8000 "app:app"
```
Verify `/health` returns `{"status": "ok", "service": "VendorBridge"}` after boot.
