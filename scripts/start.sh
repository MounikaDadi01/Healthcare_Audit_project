#!/bin/bash
set -e

cd /home/opc/MounikaDadi

echo "Starting Healthcare Compliance Audit Tool..."

# Start backend
source backend/venv/bin/activate
uvicorn backend.main:app --host 0.0.0.0 --port 8030 &
BACKEND_PID=$!
echo "Backend started on port 8030 (PID: $BACKEND_PID)"

# Start frontend
cd /home/opc/MounikaDadi/frontend
npm run dev -- --host 0.0.0.0 --port 3030 &
FRONTEND_PID=$!
echo "Frontend started on port 3030 (PID: $FRONTEND_PID)"

echo ""
echo "Application running:"
echo "  Frontend: http://localhost:3030"
echo "  Backend:  http://localhost:8030"
echo "  API Docs: http://localhost:8030/docs"
echo ""
echo "Press Ctrl+C to stop"

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null" EXIT
wait
