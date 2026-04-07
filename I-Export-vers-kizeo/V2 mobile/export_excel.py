#!/usr/bin/env python3
"""
Export des données Monday vers Excel dans Dropbox
Formate les données avant le push vers Kizeo
"""

import os
import sys
from datetime import datetime
from dotenv import load_dotenv
import json

# Charger le .env du parent
load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

try:
    from openpyxl import Workbook, load_workbook
except ImportError:
    print("Installation de openpyxl...")
    import subprocess
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'openpyxl'])
    from openpyxl import Workbook, load_workbook

try:
    import dropbox
    from dropbox.exceptions import ApiError, AuthError
    from dropbox.files import WriteMode
except ImportError:
    print("Installation de dropbox...")
    import subprocess
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'dropbox'])
    import dropbox
    from dropbox.exceptions import ApiError, AuthError
    from dropbox.files import WriteMode

from push_to_mobile import find_zone_climatique, find_donneur_ordres

# Configuration Dropbox
DROPBOX_TOKEN = os.getenv('DROPBOX_TOKEN')
DROPBOX_REFRESH_TOKEN = os.getenv('DROPBOX_REFRESH_TOKEN')
DROPBOX_APP_KEY = os.getenv('DROPBOX_APP_KEY')
DROPBOX_APP_SECRET = os.getenv('DROPBOX_APP_SECRET')
DROPBOX_EXCEL_PATH = os.getenv('DROPBOX_EXCEL_PATH', '/Export_Monday_Kizeo.xlsx')

# Cache du client Dropbox
_dropbox_client = None


def get_dropbox_client():
    """Obtient un client Dropbox avec refresh automatique du token"""
    global _dropbox_client

    if _dropbox_client is not None:
        return _dropbox_client

    if DROPBOX_REFRESH_TOKEN and DROPBOX_APP_KEY and DROPBOX_APP_SECRET:
        # Utiliser OAuth2 avec refresh token
        _dropbox_client = dropbox.Dropbox(
            oauth2_refresh_token=DROPBOX_REFRESH_TOKEN,
            app_key=DROPBOX_APP_KEY,
            app_secret=DROPBOX_APP_SECRET
        )
        print("  Dropbox: connexion avec refresh token")
    elif DROPBOX_TOKEN:
        # Fallback sur access token direct
        _dropbox_client = dropbox.Dropbox(DROPBOX_TOKEN)
        print("  Dropbox: connexion avec access token")
    else:
        return None

    return _dropbox_client

# Fichier Excel local temporaire
LOCAL_EXCEL_PATH = os.path.join(os.path.dirname(__file__), 'temp_export.xlsx')


def format_site_data(monday_data: dict) -> dict:
    """
    Formate les données du site et du donneur d'ordres selon le format requis:
    - Site: Numéro de département/code postal/VILLE/zone climatique
    - Donneur: Nom/Adresse/CP/Ville/SIREN

    Args:
        monday_data: Données brutes de Monday

    Returns:
        dict avec les données formatées
    """
    formatted = monday_data.copy()

    # === BLOC A14: Site ===
    cp = monday_data.get('cp_site', '')
    ville = monday_data.get('ville_site', '')
    dept = cp[:2] if cp and len(cp) >= 2 else ''

    # Rechercher la zone climatique
    zone_info = find_zone_climatique(dept, cp, ville)
    zone = zone_info.get('zone', '') if zone_info else ''

    formatted['site_formate'] = f"{dept}/{cp}/{ville}/{zone}".upper()
    formatted['zone_climatique'] = zone
    formatted['departement'] = dept
    print(f"  Site formaté: {formatted['site_formate']}")

    # === BLOC A15: Donneur d'ordres ===
    donneur_nom = monday_data.get('donneur_d_ordre', '')
    if donneur_nom:
        donneur_info = find_donneur_ordres(donneur_nom)
        if donneur_info:
            formatted['donneur_adresse'] = donneur_info.get('adresse', '')
            formatted['donneur_cp'] = donneur_info.get('cp', '')
            formatted['donneur_ville'] = donneur_info.get('ville', '')
            formatted['donneur_siren'] = donneur_info.get('siren', '')

            # Format combiné: Nom/Adresse/CP/Ville/SIREN
            formatted['donneur_formate'] = (
                f"{donneur_nom}/{donneur_info.get('adresse', '')}/"
                f"{donneur_info.get('cp', '')}/{donneur_info.get('ville', '')}/"
                f"{donneur_info.get('siren', '')}"
            )
            print(f"  Donneur formaté: {formatted['donneur_formate'][:60]}...")
        else:
            formatted['donneur_formate'] = donneur_nom
            print(f"  ⚠ Donneur non trouvé dans liste: {donneur_nom}")

    return formatted


