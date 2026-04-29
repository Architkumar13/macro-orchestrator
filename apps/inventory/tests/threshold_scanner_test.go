package tests

import (
	"context"
	"sync"
	"testing"
	"time"

	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/cron"
	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/domain"
	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/webhook"
)

type stubScannerRepo struct {
	below []domain.PantryItem
	claim map[string]bool
	mu    sync.Mutex
}

func (s *stubScannerRepo) FindBelowThreshold(_ context.Context) ([]domain.PantryItem, error) {
	return s.below, nil
}

func (s *stubScannerRepo) ClaimRestockEvent(
	_ context.Context, item domain.PantryItem, _ string, _ time.Duration,
) (bool, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.claim[item.ID] {
		return false, nil
	}
	s.claim[item.ID] = true
	return true, nil
}

type fakeWebhook struct {
	posts []webhook.LowStockEvent
}

func (f *fakeWebhook) PostLowStock(_ context.Context, ev webhook.LowStockEvent) error {
	f.posts = append(f.posts, ev)
	return nil
}

func TestScannerEmitsForBelowThreshold(t *testing.T) {
	repo := &stubScannerRepo{
		below: []domain.PantryItem{
			{ID: "p1", UserID: "u1", Name: "Paneer", CurrentQty: 50, ThresholdQty: 100},
		},
		claim: map[string]bool{},
	}
	wh := &fakeWebhook{}
	scanner := cron.NewThresholdScanner(repo, wh, 24*time.Hour)
	scanner.Tick(context.Background())
	if len(wh.posts) != 1 {
		t.Fatalf("expected 1 post, got %d", len(wh.posts))
	}
	if wh.posts[0].PantryItemID != "p1" {
		t.Errorf("PantryItemID = %q", wh.posts[0].PantryItemID)
	}

	// Second tick: deduped via the claim table.
	scanner.Tick(context.Background())
	if len(wh.posts) != 1 {
		t.Errorf("expected dedupe, got %d posts total", len(wh.posts))
	}
}

func TestScannerSkipsWhenNothingBelow(t *testing.T) {
	repo := &stubScannerRepo{below: nil, claim: map[string]bool{}}
	wh := &fakeWebhook{}
	scanner := cron.NewThresholdScanner(repo, wh, 24*time.Hour)
	scanner.Tick(context.Background())
	if len(wh.posts) != 0 {
		t.Errorf("expected 0 posts, got %d", len(wh.posts))
	}
}
