#!/usr/bin/env python3
"""
Push Monday data to Kizeo Mobile via Push API
"""

import os
import sys
import requests
from datetime import datetime
from dotenv import load_dotenv

# Charger le .env du parent
load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

KIZEO_API_URL = os.getenv('KIZEO_API_URL', 'https://forms.kizeo.com/rest/v3')
KIZEO_TOKEN = os.getenv('KIZEO_TOKEN')
KIZEO_FORM_ID = os.getenv('KIZEO_FORM_ID')
KIZEO_RECIPIENT_USER_ID = os.getenv('KIZEO_RECIPIENT_USER_ID')

# IDs des listes Kizeo
DONNEUR_ORDRES_LIST_ID = '300528'
VILLES_LIST_ID = '298720'

# Cache pour les listes
_donneur_ordres_cache = None
_entreprise_travaux_cache = None
_bureau_etudes_cache = None
_villes_cache = None
_clients_list_cache = None  # Cache brut de la liste complète


def _get_column_value(columns: list, index: int) -> str:
    """Extrait la valeur d'une colonne de façon sécurisée"""
    if len(columns) <= index:
        return ''
    return columns[index].split(':')[0]


def _parse_client_item(item: str, prefix: str, idx: int) -> dict | None:
    """
    Parse un item de liste client Kizeo

    Returns:
        dict avec les infos parsées ou None si parsing échoué
    """
    if not item.startswith(prefix):
        return None

    parts = item.split('\\')
    if len(parts) < 2:
        return None

    columns = parts[-1].split('|')
    name = _get_column_value(columns, 0)
    if not name:
        return None

    path = "\\".join(parts[:-1]) + "\\" + name

    return {
        'path': path,
        'nom': name,
        'adresse': _get_column_value(columns, 1),
        'cp': _get_column_value(columns, 2),
        'ville': _get_column_value(columns, 3),
        'siren': _get_column_value(columns, 9),
        'qualification': _get_column_value(columns, 5),
        'type_qualification': _get_column_value(columns, 6),
        'index': idx,
        'raw': item
    }


def get_donneur_ordres_list():
    """Récupère la liste des donneurs d'ordres depuis Kizeo avec toutes les infos"""
    global _donneur_ordres_cache

    if _donneur_ordres_cache is not None:
        return _donneur_ordres_cache

    url = f"{KIZEO_API_URL}/lists/{DONNEUR_ORDRES_LIST_ID}"
    headers = {'Authorization': KIZEO_TOKEN}

    response = requests.get(url, headers=headers)
    response.raise_for_status()

    data = response.json()
    items = data.get('list', {}).get('items', [])

    donneurs = {}
    for idx, item in enumerate(items):
        parsed = _parse_client_item(item, "Donneur d'ordres:", idx)
        if parsed:
            donneurs[parsed['nom'].upper()] = parsed

    _donneur_ordres_cache = donneurs
    return donneurs


def find_donneur_ordres(name: str) -> dict | None:
    """
    Trouve les infos complètes du donneur d'ordres par son nom

    Returns:
        dict avec path, nom, adresse, cp, ville, siren ou None
    """
    if not name:
        return None

    donneurs = get_donneur_ordres_list()
    name_upper = name.upper().strip()

    # Recherche exacte
    if name_upper in donneurs:
        return donneurs[name_upper]

    # Recherche partielle
    for donneur_name, data in donneurs.items():
        if name_upper in donneur_name or donneur_name in name_upper:
            return data

    return None


def get_clients_list():
    """Récupère la liste complète Base de données clients depuis Kizeo (cache)"""
    global _clients_list_cache

    if _clients_list_cache is not None:
        return _clients_list_cache

    url = f"{KIZEO_API_URL}/lists/{DONNEUR_ORDRES_LIST_ID}"
    headers = {'Authorization': KIZEO_TOKEN}

    response = requests.get(url, headers=headers)
    response.raise_for_status()

    data = response.json()
    _clients_list_cache = data.get('list', {}).get('items', [])
    return _clients_list_cache


