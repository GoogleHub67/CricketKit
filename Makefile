# CricketKit cross-platform developer commands.
# Requires GNU Make. OS selects the Python 3.11 launcher automatically.

.DEFAULT_GOAL := help

ifeq ($(OS),Windows_NT)
PYTHON ?= py -3.11
PLATFORM := Windows
else
PYTHON ?= python3.11
UNAME_S := $(shell uname -s 2>/dev/null || echo Unknown)
ifeq ($(UNAME_S),Darwin)
PLATFORM := macOS
else ifeq ($(UNAME_S),Linux)
PLATFORM := Linux
else
PLATFORM := $(UNAME_S)
endif
endif

SCALA_CLI ?= scala-cli
FLUTTER ?= flutter
DOCKER ?= docker

.PHONY: help info check run python-run hub-run hub-analyze hub-test test test-python test-scala test-rust test-typescript docker-build docker-test clean

help:
	@echo CricketKit commands (detected platform: $(PLATFORM))
	@echo   make check             Check local development tools
	@echo   make run               Run the Scala desktop scorer
	@echo   make python-run        Run the Python desktop scorer
	@echo   make hub-run           Run the Flutter companion app
	@echo   make test              Run Python, Scala, Rust and TypeScript checks
	@echo   make hub-test          Analyze and test Flutter Hub
	@echo   make docker-build      Build the headless development image
	@echo   make docker-test       Run Python and Scala checks in Docker
	@echo   make clean             Remove generated build/cache directories

info:
	@echo Detected platform: $(PLATFORM)
	@$(PYTHON) --version

check:
	@$(PYTHON) --version
	@$(SCALA_CLI) version
	@echo Tool check complete for $(PLATFORM).

run:
	@$(PYTHON) -c "import cricketkit.bridge" || (echo Python 3.11 or the cricketkit package is unavailable. && exit 1)
	@$(SCALA_CLI) run scala --main-class cricketkit.CricketKitApp

python-run:
	@$(PYTHON) -m cricketkit.app

hub-run:
	@cd hub && $(FLUTTER) pub get && $(FLUTTER) run

hub-analyze:
	@cd hub && $(FLUTTER) pub get && $(FLUTTER) analyze --no-fatal-infos

hub-test:
	@cd hub && $(FLUTTER) pub get && $(FLUTTER) analyze --no-fatal-infos && $(FLUTTER) test

test: test-python test-scala test-rust test-typescript

test-python:
	@$(PYTHON) -m pytest

test-scala:
	@$(SCALA_CLI) compile scala
	@$(SCALA_CLI) test scala

test-rust:
	@cd rust && cargo test

test-typescript:
	@npx --yes --package typescript tsc --noEmit -p typescript/tsconfig.json

docker-build:
	@$(DOCKER) build -t cricketkit-dev .

docker-test: docker-build
	@$(DOCKER) run --rm cricketkit-dev

clean:
	@$(PYTHON) -c "import pathlib, shutil; roots=['.pytest_cache','__pycache__','cricketkit/__pycache__','tests/__pycache__','scala/.scala-build','scala/.bsp','target','hub/build']; [shutil.rmtree(p, ignore_errors=True) for p in roots]"
