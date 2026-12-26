#!/usr/bin/env sh
set -eu
exec gunicorn --config gunicorn_config.py wsgi:app
