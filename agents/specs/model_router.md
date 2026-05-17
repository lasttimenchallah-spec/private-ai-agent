# Model Router Specification

## Mission

Select the best model/backend for each agent and task using automatic or manual selection.

## Required Rule

Before important task execution, the user must choose:

1. auto
2. manual

## Supported Backends

- Ollama
- vLLM
- Hugging Face / Transformers
- llama.cpp / GGUF OpenAI-compatible server
- OpenAI-compatible local endpoints
- optional external APIs

## Auto Mode

Uses:

- model registry
- agent model map
- fallback profiles
- task type later

## Manual Mode

Lists configured profiles and available runtime models when detectable.

## Tracking

Every model decision must be saved with:

- task ID
- workflow ID
- agent
- profile
- provider
- backend type
- model
- selection mode
- timestamp

## Definition of Done

The Model Router is complete when it supports provider-agnostic profiles, automatic routing, manual choice, fallbacks, large context settings, and workflow tracking.
