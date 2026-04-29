package api

import (
	"encoding/json"
	"errors"
	"net/http"
	"time"

	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/domain"
	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/repo"
	"github.com/go-chi/chi/v5"
	"github.com/go-playground/validator/v10"
)

var v = validator.New()

type PantryHandler struct {
	Repo domain.Repository
}

func (h *PantryHandler) Routes() chi.Router {
	r := chi.NewRouter()
	r.Get("/", h.list)
	r.Post("/", h.create)
	r.Patch("/{id}", h.update)
	r.Delete("/{id}", h.delete)
	r.Get("/{id}", h.get)
	r.Post("/{id}/consume", h.consume)
	r.Get("/{id}/consumption", h.consumption)
	return r
}

func (h *PantryHandler) list(w http.ResponseWriter, r *http.Request) {
	items, err := h.Repo.ListPantryItems(r.Context(), UserID(r))
	if err != nil {
		http.Error(w, err.Error(), http.StatusInternalServerError)
		return
	}
	writeJSON(w, http.StatusOK, map[string]any{"items": items})
}

type createBody struct {
	Name         string  `json:"name" validate:"required,min=1,max=100"`
	CurrentQty   float64 `json:"current_qty" validate:"gte=0"`
	Unit         string  `json:"unit" validate:"required,oneof=g kg ml l pc"`
	ThresholdQty float64 `json:"threshold_qty" validate:"gte=0"`
}

func (h *PantryHandler) create(w http.ResponseWriter, r *http.Request) {
	var b createBody
	if err := json.NewDecoder(r.Body).Decode(&b); err != nil {
		http.Error(w, "bad json", http.StatusBadRequest)
		return
	}
	if err := v.Struct(&b); err != nil {
		http.Error(w, err.Error(), http.StatusUnprocessableEntity)
		return
	}
	id, err := h.Repo.CreatePantryItem(r.Context(), domain.PantryItem{
		UserID:       UserID(r),
		Name:         b.Name,
		CurrentQty:   b.CurrentQty,
		Unit:         b.Unit,
		ThresholdQty: b.ThresholdQty,
	})
	if err != nil {
		http.Error(w, err.Error(), http.StatusInternalServerError)
		return
	}
	writeJSON(w, http.StatusCreated, map[string]any{"id": id})
}

type updateBody struct {
	CurrentQty   *float64 `json:"current_qty"`
	ThresholdQty *float64 `json:"threshold_qty"`
}

func (h *PantryHandler) update(w http.ResponseWriter, r *http.Request) {
	id := chi.URLParam(r, "id")
	var b updateBody
	if err := json.NewDecoder(r.Body).Decode(&b); err != nil {
		http.Error(w, "bad json", http.StatusBadRequest)
		return
	}
	fields := map[string]any{}
	if b.CurrentQty != nil {
		fields["current_qty"] = *b.CurrentQty
	}
	if b.ThresholdQty != nil {
		fields["threshold_qty"] = *b.ThresholdQty
	}
	if len(fields) == 0 {
		http.Error(w, "nothing to update", http.StatusBadRequest)
		return
	}
	if err := h.Repo.UpdatePantryItem(r.Context(), id, UserID(r), fields); err != nil {
		if errors.Is(err, repo.ErrNotFound) {
			http.Error(w, "not found", http.StatusNotFound)
			return
		}
		http.Error(w, err.Error(), http.StatusInternalServerError)
		return
	}
	w.WriteHeader(http.StatusNoContent)
}

func (h *PantryHandler) delete(w http.ResponseWriter, r *http.Request) {
	id := chi.URLParam(r, "id")
	if err := h.Repo.DeletePantryItem(r.Context(), id, UserID(r)); err != nil {
		if errors.Is(err, repo.ErrNotFound) {
			http.Error(w, "not found", http.StatusNotFound)
			return
		}
		http.Error(w, err.Error(), http.StatusInternalServerError)
		return
	}
	w.WriteHeader(http.StatusNoContent)
}

func (h *PantryHandler) get(w http.ResponseWriter, r *http.Request) {
	id := chi.URLParam(r, "id")
	item, err := h.Repo.GetPantryItem(r.Context(), id, UserID(r))
	if err != nil {
		http.Error(w, err.Error(), http.StatusInternalServerError)
		return
	}
	if item == nil {
		http.Error(w, "not found", http.StatusNotFound)
		return
	}
	writeJSON(w, http.StatusOK, item)
}

type consumeBody struct {
	QtyConsumed float64 `json:"qty_consumed" validate:"gt=0"`
}

func (h *PantryHandler) consume(w http.ResponseWriter, r *http.Request) {
	id := chi.URLParam(r, "id")
	var b consumeBody
	if err := json.NewDecoder(r.Body).Decode(&b); err != nil {
		http.Error(w, "bad json", http.StatusBadRequest)
		return
	}
	if err := v.Struct(&b); err != nil {
		http.Error(w, err.Error(), http.StatusUnprocessableEntity)
		return
	}
	updated, err := h.Repo.ConsumePantryItem(r.Context(), id, UserID(r), b.QtyConsumed)
	if err != nil {
		switch {
		case errors.Is(err, repo.ErrInvalidQty):
			http.Error(w, err.Error(), http.StatusBadRequest)
		case errors.Is(err, repo.ErrInsufficientStock):
			http.Error(w, "insufficient stock or not found", http.StatusConflict)
		default:
			http.Error(w, err.Error(), http.StatusInternalServerError)
		}
		return
	}
	writeJSON(w, http.StatusOK, updated)
}

func (h *PantryHandler) consumption(w http.ResponseWriter, r *http.Request) {
	id := chi.URLParam(r, "id")
	since := time.Time{}
	if s := r.URL.Query().Get("since"); s != "" {
		if t, err := time.Parse(time.RFC3339, s); err == nil {
			since = t
		}
	}
	events, err := h.Repo.ListConsumption(r.Context(), id, UserID(r), since)
	if err != nil {
		http.Error(w, err.Error(), http.StatusInternalServerError)
		return
	}
	writeJSON(w, http.StatusOK, map[string]any{"events": events})
}

func writeJSON(w http.ResponseWriter, status int, payload any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(payload)
}
