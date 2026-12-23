#!/usr/bin/env bash

set -o errexit

python -m pip install --upgrade pip
python -m pip install -r requirements.txt

python webapp/manage.py collectstatic --noinput
python webapp/manage.py migrate