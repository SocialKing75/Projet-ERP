"""
Horodatage de PDF avec l'API Certigna
Documentation : https://timestamp.dhimyotis.com/api/v1/
"""

import requests
import os
import sys
from pathlib import Path

# ============================================================
# CONFIGURATION — Modifiez ces valeurs avec vos crédentiels
# ============================================================
CERTIGNA_URL = "https://timestamp.dhimyotis.com/api/v1/"
USERNAME = "1c773350"   # Identifiant du crédentiel
PASSWORD = "6a24d5aed842"  # Mot de passe du crédentiel


def horodater_pdf(chemin_pdf: str) -> str:
    """
    Horodate un fichier PDF via l'API Certigna.

    Args:
        chemin_pdf: Chemin vers le fichier PDF à horodater

    Returns:
        Chemin du fichier PDF horodaté

    Raises:
        FileNotFoundError: Si le fichier PDF n'existe pas
        Exception: En cas d'erreur API
    """

    # Vérifier que le fichier existe
    pdf_path = Path(chemin_pdf)
    if not pdf_path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {chemin_pdf}")
    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError(f"Le fichier doit être un PDF : {chemin_pdf}")

    # Définir le nom du fichier de sortie
    output_path = pdf_path.parent / f"{pdf_path.stem}_horodaté.pdf"

    print(f"📄 Fichier source     : {pdf_path}")
    print(f"🕐 Horodatage en cours...")

    # Appel API Certigna
    with open(pdf_path, "rb") as f:
        response = requests.post(
            url=CERTIGNA_URL,
            auth=(USERNAME, PASSWORD),       # Authentification Basic
            files={"file": (pdf_path.name, f, "application/pdf")},
            timeout=30
        )

    # Gérer les codes retour
    if response.status_code == 200:
        # Succès — sauvegarder le PDF horodaté
        with open(output_path, "wb") as f_out:
            f_out.write(response.content)
        print(f"✅ PDF horodaté sauvegardé : {output_path}")
        return str(output_path)

    elif response.status_code == 401:
        raise Exception("❌ Échec d'authentification — vérifiez votre identifiant et mot de passe.")

    elif response.status_code == 402:
        raise Exception("❌ Crédits épuisés — achetez un nouveau pack de jetons sur horodatage.certigna.com.")

    elif response.status_code == 400:
        raise Exception("❌ Requête incorrecte — vérifiez le format du fichier PDF.")

    elif response.status_code == 403:
        raise Exception("❌ Accès interdit — votre compte n'est pas autorisé.")

    else:
        raise Exception(f"❌ Erreur inattendue (code {response.status_code}) : {response.text}")


if __name__ == "__main__":
    # Utilisation en ligne de commande : python certigna_horodatage.py mon_fichier.pdf
    if len(sys.argv) < 2:
        print("Usage : python certigna_horodatage.py <chemin_vers_le_pdf>")
        print("Exemple : python certigna_horodatage.py C:/Documents/contrat.pdf")
        sys.exit(1)

    chemin = sys.argv[1]

    try:
        resultat = horodater_pdf(chemin)
        print(f"\n🎉 Terminé ! Fichier horodaté : {resultat}")
    except Exception as e:
        print(f"\n{e}")
        sys.exit(1)