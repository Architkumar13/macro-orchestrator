import os

# Set required env vars before any app import
os.environ.setdefault("MONGODB_URI", "mongodb://localhost:27017/test")
os.environ.setdefault("CLERK_JWKS_URL", "https://example.clerk.dev/.well-known/jwks.json")
os.environ.setdefault("RESEND_API_KEY", "test")
os.environ.setdefault("RESEND_FROM_EMAIL", "test@example.com")
os.environ.setdefault("INVENTORY_WEBHOOK_SECRET", "test-secret")
os.environ.setdefault("ANTHROPIC_API_KEY", "test-key")