def create_or_update_excel(data: dict, excel_path: str | None = None) -> str:
    """
    Crée ou met à jour le fichier Excel avec les données

    Args:
        data: Données formatées à ajouter
        excel_path: Chemin du fichier Excel (local)

    Returns:
        Chemin du fichier Excel
    """
    path = excel_path or LOCAL_EXCEL_PATH

    # Charger ou créer le workbook
    if os.path.exists(path):
        wb = load_workbook(path)
        ws = wb.active
        if ws is None:
            ws = wb.create_sheet("Export")
    else:
        wb = Workbook()
        ws = wb.active
        if ws is None:
            ws = wb.create_sheet("Export")
        # Entêtes seulement pour nouveau fichier
        headers = [
            'Date Export', 'Reference Interne',
            'Adresse Site', 'CP Site', 'Ville Site', 'Departement', 'Zone Climatique',
            'Site Formate',
            'Raison Social Beneficiaire', 'Adresse Beneficiaire',
            'CP Beneficiaire', 'Ville Beneficiaire', 'SIREN Beneficiaire',
            'Donneur Ordre', 'Adresse Donneur', 'CP Donneur', 'Ville Donneur', 'SIREN Donneur',
            'Donneur Formate',
            'Numero Facture', 'FOS', 'Entreprise Travaux', 'Bureau Etudes'
        ]
        ws.append(headers)

    # Ajouter la ligne de données en position 2 (après les entêtes)
    row_data = [
        datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        data.get('reference_interne', ''),
        data.get('adresse_site', ''),
        data.get('cp_site', ''),
        data.get('ville_site', ''),
        data.get('departement', ''),
        data.get('zone_climatique', ''),
        data.get('site_formate', ''),
        data.get('raison_social_beneficiaire', ''),
        data.get('adresse_beneficiaire', ''),
        data.get('cp_beneficiaire', ''),
        data.get('ville_beneficiaire', ''),
        data.get('siren_beneficiaire', ''),
        data.get('donneur_d_ordre', ''),
        data.get('donneur_adresse', ''),
        data.get('donneur_cp', ''),
        data.get('donneur_ville', ''),
        data.get('donneur_siren', ''),
        data.get('donneur_formate', ''),
        data.get('numero_de_facture', ''),
        data.get('fos', ''),
        data.get('entreprise_travaux', ''),
        data.get('bureau_etudes', '')
    ]
    ws.insert_rows(2)
    for col_idx, value in enumerate(row_data, 1):
        ws.cell(row=2, column=col_idx, value=value)

    wb.save(path)
    print(f"  Excel mis à jour: {path}")

    return path


def upload_to_dropbox(local_path: str, dropbox_path: str | None = None) -> bool:
    """
    Upload le fichier Excel vers Dropbox

    Args:
        local_path: Chemin du fichier local
        dropbox_path: Chemin dans Dropbox

    Returns:
        True si succès
    """
    dbx = get_dropbox_client()
    if not dbx:
        print("  ⚠ Dropbox non configuré, upload ignoré")
        return False

    path = dropbox_path or DROPBOX_EXCEL_PATH

    try:
        with open(local_path, 'rb') as f:
            dbx.files_upload(
                f.read(),
                path,
                mode=WriteMode.overwrite
            )

        print(f"  ✓ Uploadé vers Dropbox: {path}")
        return True

    except (ApiError, AuthError) as e:
        print(f"  ✗ Erreur Dropbox: {e}")
        return False


def download_from_dropbox(dropbox_path: str | None = None, local_path: str | None = None) -> bool:
    """
    Télécharge le fichier Excel depuis Dropbox

    Args:
        dropbox_path: Chemin dans Dropbox
        local_path: Chemin local de destination

    Returns:
        True si succès
    """
    dbx = get_dropbox_client()
    if not dbx:
        print("  ⚠ Dropbox non configuré")
        return False

    dbx_path = dropbox_path or DROPBOX_EXCEL_PATH
    local = local_path or LOCAL_EXCEL_PATH

    try:
        dbx.files_download_to_file(local, dbx_path)
        print(f"  ✓ Téléchargé depuis Dropbox: {dbx_path}")
        return True

    except ApiError as e:
        if e.error.is_path() and e.error.get_path().is_not_found():
            print("  Fichier non trouvé dans Dropbox, création nouveau")
            return False
        print(f"  ✗ Erreur Dropbox: {e}")
        return False
    except AuthError as e:
        print(f"  ✗ Erreur auth Dropbox: {e}")
        return False


def export_to_excel_dropbox(monday_data: dict) -> dict:
    """
    Pipeline complet: formate, sauvegarde Excel, upload Dropbox

    Args:
        monday_data: Données brutes de Monday

    Returns:
        Données formatées avec zone climatique
    """
    print("\n=== Export vers Excel/Dropbox ===")

    # 1. Formater les données (ajoute zone climatique)
    formatted_data = format_site_data(monday_data)

    # 2. Télécharger l'Excel existant depuis Dropbox (si existe)
    download_from_dropbox()

    # 3. Mettre à jour l'Excel local
    excel_path = create_or_update_excel(formatted_data)

    # 3.1. Créer un fichier JSON avec les données formatées
    json_path = excel_path.replace('.xlsx', '.json')
    with open(json_path, 'w', encoding='utf-8') as json_file:
        json.dump(formatted_data, json_file, ensure_ascii=False, indent=4)
    print(f"Fichier JSON créé : {json_path}")

    # 4. Upload vers Dropbox
    upload_to_dropbox(excel_path)

    return formatted_data


def test_export():
    """Test avec des données exemple"""
    test_data = {
        'adresse_site': '12 RUE DE RIVOLI',
        'cp_site': '75001',
        'ville_site': 'PARIS',
        'nom_du_site': 'SITE TEST',
        'raison_social_beneficiaire': 'SOCIETE TEST',
        'siren_beneficiaire': '123456789',
        'reference_interne': 'REF-TEST-001',
        'donneur_d_ordre': 'ACE ENERGIE',
    }

    print("=== Test Export Excel/Dropbox ===")
    result = export_to_excel_dropbox(test_data)
    print(f"\nRésultat: {result}")


if __name__ == '__main__':
    test_export()
