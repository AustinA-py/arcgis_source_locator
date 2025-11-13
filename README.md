# ArcGIS Source Locator

A Flask web application that connects to ArcGIS Online (AGOL) organizations and provides an interface to explore feature layers and their associated services.

## Features

- Connect to AGOL using user credentials
- List all feature services in an organization
- Display feature layers within each service
- Show layer details including geometry type and feature count
- **NEW: Discover consuming applications** - Find which Web Maps, Dashboards, Experience Builder apps, Story Maps, and Web Mapping Applications consume a specific layer
- Filter layers by service owner, tags, and geometry type
- Filter consuming applications by type
- Clean, responsive web interface with Bootstrap 5

## Setup

1. **Clone and navigate to the project:**
   ```bash
   cd c:\localGitProjects\arcgis_source_locator
   ```

2. **Create a virtual environment:**
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables:**
   ```bash
   copy .env.example .env
   ```
   Edit `.env` and add your secret key.

5. **Run the application:**
   ```bash
   python app.py
   ```

6. **Open your browser and go to:**
   ```
   http://localhost:5000
   ```

## Usage

### Browsing Layers
1. Enter your AGOL credentials on the home page
2. Click "Connect" to authenticate
3. Once connected, click "Load Feature Layers" on the dashboard
4. Browse through your organization's feature services and layers
5. Use the filter options to narrow down layers by:
   - Service owner
   - Tags
   - Geometry type (Point, Line, Polygon, Table, etc.)

### Finding Consuming Applications
1. From the dashboard, locate the feature layer you want to investigate
2. Click the **"Uses"** button on the layer card
3. A modal will open and automatically search for consuming applications
4. The search will find all applications that reference this layer:
   - **Web Maps** - Traditional web maps
   - **Dashboards** - ArcGIS Dashboards
   - **Web Experience** - Experience Builder applications
   - **Story Maps** - Story Map applications
   - **Web Mapping Applications** - Classic web applications
5. Use the type filter to show only specific application types
6. Click **"View Item"** on any result to open the application in your browser

## Project Structure

```
arcgis_source_locator/
├── app.py                 # Main Flask application
├── services/              # Business logic
│   └── agol_service.py   # ArcGIS Online service wrapper
├── utils/                 # Utility functions
│   └── logger.py         # Logging configuration
├── templates/             # HTML templates
│   ├── base.html
│   ├── index.html
│   └── dashboard.html
├── static/                # Static assets
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── app.js
├── logs/                  # Application logs
├── requirements.txt       # Python dependencies
├── .env.example          # Environment variables template
├── .gitignore           # Git ignore rules
└── README.md            # This file
```

## How It Works: Consuming Applications Feature

### Discovery Process
The application searches through your organization for consuming applications by:

1. **Web Maps**: Checks `operationalLayers` and `baseMap.baseMapLayers` for layer references
2. **Dashboards**: Analyzes dashboard widgets to find referenced items and their data sources
3. **Experience Builder Apps**: Inspects `dataSources` to find:
   - Direct `FEATURE_SERVICE` references to the layer
   - `WEB_MAP` references that consume the layer (recursive checking)
4. **Story Maps**: Walks through story resources and sub-items to find layer consumption
5. **Web Mapping Applications**: Checks web map references and search configuration sources

### Smart Matching
The application intelligently matches layers even when applications reference:
- The exact layer URL (e.g., `https://service.com/FeatureServer/0`)
- The container feature service URL (e.g., `https://service.com/FeatureServer`)
- Layer URLs within nested applications and map references

## Security Notes

- This is a development setup. For production:
  - Use proper session management
  - Implement secure credential storage
  - Add HTTPS
  - Use environment variables for all secrets
  - Implement proper error handling

## Dependencies

- **Flask**: Web framework
- **Flask-WTF**: Form handling and CSRF protection
- **ArcGIS API for Python**: AGOL integration
- **Bootstrap 5**: UI framework