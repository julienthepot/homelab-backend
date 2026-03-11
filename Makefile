.PHONY: build push run stop clean login help pull logs

# Configuration
DOCKER_IMAGE ?= backend-api
DOCKER_TAG ?= latest
DOCKER_REGISTRY_HOST ?= nexus.home.arpa
DOCKER_REPOSITORY_PATH ?= homelab-docker
DOCKER_CONTAINER_NAME ?= backend-api-local
DOCKER_PORT ?= 8000

# Full image name
FULL_IMAGE_NAME = $(DOCKER_REGISTRY_HOST)/$(DOCKER_REPOSITORY_PATH)/$(DOCKER_IMAGE):$(DOCKER_TAG)

build:
	@echo "Building Docker image: $(FULL_IMAGE_NAME)"
	docker build -t $(FULL_IMAGE_NAME) .

push: build
	@echo "Pushing Docker image to Nexus: $(FULL_IMAGE_NAME)"
	docker push $(FULL_IMAGE_NAME)

login:
	@echo "Logging into Docker registry: $(DOCKER_REGISTRY_HOST)"
	@docker login $(DOCKER_REGISTRY_HOST)

pull:
	@echo "Pulling Docker image from Nexus: $(FULL_IMAGE_NAME)"
	docker pull $(FULL_IMAGE_NAME)

run: stop
	@echo "Running Docker container: $(DOCKER_CONTAINER_NAME)"
	docker run -d \
		--name $(DOCKER_CONTAINER_NAME) \
		-p $(DOCKER_PORT):8000 \
		$(FULL_IMAGE_NAME)
	@echo "Container running on http://localhost:$(DOCKER_PORT)"

stop:
	@echo "Stopping and removing container: $(DOCKER_CONTAINER_NAME)"
	@docker stop $(DOCKER_CONTAINER_NAME) 2>/dev/null || true
	@docker rm $(DOCKER_CONTAINER_NAME) 2>/dev/null || true

clean: stop
	@echo "Removing Docker image: $(FULL_IMAGE_NAME)"
	@docker rmi $(FULL_IMAGE_NAME) 2>/dev/null || true

logs:
	@docker logs -f $(DOCKER_CONTAINER_NAME)

help:
	@echo "Available targets:"
	@echo "  make build       - Build Docker image"
	@echo "  make push        - Build and push Docker image to Nexus"
	@echo "  make login       - Login to Docker registry"
	@echo "  make pull        - Pull Docker image from Nexus"
	@echo "  make run         - Run Docker container locally (port $(DOCKER_PORT))"
	@echo "  make stop        - Stop and remove running container"
	@echo "  make logs        - Show container logs"
	@echo "  make clean       - Remove Docker image and container"
	@echo ""
	@echo "Variables:"
	@echo "  DOCKER_IMAGE           = $(DOCKER_IMAGE)"
	@echo "  DOCKER_TAG             = $(DOCKER_TAG)"
	@echo "  DOCKER_REGISTRY_HOST   = $(DOCKER_REGISTRY_HOST)"
	@echo "  DOCKER_REPOSITORY_PATH = $(DOCKER_REPOSITORY_PATH)"
	@echo "  DOCKER_PORT            = $(DOCKER_PORT)"