def get_entreprise_travaux_list():
    """Récupère la liste des entreprises ayant réalisé les travaux"""
    global _entreprise_travaux_cache

    if _entreprise_travaux_cache is not None:
        return _entreprise_travaux_cache

    items = get_clients_list()

    entreprises = {}
    for idx, item in enumerate(items):
        parsed = _parse_client_item(item, "Entreprise ayant réalisée les travaux:", idx)
        if parsed:
            entreprises[parsed['nom'].upper()] = parsed

    _entreprise_travaux_cache = entreprises
    return entreprises


def find_entreprise_travaux(name: str) -> dict | None:
    """Trouve les infos complètes de l'entreprise travaux par son nom"""
    if not name:
        return None

    entreprises = get_entreprise_travaux_list()
    name_upper = name.upper().strip()

    if name_upper in entreprises:
        return entreprises[name_upper]

    for ent_name, data in entreprises.items():
        if name_upper in ent_name or ent_name in name_upper:
            return data

    return None


def get_bureau_etudes_list():
    """Récupère la liste des bureaux d'études"""
    global _bureau_etudes_cache

    if _bureau_etudes_cache is not None:
        return _bureau_etudes_cache

    items = get_clients_list()

    bureaux = {}
    for idx, item in enumerate(items):
        parsed = _parse_client_item(item, "Bureau d'étude:", idx)
        if parsed:
            bureaux[parsed['nom'].upper()] = parsed

    _bureau_etudes_cache = bureaux
    return bureaux


def find_bureau_etudes(name: str) -> dict | None:
    """Trouve les infos complètes du bureau d'études par son nom"""
    if not name:
        return None

    bureaux = get_bureau_etudes_list()
    name_upper = name.upper().strip()

    if name_upper in bureaux:
        return bureaux[name_upper]

    for bureau_name, data in bureaux.items():
        if name_upper in bureau_name or bureau_name in name_upper:
            return data

    return None


def _parse_ville_item(item: str) -> tuple | None:
    """
    Parse un item de liste Villes

    Returns:
        tuple (key, data_dict) ou None si parsing échoué
    """
    parts = item.split('\\')
    if len(parts) < 3:
        return None

    dept = parts[0].split(':')[0]
    cp = parts[1].split(':')[0]
    ville_part = parts[2]
    ville = ville_part.split('|')[0].split(':')[0]

    if not all([dept, cp, ville]):
        return None

    columns = ville_part.split('|')
    zone = _get_column_value(columns, 2) or None

    key = f"{dept}/{cp}/{ville}".upper()
    data = {
        'path': f"{dept}\\{cp}\\{ville}",
        'zone': zone,
        'dept': dept,
        'cp': cp,
        'ville': ville
    }
    return key, data


def get_villes_list():
    """Récupère la liste des villes depuis Kizeo"""
    global _villes_cache

    if _villes_cache is not None:
        return _villes_cache

    url = f"{KIZEO_API_URL}/lists/{VILLES_LIST_ID}"
    headers = {'Authorization': KIZEO_TOKEN}

    response = requests.get(url, headers=headers)
    response.raise_for_status()

    data = response.json()
    items = data.get('list', {}).get('items', [])

    villes = {}
    for item in items:
        parsed = _parse_ville_item(item)
        if parsed:
            key, ville_data = parsed
            villes[key] = ville_data

    _villes_cache = villes
    return villes


