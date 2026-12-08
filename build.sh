#!/usr/bin/env bash
set -o errexit

python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate
python manage.py shell -c "from django.contrib.auth import get_user_model; U=get_user_model(); u,created=U.objects.get_or_create(username='admin', defaults={'email':'admin@smart-greenhouse.local','is_staff':True,'is_superuser':True}); u.email='admin@smart-greenhouse.local'; u.is_staff=True; u.is_superuser=True; u.set_password('Greenhouse2026'); u.save(); print('Demo account ready')"
