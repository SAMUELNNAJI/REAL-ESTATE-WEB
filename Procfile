web: gunicorn norvel_backend.wsgi --workers 2 --threads 4 --worker-class gthread --log-file -
release: python manage.py migrate --no-input
