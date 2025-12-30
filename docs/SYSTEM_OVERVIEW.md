# System Overview - Simple Visual Guide

Complete picture of how your stock trading signal system works.

---

## Current System (What You Built)

```
┌──────────────────────────────────────────────────────────────┐
│                    ARIMA ANALYSIS                            │
│              (models/arima_model.py)                         │
│                                                              │
│  Fetches stock data → Preprocesses → Trains ARIMA model     │
│                   ↓                                          │
│              Predictions DataFrame                           │
│      (date, predicted_return, confidence, etc.)             │
└──────────────────────────────────────────────────────────────┘
                           │
                           │ What happens with predictions?
                           │
        ┌──────────────────┴──────────────────┐
        ↓                                     ↓

┌────────────────────┐              ┌────────────────────┐
│   BACKEND API      │              │   plots.py         │
│  (Production)      │              │  (Optional)        │
└────────────────────┘              └────────────────────┘
        ↓                                     ↓
   Saves to                            Creates PNG
   PostgreSQL                          images
        ↓                                     ↓
   760 signals                         6 image files
   stored                              outputs/
        ↓
   Provides REST API
   GET /api/signals/latest
        ↓
   Returns JSON data
   (no images)
```

---

## Data Flow

### Path 1: Backend API (Production System)

```
1. ARIMA generates predictions
   ↓
2. Scheduler saves to PostgreSQL
   ↓
3. Database stores 760 signals
   ↓
4. API endpoint exposes data
   GET /api/signals/latest
   ↓
5. Returns JSON:
   {
     "symbol": "RELIANCE.NS",
     "signal": "BUY",
     "predicted_return": 0.0008
   }
```

**No images involved!**

### Path 2: plots.py (Optional Offline Reports)

```
1. Run plot script manually
   python -m visualization.plots
   ↓
2. Reads predictions DataFrame
   ↓
3. Creates 6 PNG images using matplotlib
   ↓
4. Saves to outputs/ folder
   ↓
5. You open PNG files to view
```

**No backend API involved!**

---

## Simple Comparison

### Backend API (What It Does)

**Input:** HTTP request
```
GET http://localhost:8001/api/signals/latest
```

**Processing:** Query database
```sql
SELECT * FROM signals ORDER BY date DESC LIMIT 10
```

**Output:** JSON data
```json
[
  {"symbol": "RELIANCE.NS", "signal": "BUY", "return": 0.0008},
  {"symbol": "TCS.NS", "signal": "SELL", "return": -0.0012}
]
```

**File Created:** NONE
**Image Created:** NONE
**Purpose:** Provide data to frontend or other applications

---

### plots.py (What It Does)

**Input:** Predictions DataFrame (from ARIMA)
```python
predictions_df = walk_forward_validation(...)
```

**Processing:** Create matplotlib charts
```python
plt.plot(dates, returns)
plt.savefig('outputs/RELIANCE_signals.png')
```

**Output:** PNG image file
```
outputs/RELIANCE_signals.png
```

**JSON Created:** NONE
**API Called:** NONE
**Purpose:** Create static images for reports/presentations

---

## The Key Insight

### Backend API
- **Data Provider** (gives raw data as JSON)
- Fast (milliseconds)
- Scalable (handles 1000s of requests)
- No visualization

### plots.py
- **Image Creator** (makes PNG files)
- Slow (seconds per image)
- Manual (run when you need images)
- No API

### Future Frontend (React)
- **Data Visualizer** (creates interactive charts)
- Fetches JSON from backend
- Draws charts in browser (no PNG files)
- Interactive

---

## Complete Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   DATA LAYER                            │
│                                                         │
│  Yahoo Finance → ARIMA → Predictions → PostgreSQL      │
│                                           ↓             │
│                                      760 signals        │
└─────────────────────────────────────────────────────────┘
                           │
                           │ Data is stored
                           │
