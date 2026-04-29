package tests

import (
	"context"
	"testing"
	"time"

	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/domain"
	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/repo"
	"go.mongodb.org/mongo-driver/mongo"
	"go.mongodb.org/mongo-driver/mongo/options"
)

func mongoTestDB(t *testing.T) *mongo.Database {
	t.Helper()
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	client, err := mongo.Connect(ctx,
		options.Client().ApplyURI("mongodb://localhost:27017").
			SetServerSelectionTimeout(2*time.Second))
	if err != nil {
		t.Skipf("mongo not available: %v", err)
	}
	if err := client.Ping(ctx, nil); err != nil {
		t.Skipf("mongo ping failed: %v", err)
	}
	t.Cleanup(func() {
		_ = client.Database("test_inventory").Drop(context.Background())
	})
	return client.Database("test_inventory")
}

func TestCreateAndGetPantryItem(t *testing.T) {
	db := mongoTestDB(t)
	r := repo.NewMongoRepo(db)
	ctx := context.Background()

	id, err := r.CreatePantryItem(ctx, domain.PantryItem{
		UserID:       "u1",
		Name:         "Paneer",
		CurrentQty:   200,
		Unit:         "g",
		ThresholdQty: 100,
	})
	if err != nil {
		t.Fatalf("Create: %v", err)
	}
	got, err := r.GetPantryItem(ctx, id, "u1")
	if err != nil || got == nil {
		t.Fatalf("Get: %v %v", got, err)
	}
	if got.Name != "Paneer" {
		t.Errorf("Name = %q, want Paneer", got.Name)
	}
}

func TestConsumeDecrementsQty(t *testing.T) {
	db := mongoTestDB(t)
	r := repo.NewMongoRepo(db)
	ctx := context.Background()
	id, _ := r.CreatePantryItem(ctx, domain.PantryItem{
		UserID:       "u1",
		Name:         "Eggs",
		CurrentQty:   12,
		Unit:         "pc",
		ThresholdQty: 6,
	})
	if _, err := r.ConsumePantryItem(ctx, id, "u1", 4); err != nil {
		t.Fatalf("Consume: %v", err)
	}
	got, _ := r.GetPantryItem(ctx, id, "u1")
	if got.CurrentQty != 8 {
		t.Errorf("CurrentQty = %v, want 8", got.CurrentQty)
	}
}

func TestConsumeRejectsZeroQty(t *testing.T) {
	db := mongoTestDB(t)
	r := repo.NewMongoRepo(db)
	id, _ := r.CreatePantryItem(context.Background(), domain.PantryItem{
		UserID: "u1", Name: "X", CurrentQty: 5, Unit: "g", ThresholdQty: 1,
	})
	if _, err := r.ConsumePantryItem(context.Background(), id, "u1", 0); err == nil {
		t.Errorf("expected error on qty=0")
	}
}

func TestClaimRestockEventDedupes(t *testing.T) {
	db := mongoTestDB(t)
	r := repo.NewMongoRepo(db)
	ctx := context.Background()
	item := domain.PantryItem{ID: "p1", UserID: "u1", Name: "Oats"}
	a, errA := r.ClaimRestockEvent(ctx, item, "ev_1", 24*time.Hour)
	b, errB := r.ClaimRestockEvent(ctx, item, "ev_2", 24*time.Hour)
	if errA != nil || errB != nil {
		t.Fatalf("claim errors: %v %v", errA, errB)
	}
	if !a || b {
		t.Errorf("expected first=true,second=false got %v %v", a, b)
	}
}
