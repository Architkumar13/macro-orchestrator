package domain

import (
	"context"
	"time"
)

type Repository interface {
	// Pantry CRUD
	CreatePantryItem(ctx context.Context, item PantryItem) (string, error)
	UpdatePantryItem(ctx context.Context, id, userID string, fields map[string]any) error
	DeletePantryItem(ctx context.Context, id, userID string) error
	GetPantryItem(ctx context.Context, id, userID string) (*PantryItem, error)
	ListPantryItems(ctx context.Context, userID string) ([]PantryItem, error)

	// Consumption
	ConsumePantryItem(ctx context.Context, id, userID string, qty float64) (*PantryItem, error)
	ListConsumption(ctx context.Context, itemID, userID string, since time.Time) ([]ConsumptionEvent, error)

	// Threshold scanner
	FindBelowThreshold(ctx context.Context) ([]PantryItem, error)
	ClaimRestockEvent(ctx context.Context, item PantryItem, eventID string,
		dedupeWindow time.Duration) (bool, error)
}
