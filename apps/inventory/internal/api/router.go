package api

import (
	"net/http"

	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/domain"
	"github.com/go-chi/chi/v5"
	"github.com/go-chi/chi/v5/middleware"
)

func NewRouter(repo domain.Repository, clerkJWKSURL string) http.Handler {
	r := chi.NewRouter()
	r.Use(middleware.Logger, middleware.Recoverer, middleware.RequestID)

	r.Get("/healthz", func(w http.ResponseWriter, _ *http.Request) {
		_, _ = w.Write([]byte(`{"status":"ok"}`))
	})
	r.Get("/readyz", func(w http.ResponseWriter, _ *http.Request) {
		_, _ = w.Write([]byte(`{"status":"ready"}`))
	})

	mw := NewClerkMiddleware(clerkJWKSURL)
	h := &PantryHandler{Repo: repo}
	r.Route("/api/v1/pantry", func(r chi.Router) {
		r.Use(mw.Verify)
		r.Mount("/", h.Routes())
	})
	return r
}
