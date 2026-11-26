# Instructions

## Quick Start

### 1. Install dependencies
```
pip install -r requirements.txt
```

### 2. Run the API
```
uvicorn app.main:app --reload
```

The server starts at **http://localhost:8000**.

### 3. Verify it works
Open in a browser:
- **Calculator UI**: http://localhost:8000/
- **Swagger docs** (try every endpoint): http://localhost:8000/docs
- **Health check**: http://localhost:8000/health
- **History**: http://localhost:8000/history

## Run Tests
```
python -m pytest tests/ -v
```

Expected: **28 passed**.

## Docker

### Build the image
```
docker build -t calculator-api .
```

### Run the container
```
docker run -p 8000:8000 calculator-api
```

Then open http://localhost:8000/docs and http://localhost:8000/

### Check image size
```
docker images | findstr calculator-api
```

### Run with docker-compose
```
docker-compose up --build
```

## Push to GitHub

Make sure you are authenticated with GitHub first:
```
git config --global credential.helper manager-core
```

Then push (you may be prompted for a [Personal Access Token](https://github.com/settings/tokens) with `repo` scope):
```
git push -u origin master
```

## Endpoints

| Method | Path | Body | Description |
|--------|------|------|-------------|
| GET | `/health` | — | Returns `{"status": "ok"}` |
| POST | `/add` | `{"a": 2, "b": 3}` | Addition |
| POST | `/subtract` | `{"a": 10, "b": 3}` | Subtraction |
| POST | `/multiply` | `{"a": 4, "b": 5}` | Multiplication |
| POST | `/divide` | `{"a": 10, "b": 2}` | Division (400 on zero divisor) |
| POST | `/power` | `{"a": 2, "b": 10}` | Exponentiation |
| POST | `/calculate` | `{"expression": "2 + 3 * 4"}` | Safe expression parser (no eval) |
| GET | `/history` | — | Last 20 calculations |
