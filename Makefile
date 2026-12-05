
IMAGE_NAME ?= fcolista/alpine-package-monitor
TAG ?= latest

.PHONY: build push tag build-tag-push release test lint format install dev-install

# Build the Docker image
build:
	docker build -t $(IMAGE_NAME):$(TAG) .

# Push the Docker image
push:
	docker push $(IMAGE_NAME):$(TAG)

# Tag the image with VERSION
tag:
ifndef VERSION
	$(error VERSION is not set. Usage: make tag VERSION=1.2.3)
endif
	docker tag $(IMAGE_NAME):$(TAG) $(IMAGE_NAME):$(VERSION)

# Build, tag and push the versioned image
build-tag-push:
ifndef VERSION
	$(error VERSION is not set. Usage: make build-tag-push VERSION=1.2.3)
endif
	$(MAKE) build TAG=$(VERSION)
	$(MAKE) push TAG=$(VERSION)

# Create and publish a Git release
release:
ifndef VERSION
	$(error VERSION is not set. Usage: make release VERSION=1.2.3)
endif
	@sed -i 's/^version = ".*"/version = "$(VERSION)"/' pyproject.toml
	git add pyproject.toml
	git commit -m "chore: release v$(VERSION)"
	git tag "v$(VERSION)"
	git push origin main --tags

# Run the test suite
test:
	python -m pytest tests/

# Run linter
lint:
	ruff check alpine_package_monitor tests

# Format code
format:
	ruff format alpine_package_monitor tests

# Install in development mode
dev-install:
	pip install -e ".[dev]"

# Install production dependencies
install:
	pip install -e .

