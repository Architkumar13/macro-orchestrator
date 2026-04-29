package tests

import (
	"testing"

	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/config"
)

func TestLoadFromEnv(t *testing.T) {
	t.Setenv("MONGODB_URI", "mongodb://localhost:27017")
	t.Setenv("CLERK_JWKS_URL", "https://example.com/.well-known/jwks.json")
	t.Setenv("INVENTORY_WEBHOOK_SECRET", "secret")
	t.Setenv("ORCHESTRATOR_URL", "http://localhost:8000")
	t.Setenv("PORT", "8080")

	c, err := config.Load()
	if err != nil {
		t.Fatalf("Load() err = %v", err)
	}
	if c.Port != "8080" {
		t.Errorf("Port = %q, want 8080", c.Port)
	}
}

func TestLoadMissingFails(t *testing.T) {
	t.Setenv("MONGODB_URI", "")
	if _, err := config.Load(); err == nil {
		t.Error("Load() expected err on missing MONGODB_URI")
	}
}
