# Quick Start Guide - Place Verification API

## ⚡ 5-Minute Setup

### Step 1: Install Dependencies

Open PowerShell/Command Prompt in `c:\Users\manis\Downloads\code` and run:

```bash
pip install -r requirements.txt
```

**Expected output:** Packages installed successfully (FastAPI, Uvicorn, Pandas, Requests, etc.)

### Step 2: Start the FastAPI Server

From the same directory, run:

```bash
python app.py
```

**Expected output:**
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete
```

The server is now running on `http://localhost:8000`

### Step 3: Open the Frontend

Open your web browser and go to:
```
http://localhost:8000/static/index.html
```

You should see the **Geo-Trust Pipeline** dashboard with:
- 📊 **Dashboard** tab (selected by default)
- 🗺️ **Map** tab
- 💬 **Chat/XAI** tab

### Step 4: Verify a Place

1. Scroll down on the Dashboard to the **"🔍 Verify a Place"** section
2. Enter a place name: `Wild Honey At Bugis`
3. Click the **Verify** button
4. Review the detailed verification result:
   - ✅ Overall verdict
   - 📊 Confidence score
   - 🗂️ OSM dataset status
   - 🌐 Real-world source confirmations

### Step 5: View Dataset Statistics

Below the verification form, you'll see:
- **Total POIs** in the OSM dataset
- **Column fill rates** showing data quality
- **Category distribution** of places

---

## 🎯 Key Features

### ✅ Place Verification
Verify if a place exists across multiple trusted sources:
- OpenStreetMap (OSM)
- Singapore's OneMap API
- StreetDirectory database
- Chope restaurants
- NEA licensed establishments
- Tourist attractions database

### 📊 Dashboard Insights
- OSM dataset overview
- Data completeness analysis per column
- Category distribution charts
- Verification logs

### 🔄 Intelligent Matching
- Fuzzy text matching (tolerates spelling variations)
- Token-based analysis (handles word order)
- Multi-source consensus scoring
- Four-category verdicts with confidence scores

---

## 📝 Example Workflows

### Workflow 1: Single Place Verification
```
1. Open Dashboard
2. Scroll to "Verify a Place"
3. Type: "Marina Bay Sands"
4. Click Verify
5. Review verdict and confidence score
6. Check which sources confirm the place
```

### Workflow 2: Dataset Exploration
```
1. Open Dashboard
2. Review "Total POIs" card
3. Check "OSM Dataset Columns" section
4. Identify low-fill columns that may need cleanup
5. View "Category Distribution" for data breakdown
```

---

## 🔧 Troubleshooting

| Problem | Solution |
|---------|----------|
| `ModuleNotFoundError: No module named 'fastapi'` | Run `pip install -r requirements.txt` |
| `Connection refused on localhost:8000` | Ensure `python app.py` is still running |
| `CSV file not found` | Check dataset paths in `app.py`, lines 28-31 |
| `API returns 500 error` | Check terminal for error messages; verify CSV files exist |
| Blank dashboard | Wait 5-10 seconds for datasets to load (first time only) |

---

## 📚 API Endpoints Reference

All endpoints return JSON. No authentication required.

### Dashboard
- `GET /api/dashboard/dataset` - Get dataset statistics
- `GET /api/dashboard/logs` - Get verification logs

### Verification
- `POST /api/verify-place?query=<name>` - Verify a place

### System
- `GET /api/health` - Check API status
- `GET /` - API root endpoint

---

## 💡 Tips & Tricks

✨ **Quick Verification:**
- Use full place names for best results
- Include neighborhood/area if location is ambiguous
- Examples: "Marina Bay Sands", "Changi Airport Terminal 3"

📊 **Dataset Insights:**
- Columns with <50% fill rate may need data cleaning
- Check category distribution to find data gaps
- Use browser's "Inspect" tool to view raw JSON responses

🔍 **Understanding Verdicts:**
- **Green (Present in both)**: Strong evidence in OSM and real sources
- **Yellow (Missing in OSM)**: Place exists in real world but not in OSM
- **Orange (Closed in real world)**: In OSM but not confirmed in real sources
- **Red (Not found)**: Insufficient evidence anywhere

---

## 🚀 Next Steps

After the quick start:

1. **Explore More Places**: Try verifying different place types
2. **Integrate with Your Apps**: Use the REST API endpoints
3. **Extend the System**: Add new data sources via `app.py`
4. **Review Logs**: Check verification history to find patterns

---

## 📖 Full Documentation

See [README.md](README.md) for:
- Detailed API documentation
- Project structure
- Data sources information
- Performance notes
- Future enhancements
- Troubleshooting guide

---

## ✋ Stop the Server

To stop the FastAPI server, press **Ctrl+C** in the PowerShell/terminal window where it's running.

---

**Ready?** Start with Step 1 above! 🎉
