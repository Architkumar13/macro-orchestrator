package main

import (
	"context"
	"errors"
	"log/slog"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"

	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/api"
	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/config"
	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/cron"
	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/repo"
	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/webhook"
	cron3 "github.com/robfig/cron/v3"
	"go.mongodb.org/mongo-driver/mongo"
	"go.mongodb.org/mongo-driver/mongo/options"
)

func main() {
	logger := slog.New(slog.NewJSONHandler(os.Stdout, nil))
	slog.SetDefault(logger)

	cfg, err := config.Load()
	if err != nil {
		logger.Error("config.load_failed", "err", err)
		os.Exit(1)
	}

	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()

	mongoCli, err := mongo.Connect(ctx, options.Client().ApplyURI(cfg.MongoURI))
	if err != nil {
		logger.Error("mongo.connect_failed", "err", err)
		os.Exit(1)
	}
	db := mongoCli.Database(cfg.MongoDB)
	repository := repo.NewMongoRepo(db)

	webhookCli := webhook.NewClient(cfg.OrchestratorURL, cfg.WebhookSecret)
	scanner := cron.NewThresholdScanner(repository, webhookCli, 24*time.Hour)

	c := cron3.New()
	if _, err := c.AddFunc("5 * * * *", func() {
		tickCtx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
		defer cancel()
		scanner.Tick(tickCtx)
	}); err != nil {
		logger.Error("cron.add_failed", "err", err)
		os.Exit(1)
	}
	c.Start()
	defer c.Stop()

	server := &http.Server{
		Addr:              ":" + cfg.Port,
		Handler:           api.NewRouter(repository, cfg.ClerkJWKSURL, cfg.WebURL),
		ReadHeaderTimeout: 5 * time.Second,
	}
	go func() {
		logger.Info("inventory.starting", "port", cfg.Port)
		if err := server.ListenAndServe(); err != nil && !errors.Is(err, http.ErrServerClosed) {
			logger.Error("http.serve_failed", "err", err)
			os.Exit(1)
		}
	}()
	<-ctx.Done()
	shutdownCtx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	_ = server.Shutdown(shutdownCtx)
	_ = mongoCli.Disconnect(shutdownCtx)
}
