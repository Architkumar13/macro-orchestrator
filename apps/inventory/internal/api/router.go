package api

import (
	"net/http"

	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/domain"
	"github.com/go-chi/chi/v5"
	"github.com/go-chi/chi/v5/middleware"
	"github.com/go-chi/cors"
)

func NewRouter(repo domain.Repository, clerkJWKSURL, webURL string) http.Handler {
	r := chi.NewRouter()
	r.Use(middleware.Logger, middleware.Recoverer, middleware.RequestID)
	r.Use(cors.Handler(cors.Options{
		AllowedOrigins:   []string{webURL},
		AllowedMethods:   []string{"GET", "POST", "PATCH", "DELETE", "OPTIONS"},
		AllowedHeaders:   []string{"Authorization", "Content-Type"},
		AllowCredentials: true,
		MaxAge:           300,
	}))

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
