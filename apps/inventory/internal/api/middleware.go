package api

import (
	"context"
	"net/http"
	"strings"
	"sync"
	"time"

	"github.com/MicahParks/keyfunc/v3"
	"github.com/golang-jwt/jwt/v5"
)

type ctxKey string

const userKey ctxKey = "userID"

// JWKS cache TTL — Clerk rotates keys infrequently, hourly refresh is plenty.
const jwksTTL = time.Hour

type ClerkMiddleware struct {
	jwksURL string
	mu      sync.Mutex
	kf      keyfunc.Keyfunc
	loaded  time.Time
}

func NewClerkMiddleware(jwksURL string) *ClerkMiddleware {
	return &ClerkMiddleware{jwksURL: jwksURL}
}

func (m *ClerkMiddleware) keyfunc(ctx context.Context) (keyfunc.Keyfunc, error) {
	m.mu.Lock()
	defer m.mu.Unlock()
	if m.kf != nil && time.Since(m.loaded) < jwksTTL {
		return m.kf, nil
	}
	kf, err := keyfunc.NewDefaultCtx(ctx, []string{m.jwksURL})
	if err != nil {
		return nil, err
	}
	m.kf = kf
	m.loaded = time.Now()
	return kf, nil
}

func (m *ClerkMiddleware) Verify(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		auth := r.Header.Get("Authorization")
		if !strings.HasPrefix(auth, "Bearer ") {
			http.Error(w, "missing Bearer token", http.StatusUnauthorized)
			return
		}
		token := strings.TrimPrefix(auth, "Bearer ")
		kf, err := m.keyfunc(r.Context())
		if err != nil {
			http.Error(w, "jwks unavailable", http.StatusInternalServerError)
			return
		}
		parsed, err := jwt.Parse(token, kf.Keyfunc)
		if err != nil || !parsed.Valid {
			http.Error(w, "invalid token", http.StatusUnauthorized)
			return
		}
		claims, ok := parsed.Claims.(jwt.MapClaims)
		if !ok {
			http.Error(w, "invalid claims", http.StatusUnauthorized)
			return
		}
		sub, _ := claims["sub"].(string)
		if sub == "" {
			http.Error(w, "missing sub", http.StatusUnauthorized)
			return
		}
		ctx := context.WithValue(r.Context(), userKey, sub)
		next.ServeHTTP(w, r.WithContext(ctx))
	})
}

func UserID(r *http.Request) string {
	v, _ := r.Context().Value(userKey).(string)
	return v
}
