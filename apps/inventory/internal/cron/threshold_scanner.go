package cron

import (
	"context"
	"log/slog"
	"time"

	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/domain"
	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/webhook"
	"github.com/google/uuid"
)

// WebhookPoster is the subset of webhook.Client the scanner depends on.
// Carved out so tests can stub it without spinning up an HTTP server.
type WebhookPoster interface {
	PostLowStock(ctx context.Context, ev webhook.LowStockEvent) error
}

// ScannerRepo is the subset of domain.Repository the scanner depends on.
// Lets tests use a focused stub instead of implementing all 9 methods.
type ScannerRepo interface {
	FindBelowThreshold(ctx context.Context) ([]domain.PantryItem, error)
	ClaimRestockEvent(ctx context.Context, item domain.PantryItem,
		eventID string, dedupeWindow time.Duration) (bool, error)
}

type ThresholdScanner struct {
	Repo         ScannerRepo
	Webhook      WebhookPoster
	DedupeWindow time.Duration
}

func NewThresholdScanner(
	repo ScannerRepo, wh WebhookPoster, dedupe time.Duration,
) *ThresholdScanner {
	return &ThresholdScanner{Repo: repo, Webhook: wh, DedupeWindow: dedupe}
}

func (s *ThresholdScanner) Tick(ctx context.Context) {
	items, err := s.Repo.FindBelowThreshold(ctx)
	if err != nil {
		slog.Error("scanner.find_below_threshold_failed", "err", err)
		return
	}
	for _, item := range items {
		eventID := uuid.NewString()
		claimed, err := s.Repo.ClaimRestockEvent(ctx, item, eventID, s.DedupeWindow)
		if err != nil {
			slog.Error("scanner.claim_failed", "err", err, "item", item.ID)
			continue
		}
		if !claimed {
			continue
		}
		if err := s.Webhook.PostLowStock(ctx, webhook.LowStockEvent{
			UserID:       item.UserID,
			PantryItemID: item.ID,
			Name:         item.Name,
			CurrentQty:   item.CurrentQty,
			ThresholdQty: item.ThresholdQty,
			EventID:      eventID,
			FiredAt:      time.Now(),
		}); err != nil {
			slog.Error("scanner.webhook_failed", "err", err, "item", item.ID)
		}
	}
}
