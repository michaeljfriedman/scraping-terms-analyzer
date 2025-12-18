# Scraping Terms Analyzer API

## Overview
A FastAPI web application for analyzing scraping terms of use of a website.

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
│   └── util/
│       └── util.py      # Utility functions for scraping terms analysis
```

## Endpoints
- `POST /v1/analyze-scraping-terms` - Analyze scraping terms (empty business logic)

## Running the Application
```bash
python main.py
```
The server runs on port 5000.

## Environment Variables
- `LOG_LEVEL` - Logging level (default: INFO)
- `OPENAI_API_KEY` - OpenAI API key for GPT calls

