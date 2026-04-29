package repo

import (
	"context"
	"errors"
	"time"

	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/domain"
	"github.com/google/uuid"
	"go.mongodb.org/mongo-driver/bson"
	"go.mongodb.org/mongo-driver/mongo"
	"go.mongodb.org/mongo-driver/mongo/options"
)

// Sentinel errors so handlers can map them to the right HTTP status without
// string-matching.
var (
	ErrNotFound          = errors.New("not found")
	ErrInvalidQty        = errors.New("qty must be > 0")
	ErrInsufficientStock = errors.New("insufficient stock")
)

type MongoRepo struct {
	pantry      *mongo.Collection
	consumption *mongo.Collection
	restock     *mongo.Collection
}

func NewMongoRepo(db *mongo.Database) *MongoRepo {
	return &MongoRepo{
		pantry:      db.Collection("pantry_items"),
		consumption: db.Collection("consumption_events"),
		restock:     db.Collection("restock_events"),
	}
}

func (r *MongoRepo) CreatePantryItem(ctx context.Context, item domain.PantryItem) (string, error) {
	if item.ID == "" {
		item.ID = uuid.NewString()
	}
	item.LastUpdated = time.Now().UTC()
	_, err := r.pantry.InsertOne(ctx, item)
	return item.ID, err
}

func (r *MongoRepo) UpdatePantryItem(
	ctx context.Context, id, userID string, fields map[string]any,
) error {
	fields["last_updated"] = time.Now().UTC()
	res, err := r.pantry.UpdateOne(
		ctx,
		bson.M{"_id": id, "user_id": userID},
		bson.M{"$set": fields},
	)
	if err != nil {
		return err
	}
	if res.MatchedCount == 0 {
		return ErrNotFound
	}
	return nil
}

func (r *MongoRepo) DeletePantryItem(ctx context.Context, id, userID string) error {
	res, err := r.pantry.DeleteOne(ctx, bson.M{"_id": id, "user_id": userID})
	if err != nil {
		return err
	}
	if res.DeletedCount == 0 {
		return ErrNotFound
	}
	return nil
}

func (r *MongoRepo) GetPantryItem(
	ctx context.Context, id, userID string,
) (*domain.PantryItem, error) {
	var item domain.PantryItem
	err := r.pantry.FindOne(ctx, bson.M{"_id": id, "user_id": userID}).Decode(&item)
	if errors.Is(err, mongo.ErrNoDocuments) {
		return nil, nil
	}
	if err != nil {
		return nil, err
	}
	return &item, nil
}

func (r *MongoRepo) ListPantryItems(
	ctx context.Context, userID string,
) ([]domain.PantryItem, error) {
	cur, err := r.pantry.Find(ctx, bson.M{"user_id": userID})
	if err != nil {
		return nil, err
	}
	defer cur.Close(ctx)
	out := []domain.PantryItem{}
	if err := cur.All(ctx, &out); err != nil {
		return nil, err
	}
	return out, nil
}

func (r *MongoRepo) ConsumePantryItem(
	ctx context.Context, id, userID string, qty float64,
) (*domain.PantryItem, error) {
	if qty <= 0 {
		return nil, ErrInvalidQty
	}
	now := time.Now().UTC()
	res := r.pantry.FindOneAndUpdate(
		ctx,
		bson.M{"_id": id, "user_id": userID, "current_qty": bson.M{"$gte": qty}},
		bson.M{
			"$inc": bson.M{"current_qty": -qty},
			"$set": bson.M{"last_updated": now},
		},
		options.FindOneAndUpdate().SetReturnDocument(options.After),
	)
	var updated domain.PantryItem
	if err := res.Decode(&updated); err != nil {
		if errors.Is(err, mongo.ErrNoDocuments) {
			return nil, ErrInsufficientStock
		}
		return nil, err
	}
	if _, err := r.consumption.InsertOne(ctx, domain.ConsumptionEvent{
		ID:           uuid.NewString(),
		UserID:       userID,
		PantryItemID: id,
		QtyConsumed:  qty,
		OccurredAt:   now,
	}); err != nil {
		// The decrement already succeeded — log via return rather than error
		// so the caller sees the consumption as committed.
		return &updated, nil
	}
	return &updated, nil
}

func (r *MongoRepo) ListConsumption(
	ctx context.Context, itemID, userID string, since time.Time,
) ([]domain.ConsumptionEvent, error) {
	filter := bson.M{
		"pantry_item_id": itemID,
		"user_id":        userID,
	}
	if !since.IsZero() {
		filter["occurred_at"] = bson.M{"$gte": since}
	}
	cur, err := r.consumption.Find(
		ctx, filter, options.Find().SetSort(bson.M{"occurred_at": -1}),
	)
	if err != nil {
		return nil, err
	}
	defer cur.Close(ctx)
	out := []domain.ConsumptionEvent{}
	if err := cur.All(ctx, &out); err != nil {
		return nil, err
	}
	return out, nil
}

func (r *MongoRepo) FindBelowThreshold(ctx context.Context) ([]domain.PantryItem, error) {
	cur, err := r.pantry.Find(ctx, bson.M{
		"$expr": bson.M{"$lt": []any{"$current_qty", "$threshold_qty"}},
	})
	if err != nil {
		return nil, err
	}
	defer cur.Close(ctx)
	out := []domain.PantryItem{}
	if err := cur.All(ctx, &out); err != nil {
		return nil, err
	}
	return out, nil
}

func (r *MongoRepo) ClaimRestockEvent(
	ctx context.Context,
	item domain.PantryItem,
	eventID string,
	dedupeWindow time.Duration,
) (bool, error) {
	// MVP TOCTOU: we read recent claims then insert. Two concurrent ticks
	// could both observe "no recent claim" and double-fire. Single-pod cron
	// is the production constraint; if we ever scale to multi-pod we add a
	// unique index on (pantry_item_id, fired_at_bucket) to make the insert
	// atomic.
	cutoff := time.Now().UTC().Add(-dedupeWindow)
	existing := r.restock.FindOne(ctx, bson.M{
		"pantry_item_id": item.ID,
		"fired_at":       bson.M{"$gt": cutoff},
	})
	if existing.Err() == nil {
		return false, nil
	}
	if !errors.Is(existing.Err(), mongo.ErrNoDocuments) {
		return false, existing.Err()
	}
	if _, err := r.restock.InsertOne(ctx, domain.RestockClaim{
		UserID:       item.UserID,
		PantryItemID: item.ID,
		EventID:      eventID,
		FiredAt:      time.Now().UTC(),
		Status:       "pending",
	}); err != nil {
		return false, err
	}
	return true, nil
}
