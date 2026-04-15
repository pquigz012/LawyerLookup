#!/bin/bash

echo "Starting LawyerLookup..."

# Start FastAPI backend
cd /home/pquigley/law_library
uvicorn api:app --port 8000 &
echo "✓ Backend running on port 8000"

# Start React frontend
cd /home/pquigley/law_library/frontend
npm start &
echo "✓ Frontend running on port 3000"

echo ""
echo "LawyerLookup is live at http://localhost:3000"
