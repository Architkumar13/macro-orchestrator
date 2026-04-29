package config

import (
	"errors"
	"os"
)

type Config struct {
	MongoURI        string
	MongoDB         string
	ClerkJWKSURL    string
	WebhookSecret   string
	OrchestratorURL string
	WebURL          string
	Port            string
	LogLevel        string
}

func Load() (*Config, error) {
	c := &Config{
		MongoURI:        os.Getenv("MONGODB_URI"),
		MongoDB:         envOr("MONGODB_DB", "macro_orchestrator"),
		ClerkJWKSURL:    os.Getenv("CLERK_JWKS_URL"),
		WebhookSecret:   os.Getenv("INVENTORY_WEBHOOK_SECRET"),
		OrchestratorURL: os.Getenv("ORCHESTRATOR_URL"),
		WebURL:          envOr("WEB_URL", "http://localhost:3000"),
		Port:            envOr("PORT", "8080"),
		LogLevel:        envOr("LOG_LEVEL", "info"),
	}
	if c.MongoURI == "" {
		return nil, errors.New("MONGODB_URI is required")
	}
	if c.ClerkJWKSURL == "" {
		return nil, errors.New("CLERK_JWKS_URL is required")
	}
	if c.WebhookSecret == "" {
		return nil, errors.New("INVENTORY_WEBHOOK_SECRET is required")
	}
	if c.OrchestratorURL == "" {
		return nil, errors.New("ORCHESTRATOR_URL is required")
	}
	return c, nil
}

func envOr(key, def string) string {
	if v := os.Getenv(key); v != "" {
		return v
	}
	return def
}