def find_zone_climatique(dept: str, cp: str, ville: str) -> dict | None:
    """
    Trouve la zone climatique pour une ville

    Args:
        dept: Numéro de département (ex: "75")
        cp: Code postal (ex: "75001")
        ville: Nom de la ville (ex: "PARIS")

    Returns:
        dict avec 'zone' et 'path', ou None si non trouvé
    """
    if not all([dept, cp, ville]):
        return None

    villes = get_villes_list()

    # Normaliser la recherche
    key = f"{dept}/{cp}/{ville}".upper()

    # Recherche exacte
    if key in villes:
        return villes[key]

    # Recherche par CP + ville seulement
    for k, v in villes.items():
        if f"/{cp}/{ville}".upper() in k.upper():
            return v

    # Recherche par ville seulement (moins précis)
    ville_upper = ville.upper()
    for k, v in villes.items():
        if ville_upper in k:
            return v

    return None


# Mapping Monday columns -> Kizeo field IDs
# Les IDs correspondent aux champs du formulaire Kizeo
FIELD_MAPPING = {
    # Lieu d'intervention
    'adresse_site': 'n_et_rue_du_lieu_d_interventi',  # N° et rue du lieu d'intervention V2
    'cp_site': 'cp_ville_d_intervention',              # CP ville d'intervention
    'ville_site': 'ville_d_intervention',              # Ville d'intervention
    'nom_du_site': 'nom_du_site_beneficiaire',         # Nom du site bénéficiaire

    # Bénéficiaire
    'raison_social_beneficiaire': 'raison_social_beneficaire',  # Raison social bénéficaire
    'adresse_beneficiaire': 'n_et_rue_beneficiaire',            # N° et rue bénéficiaire
    'cp_beneficiaire': 'cp_beneficiaire',                       # CP bénéficiaire
    'ville_beneficiaire': 'ville_beneficiaire',                 # Ville bénéficiaire
    'siren_beneficiaire': 'siren_beneficiaire',                 # SIREN bénéficiaire

    # Références
    'reference_interne': 'reference_interne',          # Référence interne
    'numero_de_facture': 'reference_de_la_facture',    # Référence de la facture

    # Donneur d'ordres (Bloc A15)
    'donneur_d_ordre': 'donneur_d_ordres1',            # Donneur d'ordres

    # Entreprise travaux (Bloc A16)
    'entreprise_travaux': 'entreprise_ayant_realisee_les',  # Entreprise ayant réalisée les travaux

    # Bureau d'études (Bloc A17)
    'bureau_etudes': 'bureau_d_etudes_ayant_realise',  # Bureau d'études

    # Zone climatique (calculée automatiquement)
    'zone_climatique': 'zone_climatique',              # Zone climatique

    # FOS
    'fos': 'type_de_controle1',
}

# Champs spéciaux nécessitant un traitement liste externe
SPECIAL_LIST_FIELDS = {
    'donneur_d_ordre': ("Donneur d'ordres", find_donneur_ordres),
    'entreprise_travaux': ("Entreprise ayant réalisée les travaux", find_entreprise_travaux),
    'bureau_etudes': ("Bureau d'étude", find_bureau_etudes),
}


def _process_list_field(monday_col: str, value: str) -> tuple:
    """
    Traite un champ de type liste externe

    Returns:
        (list_value, info_dict) ou (value, None) si non trouvé
    """
    if monday_col not in SPECIAL_LIST_FIELDS:
        return value, None

    category, find_func = SPECIAL_LIST_FIELDS[monday_col]
    info = find_func(value)

    if info:
        list_value = f"{category}\\{info['nom']}"
        return list_value, info
    return value, None


def _process_ville_field(monday_col: str, value: str, monday_data: dict) -> tuple:
    """
    Traite un champ ville avec lookup dans la liste Villes

    Returns:
        (path_value, zone_info) ou (value, None) si non trouvé
    """
    cp_field = 'cp_site' if monday_col == 'ville_site' else 'cp_beneficiaire'
    cp = monday_data.get(cp_field, '')
    dept = cp[:2] if cp else ''

    zone_info = find_zone_climatique(dept, cp, value)
    if zone_info:
        return zone_info['path'], zone_info
    return value, None


def _fill_reference_fields(kizeo_fields: dict, info: dict, field_mapping: dict):
    """Remplit les champs référence depuis les infos de la liste"""
    for key, kizeo_field in field_mapping.items():
        value = info.get(key, '')
        if value:
            kizeo_fields[kizeo_field] = {'value': value}