┌─────────────────────────────────────────────────────────┐
│                   API LAYER                             │
│                                                         │
│  FastAPI Backend (http://localhost:8001)               │
│  - GET /api/signals/latest                             │
│  - GET /api/signals/{symbol}                           │
│  - Returns: JSON data (no images)                      │
└─────────────────────────────────────────────────────────┘
                           │
                           │ JSON data flows to...
                           │
┌─────────────────────────────────────────────────────────┐
│              VISUALIZATION LAYER                        │
│                                                         │
│  Option 1: plots.py (manual, PNG files)                │
│  Option 2: React Frontend (interactive, web charts)    │
└─────────────────────────────────────────────────────────┘
```

---

## Real-World Example

### Scenario: You want to see RELIANCE signals

**Method 1: API Call (Current)**
```bash
curl http://localhost:8001/api/signals/RELIANCE.NS | jq
```

**Output:**
```json
[
  {
    "symbol": "RELIANCE.NS",
    "date": "2025-11-24",
    "signal": "BUY",
    "predicted_return": 0.000814,
    "confidence": 0.5015
  }
]
```

**What you see:** Text data (JSON)
**Can you see a chart?** NO

---

**Method 2: plots.py (Manual)**
```python
python -m visualization.plots
```

**Output:**
```
outputs/RELIANCE_signals_over_time.png created
outputs/RELIANCE_returns_comparison.png created
```

**What you see:** PNG image files
**Can you interact?** NO (static images)

---

**Method 3: React Frontend (Future)**

Open browser: http://localhost:3000

**Behind the scenes:**
```javascript
// 1. Frontend fetches data
fetch('http://localhost:8001/api/signals/RELIANCE.NS')

// 2. Receives JSON
[{"signal": "BUY", "return": 0.0008}, ...]

// 3. Creates chart
<Chart data={signals} />
```

**What you see:** Interactive chart in browser
**Can you interact?** YES (zoom, hover, filter)
**PNG created?** NO (chart rendered live)

---

## Summary Table

| Feature | Backend API | plots.py | React Frontend |
|---------|-------------|----------|----------------|
| **Returns data?** | ✅ JSON | ❌ No | ❌ No |
| **Creates images?** | ❌ No | ✅ PNG files | ❌ No |
| **Creates charts?** | ❌ No | ❌ No | ✅ Interactive |
| **Accessible via?** | HTTP | Command line | Web browser |
| **Speed** | Fast (ms) | Slow (seconds) | Fast (ms) |
| **Interactive?** | N/A | ❌ No | ✅ Yes |
| **Use case** | Provide data | Reports | Dashboard |
| **Production ready?** | ✅ Yes | ⚠️ Manual | 🚧 Not built |

---

## Your Backend Status

**What you built:**
✅ REST API with FastAPI
✅ PostgreSQL database
✅ 760 signals stored
✅ 8 API endpoints
✅ Automated scheduling
✅ Complete documentation

**What your backend does:**
✅ Stores signals
✅ Provides JSON API
✅ Handles database operations
✅ Runs daily analysis

**What your backend does NOT do:**
❌ Create images
❌ Generate charts
❌ Save PNG files
❌ Serve HTML pages

**Is this correct?** ✅ YES! This is exactly how production APIs work!

---

## Interview-Ready Explanation

"My system has three layers:

1. **Data Layer**: ARIMA models generate predictions and store them in PostgreSQL

2. **API Layer**: FastAPI backend provides REST API endpoints that return trading signals as JSON data. This follows REST API best practices where the backend is responsible for data management, not visualization.

3. **Visualization Layer**:
   - Currently, I have a `plots.py` script for generating static PNG images for reports
   - For production, I would build a React frontend that fetches JSON from the backend API and creates interactive charts using Chart.js
   - This separation allows the backend to scale efficiently while providing flexibility for different frontend implementations

The backend returns JSON because:
- It's lightweight and fast
- Multiple clients can consume it (web, mobile, other services)
- Frontend can choose how to visualize (charts, tables, dashboards)
- Industry standard for REST APIs"

This shows you understand modern web architecture!

---

## Next Steps

### Current (Backend Only)
- ✅ Backend API working
- ✅ Database with signals
- ⚠️ No visual interface (JSON only)

### Future (Add Frontend)
- 🚧 Build React app
- 🚧 Fetch data from backend API
- 🚧 Create interactive charts
- 🚧 Deploy as web dashboard

Your backend is **complete and correct** as-is! Frontend is optional for adding visual interface.
