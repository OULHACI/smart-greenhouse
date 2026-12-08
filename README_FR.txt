SMART GREENHOUSE — VERSION FULL-STACK (DJANGO + SQLITE + MQTT)
================================================================

ARCHITECTURE
- Front-end : HTML5, CSS3 et JavaScript natif.
- Backend : Python 3 + Django (API REST simple).
- Base de données : SQLite (fichier db.sqlite3, créé automatiquement).
- Messagerie IoT : MQTT via Mosquitto.
- Client MQTT Python : Paho-MQTT.
- Simulation : script Python qui publie les mesures et reçoit les commandes.

IMPORTANT
Ceci est une simulation logicielle pour projet académique. Aucun capteur ou
actionneur physique n'est connecté. Le broker MQTT doit être démarré séparément.

INSTALLATION (Windows)
1. Installer Python 3.11 ou plus récent.
2. Installer Mosquitto MQTT Broker (application officielle Eclipse Mosquitto).
3. Extraire le ZIP.
4. Ouvrir un terminal dans le dossier Smart_Greenhouse.
5. Créer un environnement et installer les dépendances :

   py -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt

6. Démarrer Mosquitto dans un premier terminal :
   mosquitto -c mosquitto\mosquitto.conf -v

   Si la commande mosquitto n'est pas reconnue, ajouter le dossier d'installation
   de Mosquitto au PATH ou lancer mosquitto.exe avec le chemin du fichier config.

7. Dans un deuxième terminal, initialiser la base et lancer Django :
   py manage.py migrate
   py manage.py runserver

8. Dans un troisième terminal, lancer l'écoute MQTT du backend :
   py -m monitor.mqtt_worker

9. Dans un quatrième terminal, lancer le contrôleur automatique :
   py -m monitor.controller

10. Dans un cinquième terminal, lancer la simulation des capteurs :
    py -m monitor.simulator

11. Ouvrir dans le navigateur :
    http://127.0.0.1:8000

ORDRE DE DÉMARRAGE
Mosquitto -> Django -> MQTT worker -> Controller -> Simulator -> Navigateur.

RÔLE DU CONTRÔLEUR (monitor/controller.py)
Le contrôleur écoute les mesures MQTT et applique automatiquement :
- température > 15°C : ventilateur HIGH ; < 15°C : OFF
- humidité < 65% : humidificateur ON ; > 70% : OFF
- niveau d'eau < 10 cm : arroseur ON ; >= 20 cm : OFF
- énergie solaire < 80 Wh : lumière ON ; > 120 Wh : OFF
Dans les intervalles intermédiaires, il conserve le dernier état.
Les commandes manuelles ON/OFF/HIGH et le mode AUTO sont aussi pris en charge.
Les états sont publiés sur greenhouse/devices/<device>/state et sauvegardés
dans SQLite via le modèle Device.

TOPICS MQTT
- greenhouse/sensors/temperature
- greenhouse/sensors/humidity
- greenhouse/sensors/water_level
- greenhouse/sensors/solar_energy
- greenhouse/devices/<device>/command
- greenhouse/devices/<device>/state

RÈGLES AUTOMATIQUES À IMPLÉMENTER/ÉTENDRE
Ce starter envoie les ordres manuels par MQTT. Les règles automatiques peuvent
être ajoutées dans un contrôleur Python abonné aux mesures :
- température > 15°C : ventilateur HIGH ; < 15°C : OFF
- humidité < 65% : humidificateur ON ; > 70% : OFF
- niveau d'eau < 10 cm : arroseur ON ; >= 20 cm : OFF
- énergie solaire < 80 Wh : lumière ON ; > 120 Wh : OFF
Les zones intermédiaires restent indéterminées / conservent l'état précédent.

LIMITES ET SÉCURITÉ
- Configuration locale de développement uniquement.
- Le broker de démonstration autorise les connexions anonymes sur localhost.
- Ne pas exposer ce broker ou Django directement sur Internet en l'état.
- Pour une vraie installation, configurer authentification MQTT, TLS, secrets,
  DEBUG=False, ALLOWED_HOSTS, sauvegardes et contrôle d'accès.
