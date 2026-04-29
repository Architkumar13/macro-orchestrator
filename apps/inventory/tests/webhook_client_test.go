package tests

import (
	"context"
	"io"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"

	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/webhook"
)

func TestSignAndPostMatchesHMAC(t *testing.T) {
	var gotSig, gotEventID string
	var gotBody []byte
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		gotSig = r.Header.Get("X-Inventory-Signature")
		gotEventID = r.Header.Get("X-Inventory-Event-Id")
		gotBody, _ = io.ReadAll(r.Body)
		w.WriteHeader(http.StatusOK)
	}))
	defer srv.Close()

	c := webhook.NewClient(srv.URL, "secret-abc")
	err := c.PostLowStock(context.Background(), webhook.LowStockEvent{
		UserID:       "u1",
		PantryItemID: "p1",
		Name:         "Paneer",
		CurrentQty:   50,
		ThresholdQty: 100,
		EventID:      "ev_1",
		FiredAt:      time.Now(),
	})
	if err != nil {
		t.Fatalf("PostLowStock: %v", err)
	}
	expected := webhook.HMACSign("secret-abc", gotBody)
	if gotSig != expected {
		t.Errorf("sig mismatch got=%s want=%s", gotSig, expected)
	}
	if gotEventID != "ev_1" {
		t.Errorf("event id = %q, want ev_1", gotEventID)
	}
}

func TestPostFailsOnNon2xx(t *testing.T) {
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		w.WriteHeader(http.StatusUnauthorized)
	}))
	defer srv.Close()

	c := webhook.NewClient(srv.URL, "secret")
	err := c.PostLowStock(context.Background(), webhook.LowStockEvent{EventID: "ev_2"})
	if err == nil {
		t.Errorf("expected error on 401")
	}
}
