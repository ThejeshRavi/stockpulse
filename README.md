# StockPulse

An end-to-end containerized stock market analytics platform.

## Technology Stack

- Python
- FastAPI
- React.js
- PostgreSQL
- Redis
- Docker Compose
- Nginx
- GitHub Actions
- AWS

## Current Implementation

- PostgreSQL database infrastructure
- Redis caching infrastructure
- Database schema and initialization
- Docker networking
- Persistent volumes
- Container health checks

## Getting Started

1. Clone the repository.
2. Copy .env.example to .env.
3. Configure a secure database password.
4. Run docker compose up -d --wait.
5. Verify using docker compose ps.

## React Frontend Dashboard

A responsive stock market analytics dashboard
built using React, Vite and Recharts.

### Features

- Market overview and stock watchlist
- Interactive stock selection
- Historical stock price charts
- Moving averages and technical indicators
- Market performance visualization
- Automatic data refresh every 30 seconds
- Nginx API forwarding
- Multi-stage Docker build
- Responsive dark-mode interface

## Disclaimer

This project is for educational purposes.
Simulated prices do not represent actual market data.