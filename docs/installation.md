# Installation

## Requirements

- Python 3.10+
- `pandas`
- `numpy`
- `pyodbc`
- `scipy`

## Install runtime dependencies

```bash
python -m pip install -r requirements.txt
```

## Install documentation dependencies

The project uses MkDocs with the Material theme for documentation.

```bash
python -m pip install mkdocs-material
```

## Serve the docs locally

```bash
mkdocs serve
```

Open `http://127.0.0.1:8000` in your browser to view the documentation.

## Build static site

```bash
mkdocs build
```