def get_form_fields():
    """Récupère les champs du formulaire Kizeo"""
    url = f"{KIZEO_API_URL}/forms/{KIZEO_FORM_ID}"
    headers = {'Authorization': KIZEO_TOKEN}

    response = requests.get(url, headers=headers)
    response.raise_for_status()

    form = response.json().get('form', {})
    fields = form.get('fields', {})

    print(f"Formulaire: {form.get('name')}")
    print(f"Nombre de champs: {len(fields)}")
    print("\nChamps disponibles:")

    for field_id, field_data in fields.items():
        if isinstance(field_data, dict):
            caption = field_data.get('caption', field_id)
        else:
            caption = str(field_data)
        print(f"  - {caption} (ID: {field_id})")

    return fields


def _validate_config(recipient_user_id: str | None = None) -> str:
    """Valide la configuration et retourne le recipient"""
    if not KIZEO_TOKEN:
        raise ValueError("KIZEO_TOKEN manquant dans .env")
    if not KIZEO_FORM_ID:
        raise ValueError("KIZEO_FORM_ID manquant dans .env")
    recipient = recipient_user_id or KIZEO_RECIPIENT_USER_ID
    if not recipient:
        raise ValueError("recipient_user_id manquant")
    return recipient


def _process_field(monday_col: str, value: str, monday_data: dict) -> tuple:
    """
    Traite un champ et retourne (kizeo_value, info_dict ou None)
    """
    # Champs liste externe (donneur, entreprise, bureau)
    if monday_col in SPECIAL_LIST_FIELDS:
        list_value, info = _process_list_field(monday_col, value)
        label = SPECIAL_LIST_FIELDS[monday_col][0]
        if info:
            print(f"  {label}: {list_value}")
        else:
            print(f"  ⚠ {label} (non trouvé): {value}")
        return {'value': list_value}, info

    # Champs ville (liste Villes)
    if monday_col in ('ville_site', 'ville_beneficiaire'):
        path_value, zone_info = _process_ville_field(monday_col, value, monday_data)
        label = "Ville intervention" if monday_col == 'ville_site' else "Ville bénéficiaire"
        if zone_info:
            print(f"  {label}: {path_value}")
        else:
            print(f"  ⚠ {label} (non trouvée): {value}")
        return {'value': path_value}, zone_info

    # Champ standard
    return {'value': str(value)}, None


def _add_reference_fields(kizeo_fields: dict, infos: dict):
    """Ajoute les champs référence pour donneur, entreprise et bureau"""
    # Donneur d'ordres (Bloc A15)
    if infos.get('donneur'):
        info = infos['donneur']
        mapping = {
            'adresse': 'adresse_donneur_d_ordres',
            'cp': 'cp_donneur_d_ordres',
            'ville': 'ville_donneur_d_ordres',
            'siren': 'siren_donneur_d_ordres'
        }
        _fill_reference_fields(kizeo_fields, info, mapping)
        print(f"    Adresse: {info.get('adresse', '')} | CP/Ville: {info.get('cp', '')} {info.get('ville', '')} | SIREN: {info.get('siren', '')}")

    # Entreprise travaux (Bloc A16)
    if infos.get('entreprise'):
        info = infos['entreprise']
        mapping = {
            'adresse': 'adresse_entreprise_ayant_real',
            'cp': 'cp_entreprise_ayant_realisee_',
            'ville': 'ville_entreprise_ayant_realis',
            'siren': 'siren_entreprise_ayant_realis'
        }
        _fill_reference_fields(kizeo_fields, info, mapping)
        print(f"    Adresse: {info.get('adresse', '')} | CP/Ville: {info.get('cp', '')} {info.get('ville', '')} | SIREN: {info.get('siren', '')}")

    # Bureau d'études (Bloc A17)
    if infos.get('bureau'):
        info = infos['bureau']
        mapping = {
            'adresse': 'adresse_be',
            'cp': 'cp_be',
            'ville': 'ville_be',
            'siren': 'siren_be',
            'qualification': 'qualification_opqibi',
            'type_qualification': 'type_de_qualification'
        }
        _fill_reference_fields(kizeo_fields, info, mapping)
        print(f"    Adresse: {info.get('adresse', '')} | Qualification: {info.get('qualification', '')} / {info.get('type_qualification', '')}")


