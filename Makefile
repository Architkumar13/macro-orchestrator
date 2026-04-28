.PHONY: dev down test lint clean

dev:
	docker-compose up -d mongo
	$(MAKE) -C apps/orchestrator dev &
	$(MAKE) -C apps/inventory dev &
	pnpm dev:web

down:
	docker-compose down

test:
	$(MAKE) -C apps/orchestrator test
	$(MAKE) -C apps/inventory test
	pnpm --filter web test

lint:
	$(MAKE) -C apps/orchestrator lint
	$(MAKE) -C apps/inventory lint
	pnpm lint

clean:
	rm -rf node_modules apps/web/.next apps/orchestrator/.venv apps/inventory/server
