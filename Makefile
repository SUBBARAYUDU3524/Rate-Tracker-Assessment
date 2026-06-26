.PHONY: up down seed test logs migrate api-shell

up:
	docker compose up --build

down:
	docker compose down

migrate:
	docker compose run --rm api python manage.py migrate

seed:
	docker compose run --rm api python manage.py seed_data

test:
	docker compose run --rm api pytest

logs:
	docker compose logs -f api celery celery-beat frontend

api-shell:
	docker compose run --rm api python manage.py shell
