package tests

import (
	"crypto/rand"
	"crypto/rsa"
	"encoding/base64"
	"encoding/json"
	"math/big"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"

	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/api"
	"github.com/golang-jwt/jwt/v5"
)

func TestClerkMiddlewareAcceptsValidToken(t *testing.T) {
	priv, err := rsa.GenerateKey(rand.Reader, 2048)
	if err != nil {
		t.Fatal(err)
	}
	jwksJSON, _ := json.Marshal(map[string]any{
		"keys": []map[string]any{{
			"kty": "RSA",
			"kid": "test-kid",
			"use": "sig",
			"alg": "RS256",
			"n":   b64u(priv.PublicKey.N.Bytes()),
			"e":   b64u(big.NewInt(int64(priv.PublicKey.E)).Bytes()),
		}},
	})
	jwks := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write(jwksJSON)
	}))
	defer jwks.Close()

	tok := jwt.NewWithClaims(jwt.SigningMethodRS256, jwt.MapClaims{
		"sub": "user_xyz",
		"iat": time.Now().Unix(),
		"exp": time.Now().Add(time.Hour).Unix(),
	})
	tok.Header["kid"] = "test-kid"
	signed, err := tok.SignedString(priv)
	if err != nil {
		t.Fatal(err)
	}
	mw := api.NewClerkMiddleware(jwks.URL)

	called := false
	h := mw.Verify(http.HandlerFunc(func(_ http.ResponseWriter, r *http.Request) {
		called = true
		if api.UserID(r) != "user_xyz" {
			t.Errorf("UserID=%q", api.UserID(r))
		}
	}))

	req := httptest.NewRequest("GET", "/", nil)
	req.Header.Set("Authorization", "Bearer "+signed)
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	if !called {
		t.Errorf("handler not called, status=%d body=%s", rec.Code, rec.Body.String())
	}
}

func TestClerkMiddlewareRejectsMissingBearer(t *testing.T) {
	mw := api.NewClerkMiddleware("https://example.com/.well-known/jwks.json")
	called := false
	h := mw.Verify(http.HandlerFunc(func(http.ResponseWriter, *http.Request) {
		called = true
	}))
	req := httptest.NewRequest("GET", "/", nil)
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	if called {
		t.Errorf("expected handler NOT to be called")
	}
	if rec.Code != http.StatusUnauthorized {
		t.Errorf("status = %d, want 401", rec.Code)
	}
}

func b64u(b []byte) string {
	return base64.RawURLEncoding.EncodeToString(b)
}
