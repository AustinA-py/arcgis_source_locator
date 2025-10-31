# ArcGIS Source Locator

A Flask web application that connects to ArcGIS Online (AGOL) organizations and provides an interface to explore feature layers and their associated services.

## Features

- Connect to AGOL using user credentials
- List all feature services in an organization
- Display feature layers within each service
- Show layer details including geometry type and feature count
- Clean, responsive web interface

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

1. Enter your AGOL credentials on the home page
2. Click "Connect" to authenticate
3. Once connected, click "Load Feature Layers" on the dashboard
4. Browse through your organization's feature services and layers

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