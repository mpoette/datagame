"""
Point d'entrée WSGI pour O2switch / OVH via Passenger.

Remplacez <user> par votre nom d'utilisateur cPanel.
Configurez via cPanel → Python App → application.
"""
import sys
import os

# Chemin vers le répertoire du projet sur le serveur
# A adapter selon votre hébergement
APP_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP_ROOT)

# Activer le virtualenv
VENV_PATH = os.path.join(APP_ROOT, '..', 'virtualenv', 'medical_ds_games', 'lib',
                         'python3.11', 'site-packages')
sys.path.insert(0, os.path.normpath(VENV_PATH))

# Utiliser les settings de production
os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings.production'

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
