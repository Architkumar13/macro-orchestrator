package webhook

import (
	"bytes"
	"context"
	"crypto/hmac"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"net/http"
	"strconv"
	"time"
)

type LowStockEvent struct {
	UserID       string    `json:"user_id"`
	PantryItemID string    `json:"pantry_item_id"`
	Name         string    `json:"name"`
	CurrentQty   float64   `json:"current_qty"`
	ThresholdQty float64   `json:"threshold_qty"`
	EventID      string    `json:"event_id"`
	FiredAt      time.Time `json:"fired_at"`
}

type Client struct {
	url    string
	secret string
	http   *http.Client
}

func NewClient(orchestratorBaseURL, secret string) *Client {
	return &Client{
		url:    orchestratorBaseURL + "/api/v1/webhooks/inventory/low-stock",
		secret: secret,
		http:   &http.Client{Timeout: 5 * time.Second},
	}
}

// HMACSign returns the hex SHA-256 HMAC of body. Exported so tests and
// the orchestrator-side verifier can stay in lockstep.
func HMACSign(secret string, body []byte) string {
	mac := hmac.New(sha256.New, []byte(secret))
	mac.Write(body)
	return hex.EncodeToString(mac.Sum(nil))
}

func (c *Client) PostLowStock(ctx context.Context, ev LowStockEvent) error {
	body, err := json.Marshal(ev)
	if err != nil {
		return err
	}
	req, err := http.NewRequestWithContext(ctx, http.MethodPost, c.url, bytes.NewReader(body))
	if err != nil {
		return err
	}
	req.Header.Set("Content-Type", "application/json")
	req.Header.Set("X-Inventory-Event-Id", ev.EventID)
	req.Header.Set("X-Inventory-Timestamp", strconv.FormatInt(time.Now().Unix(), 10))
	req.Header.Set("X-Inventory-Signature", HMACSign(c.secret, body))
	resp, err := c.http.Do(req)
	if err != nil {
		return err
	}
	defer resp.Body.Close()
	if resp.StatusCode >= 300 {
		return fmt.Errorf("webhook returned %d", resp.StatusCode)
	}
	return nil
}
