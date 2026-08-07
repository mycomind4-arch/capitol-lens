.PHONY: install backend frontend seed scrape dev clean

install:
	cd backend && pip install -r requirements.txt
	cd frontend && npm install

backend:
	cd backend && uvicorn app.main:app --reload --port 8000

frontend:
	cd frontend && npm run dev

seed:
	cd scripts && python seed_data.py

scrape:
	cd scripts && python run_scraper.py --source all

dev:
	@echo "Starting backend and frontend in parallel..."
	@make backend &
	@make frontend

clean:
	rm -rf backend/data/*.db frontend/node_modules backend/__pycache__
