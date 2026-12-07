# Production Deployment Checklist

## Environment Variables
- `FLASK_CONFIG=production`
- `SECRET_KEY`: Cryptographically random 64-character hex string
- `DATABASE_URL`: PostgreSQL or managed relational connection string
- `SESSION_COOKIE_SECURE=true` (when served over HTTPS)
