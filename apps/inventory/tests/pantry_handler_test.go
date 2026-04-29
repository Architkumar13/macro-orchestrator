package tests

import (
	"bytes"
	"context"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/api"
	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/domain"
	"github.com/go-chi/chi/v5"
)

// fakeRepo satisfies domain.Repository with the bare minimum needed to
// exercise pantry_handler. Method signatures match the interface exactly
// — including `time.Time` for ListConsumption and `time.Duration` for
// ClaimRestockEvent — so this compiles against a strict interface check.
type fakeRepo struct {
	list     []domain.PantryItem
	createID string
}

func (f *fakeRepo) CreatePantryItem(_ context.Context, _ domain.PantryItem) (string, error) {
	return f.createID, nil
}

func (*fakeRepo) UpdatePantryItem(_ context.Context, _, _ string, _ map[string]any) error {
	return nil
}

func (*fakeRepo) DeletePantryItem(_ context.Context, _, _ string) error { return nil }

func (*fakeRepo) GetPantryItem(_ context.Context, _, _ string) (*domain.PantryItem, error) {
	return nil, nil
}

func (f *fakeRepo) ListPantryItems(_ context.Context, _ string) ([]domain.PantryItem, error) {
	return f.list, nil
}

func (*fakeRepo) ConsumePantryItem(
	_ context.Context, _, _ string, _ float64,
) (*domain.PantryItem, error) {
	return nil, nil
}

func (*fakeRepo) ListConsumption(
	_ context.Context, _, _ string, _ time.Time,
) ([]domain.ConsumptionEvent, error) {
	return nil, nil
}

func (*fakeRepo) FindBelowThreshold(_ context.Context) ([]domain.PantryItem, error) {
	return nil, nil
}

func (*fakeRepo) ClaimRestockEvent(
	_ context.Context, _ domain.PantryItem, _ string, _ time.Duration,
) (bool, error) {
	return true, nil
}

// Compile-time guard: the fake repo must satisfy domain.Repository.
var _ domain.Repository = (*fakeRepo)(nil)

func newRouterWithUser(h *api.PantryHandler, userID string) http.Handler {
	r := chi.NewRouter()
	r.Use(func(next http.Handler) http.Handler {
		return http.HandlerFunc(func(w http.ResponseWriter, req *http.Request) {
			ctx := context.WithValue(req.Context(), api.UserContextKeyForTesting(), userID)
			next.ServeHTTP(w, req.WithContext(ctx))
		})
	})
	r.Mount("/", h.Routes())
	return r
}

func TestCreatePantryItemValidatesEmptyName(t *testing.T) {
	h := &api.PantryHandler{Repo: &fakeRepo{createID: "p_1"}}
	router := newRouterWithUser(h, "u1")

	body, _ := json.Marshal(map[string]any{
		"name": "", "unit": "g", "current_qty": 0, "threshold_qty": 0,
	})
	req := httptest.NewRequest("POST", "/", bytes.NewReader(body))
	req.Header.Set("Content-Type", "application/json")
	rec := httptest.NewRecorder()
	router.ServeHTTP(rec, req)

	if rec.Code != http.StatusUnprocessableEntity {
		t.Errorf(
			"expected 422 on empty name, got %d body=%q",
			rec.Code, strings.TrimSpace(rec.Body.String()),
		)
	}
}

func TestCreatePantryItemAcceptsValid(t *testing.T) {
	h := &api.PantryHandler{Repo: &fakeRepo{createID: "p_42"}}
	router := newRouterWithUser(h, "u1")

	body, _ := json.Marshal(map[string]any{
		"name": "Paneer", "unit": "g", "current_qty": 200, "threshold_qty": 50,
	})
	req := httptest.NewRequest("POST", "/", bytes.NewReader(body))
	req.Header.Set("Content-Type", "application/json")
	rec := httptest.NewRecorder()
	router.ServeHTTP(rec, req)

	if rec.Code != http.StatusCreated {
		t.Fatalf("status = %d body = %s", rec.Code, rec.Body.String())
	}
	var got map[string]string
	_ = json.Unmarshal(rec.Body.Bytes(), &got)
	if got["id"] != "p_42" {
		t.Errorf("id = %q, want p_42", got["id"])
	}
}