def _send_to_kizeo(kizeo_fields: dict, recipient: str) -> dict:
    """Envoie les données à l'API Kizeo Push"""
    payload = {
        'recipient_user_id': int(recipient),
        'fields': kizeo_fields
    }

    print("\nEnvoi vers Kizeo Mobile:")
    print(f"  Formulaire: {KIZEO_FORM_ID}")
    print(f"  Destinataire: {recipient}")
    print(f"  Champs: {len(kizeo_fields)}")

    url = f"{KIZEO_API_URL}/forms/{KIZEO_FORM_ID}/push"
    headers = {'Authorization': KIZEO_TOKEN, 'Content-Type': 'application/json'}

    response = requests.post(url, json=payload, headers=headers)
    print(f"  Status: {response.status_code}")

    if response.status_code == 200:
        result = response.json()
        print(f"  ✓ Push réussi! Data ID: {result.get('data', {}).get('id')}")
        return result

    print(f"  ✗ Erreur: {response.text}")
    response.raise_for_status()
    return {}


def push_to_mobile(monday_data: dict, recipient_user_id: str | None = None):
    """
    Pousse les données vers Kizeo Mobile

    Args:
        monday_data: Dictionnaire avec les données Monday
        recipient_user_id: ID de l'utilisateur Kizeo destinataire (optionnel)

    Returns:
        dict: Réponse de l'API Kizeo
    """
    recipient = _validate_config(recipient_user_id)

    kizeo_fields = {}
    infos = {'donneur': None, 'entreprise': None, 'bureau': None}

    # Traiter chaque champ du mapping
    for monday_col, kizeo_field_id in FIELD_MAPPING.items():
        value = monday_data.get(monday_col)
        if not value:
            continue

        field_value, info = _process_field(monday_col, value, monday_data)
        kizeo_fields[kizeo_field_id] = field_value

        # Stocker les infos pour les champs référence
        if monday_col == 'donneur_d_ordre':
            infos['donneur'] = info
        elif monday_col == 'entreprise_travaux':
            infos['entreprise'] = info
        elif monday_col == 'bureau_etudes':
            infos['bureau'] = info
        elif monday_col == 'ville_site' and info and info.get('zone'):
            kizeo_fields['zone_climatique'] = {'value': info['zone']}
            print(f"  Zone climatique: {info['zone']}")

    # Ajouter les champs référence
    _add_reference_fields(kizeo_fields, infos)

    # Valeur par défaut: "Le rendez-vous est-il pris ?" = NON
    kizeo_fields['le_rendez_vous_est_il_pris_'] = {'value': 'NON'}

    # Date de création
    kizeo_fields['date_de_creation_de_la_prise_'] = {'value': datetime.now().strftime('%d/%m/%Y')}

    return _send_to_kizeo(kizeo_fields, recipient)


def test_push():
    """Test avec des données exemple"""
    test_data = {
        'adresse_site': '12 RUE DES RUES',
        'ville_site': 'PARIS',
        'nom_du_site': 'VILLA TEST',
        'raison_social_beneficiaire': 'SOCIETE TEST',
        'siren_beneficiaire': '123456789',
        'reference_interne': 'REF-001',
    }

    print("=== Test Push Kizeo Mobile ===")
    result = push_to_mobile(test_data)
    return result


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--fields':
        # Lister les champs du formulaire
        get_form_fields()
    else:
        # Test push
        test_push()
