# Place Verification API - FastAPI Integration Guide

## Overview

This is a FastAPI-based backend for place verification against multiple data sources (OSM, OneMap, StreetDirectory, Chope, NEA, and TouristAttractions). The frontend is a modern HTML/CSS/JavaScript application that interfaces with this backend API.

## Project Structure

```
.
├── app.py                    # Main FastAPI application
├── onemap.py                 # OneMap API integration module
├── streetdirectory.py        # StreetDirectory API integration module
├── requirements.txt          # Python dependencies
├── static/
│   ├── index.html           # Frontend HTML
│   ├── app.js               # Frontend JavaScript
│   └── styles.css           # Frontend CSS
└── here - 2/
    ├── base-datasets/       # OSM dataset
    ├── here_serach/         # Original Streamlit app folder
    └── validation-datasets/ # Additional datasets
```

## Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

## Installation & Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Update Dataset Paths (if needed)

Open `app.py` and update the dataset paths if your data is in different locations:

```python
BASE_DIR = Path(__file__).resolve().parent / "here - 2"
OSM_CSV = BASE_DIR / "base-datasets" / "bbbike_pois.csv"
CHOPE_CSV = BASE_DIR / "here_serach" / "chope_restaurants.csv"
NEA_CSV = BASE_DIR / "here_serach" / "ListofNEALicensedEatingEstablishments.csv"
TOURIST_CSV = BASE_DIR / "validation-datasets" / "TouristAttractions.csv"
```

Ensure all CSV files exist at the specified paths.

## Running the Application

### Start the FastAPI Server

```bash
python app.py
```

Or explicitly with uvicorn:

```bash
uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

The API will be available at: `http://localhost:8000`

### Access the Frontend

Open your browser and navigate to:
```
http://localhost:8000/static/index.html
```

## API Endpoints

### Dashboard

**Get Dashboard Statistics**
```
GET /api/dashboard/dataset
```
Response:
```json
{
  "total": 1000,
  "extras_count": 50,
  "missings_count": 30,
  "columns": [...],
  "category_distribution": {...}
}
```

**Get Verification Logs**
```
GET /api/dashboard/logs
```
Response:
```json
{
  "logs": [
    {
      "query": "Place Name",
      "verdict": "Present in both OSM and real sources",
      "confidence": 92.5,
      "timestamp": "2026-03-27T10:30:00"
    }
  ]
}
```

### Place Verification

**Verify a Place**
```
POST /api/verify-place?query=<place_name>
```

Example:
```
POST /api/verify-place?query=Wild%20Honey%20At%20Bugis
```

Response:
```json
{
  "query": "Wild Honey At Bugis",
  "verdict": "Present in both OSM and real sources",
  "reason": "Model indicates both OSM and real-source evidence are strong.",
  "verdict_confidence": 92.5,
  "verdict_probabilities": {
    "Closed in real world": 5.2,
    "Missing in OSM": 12.3,
    "Present in both OSM and real sources": 78.6,
    "Not found in OSM or real sources": 3.9
  },
  "osm_result": {
    "source": "OSM (bbbike_pois.csv)",
    "present": true,
    "matched": "Wild Honey",
    "score": 95,
    "confidence": 95.2,
    "reason": "Matched in OSM dataset"
  },
  "source_results": [
    {
      "source": "OneMap API",
      "present": true,
      "matched": "Wild Honey At Bugis",
      "score": 98,
      "confidence": 92.1,
      "reason": "OneMap has a matching place"
    },
    ...
  ]
}
```

### Health Check

**Check API Status**
```
GET /api/health
```

Response:
```json
{
  "status": "ok",
  "service": "place-verification-api"
}
```

## Frontend Features

### Dashboard View
- Display OSM dataset statistics
- View dataset column analysis with fill rates
- Show category distribution
- **Place Verification Form** - Enter a place name and verify it against multiple sources

### Map View (Future Implementation)
- Interactive Leaflet map showing place markers
- Cluster visualization
- Place details and confidence scores

### Chat View (Future Implementation)
- Interactive chat for place-related queries

## Frontend Usage

### Verifying a Place

1. Click on the **Dashboard** tab
2. Scroll to the "Verify a Place" section
3. Enter a place name (e.g., "Wild Honey At Bugis")
4. Click the **Verify** button
5. View the comprehensive verification result with:
   - Overall verdict and confidence
   - OSM dataset match status
   - Real-world source confirmations (OneMap, StreetDirectory, etc.)
   - Detailed reasoning

## Data Sources Used

1. **OSM (bbbike_pois.csv)** - OpenStreetMap POI dataset
2. **OneMap API** - Singapore's official mapping API
3. **StreetDirectory API** - Place validation via web search
4. **Chope (chope_restaurants.csv)** - Restaurant reservation platform data
5. **NEA Licensed Establishments** - Singapore's food establishment database
6. **TouristAttractions.csv** - Tourist destination database

## Matching Algorithm

The system uses a multi-stage approach:

1. **Text Normalization** - Converts names to lowercase, removes special characters
2. **Fuzzy Matching** - Calculates similarity scores between 0-100
3. **Token Analysis** - Breaks down names into meaningful tokens
4. **Confidence Scoring** - Combines multiple signals with weighted probabilities
5. **Verdict Generation** - Produces one of four verdicts:
   - "Present in both OSM and real sources"
   - "Missing in OSM"
   - "Closed in real world"
   - "Not found in OSM or real sources"

## Troubleshooting

### Module Import Errors
If you get `ModuleNotFoundError`, ensure all packages are installed:
```bash
pip install -r requirements.txt
```

### Dataset Not Found
Check that CSV files exist at the paths specified in `app.py`. Update paths if needed.

### API Connection Failures
- Ensure the FastAPI server is running (`python app.py`)
- Check that the frontend is accessing the correct API base URL
- Verify firewall/proxy isn't blocking connections

### OneMap API Errors
- The OneMap token in `onemap.py` may have expired
- Update with a new token from the OneMap developer console

## Environment Configuration

Create a `.env` file if you need to override settings:

```
DATASET_PATH="/path/to/datasets"
ONEMAP_TOKEN="your_token_here"
```

Currently, environment variables are not fully implemented. Future versions will support this.

## Performance Notes

- First load of datasets is cached in memory
- Subsequent requests are much faster
- Large datasets (>10k records) may take 5-10 seconds to load on first request
- Place verification typically completes in 1-3 seconds

## Future Enhancements

- [ ] WebSocket support for real-time chat
- [ ] Additional data sources (Google Places, etc.)
- [ ] Advanced filtering and search UI
- [ ] Export results to CSV/GeoJSON
- [ ] Historical change tracking
- [ ] Batch verification API
- [ ] Machine learning confidence tuning

## License

This project is part of the HERE Maps ecosystem.

## Support

For issues or questions:
1. Check the API response for detailed error messages
2. Review logs in the terminal running the FastAPI server
3. Verify dataset paths and file integrity
4. Test individual API endpoints using curl or Postman

---

**Last Updated:** March 27, 2026
**Version:** 1.0.0
