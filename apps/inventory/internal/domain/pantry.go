package domain

import "time"

type PantryItem struct {
	ID           string    `bson:"_id" json:"id"`
	UserID       string    `bson:"user_id" json:"user_id"`
	Name         string    `bson:"name" json:"name" validate:"required,min=1,max=100"`
	CurrentQty   float64   `bson:"current_qty" json:"current_qty" validate:"gte=0"`
	Unit         string    `bson:"unit" json:"unit" validate:"required,oneof=g kg ml l pc"`
	ThresholdQty float64   `bson:"threshold_qty" json:"threshold_qty" validate:"gte=0"`
	LastUpdated  time.Time `bson:"last_updated" json:"last_updated"`
}

type ConsumptionEvent struct {
	ID           string    `bson:"_id" json:"id"`
	UserID       string    `bson:"user_id" json:"user_id"`
	PantryItemID string    `bson:"pantry_item_id" json:"pantry_item_id"`
	QtyConsumed  float64   `bson:"qty_consumed" json:"qty_consumed" validate:"gt=0"`
	OccurredAt   time.Time `bson:"occurred_at" json:"occurred_at"`
}

type RestockClaim struct {
	UserID       string    `bson:"user_id"`
	PantryItemID string    `bson:"pantry_item_id"`
	EventID      string    `bson:"webhook_event_id"`
	FiredAt      time.Time `bson:"fired_at"`
	Status       string    `bson:"status"`
}
