IMAGE_NAME = fcolista/alpine-package-monitor
TAG ?= latest

# Build the Docker image
build:
	docker build -t $(IMAGE_NAME):$(TAG) .

# Push the Docker image to Docker Hub
push:
	docker push $(IMAGE_NAME):$(TAG)

# Tag the Docker image with a version
tag:
ifndef VERSION
	$(error VERSION is not set. Please provide a version tag.)
endif
	docker tag $(IMAGE_NAME):$(TAG) $(IMAGE_NAME):$(VERSION)

# Build, tag, and push the Docker image with a version
build-tag-push: build tag push
