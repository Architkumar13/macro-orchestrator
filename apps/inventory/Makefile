.PHONY: dev test lint build clean

dev:
	go run ./cmd/server

test:
	go test -race -v ./...

lint:
	go vet ./...
	test -z "$$(gofmt -l . | tee /dev/stderr)"

build:
	go build -o server ./cmd/server

clean:
	rm -f server coverage.out
