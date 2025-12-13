# Scraping Terms Analyzer API

## Overview
A FastAPI web application for analyzing scraping terms. Currently a skeleton application with empty business logic.

## Project Structure
```
├── main.py              # Application entry point
├── src/
│   ├── __init__.py
│   ├── main.py          # FastAPI app configuration
│   ├── logging_config.py # Logging setup
│   ├── models.py        # Pydantic request/response models
│   └── routes/
│       ├── __init__.py
│       └── analyze.py   # Analyze scraping terms endpoint
```

## Endpoints
- `GET /health` - Health check endpoint
- `POST /v1/analyze-scraping-terms` - Analyze scraping terms (empty business logic)

## Running the Application
```bash
python main.py
```
The server runs on port 5000.

## Environment Variables
- `LOG_LEVEL` - Logging level (default: INFO)

## Recent Changes
- 2025-12-13: Initial skeleton setup with logging and analyze-scraping-terms endpoint
