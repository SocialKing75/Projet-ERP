/**
 * Service pour appeler l'API Monday.com
 * Récupère les données complètes d'un item
 */

const logger = require('./logger');

class MondayService {
  constructor() {
    this.apiUrl = 'https://api.monday.com/v2';
    this.token = process.env.MONDAY_API_TOKEN;
  }

  /**
   * Récupère toutes les colonnes d'un item Monday
   * @param {number} itemId - ID de l'item (pulseId)
   */
  async getItemData(itemId) {
    if (!this.token) {
      logger.error('MONDAY_API_TOKEN non configuré');
      return null;
    }

    const query = `
      query {
        items(ids: [${itemId}]) {
          id
          name
          column_values {
            id
            text
            column {
              title
            }
          }
        }
      }
    `;

    try {
      const response = await fetch(this.apiUrl, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': this.token,
          'API-Version': '2024-01'
        },
        body: JSON.stringify({ query })
      });

      const data = await response.json();

      if (data.errors) {
        logger.error('Erreur API Monday', { errors: data.errors });
        return null;
      }

      if (!data.data?.items?.[0]) {
        logger.warn('Item non trouvé dans Monday', { itemId });
        return null;
      }

      const item = data.data.items[0];
      const columns = {};

      // Parser les colonnes
      for (const col of item.column_values) {
        // Utiliser le titre de la colonne comme clé
        const title = col.column?.title || col.id;
        columns[title] = col.text || '';

        // Log pour debug
        logger.info(`Colonne Monday: "${title}" = "${col.text}"`);
      }

      logger.info('Données item récupérées', {
        itemId,
        itemName: item.name,
        colonnes: Object.keys(columns)
      });

      return {
        id: item.id,
        name: item.name,
        columns
      };

    } catch (error) {
      logger.error('Erreur appel API Monday', { error: error.message });
      return null;
    }
  }

  /**
   * Extrait les données d'inspection depuis les colonnes Monday
   */
  extractInspectionData(columns) {
    const data = {};

    for (const [title, value] of Object.entries(columns)) {
      const titleLower = title.toLowerCase().trim();

      // DATE Inspection
      if (titleLower.includes('date')) {
        data.dateInspection = value;
      }
      // ADRESSE
      if (titleLower === 'adresse' || titleLower.includes('adresse')) {
        data.adresse = value;
      }
      // TYPE DE CONTROLE (Plus spécifique)
      if (titleLower === 'type de contrôle' || titleLower === 'type de controle' || (titleLower.includes('type') && titleLower.includes('contr'))) {
        data.typeControle = value;
      }
      // E-mail
      if (titleLower === 'e-mail' || titleLower === 'email' || titleLower === 'mail') {
        data.email = value;
      }
      // heure RDV
      if (titleLower.includes('heure')) {
        data.heureRDV = value;
      }
      // INSCEPTEUR
      if (titleLower.includes('inscepteur') || titleLower.includes('inspecteur')) {
        data.inspecteur = value;
      }
    }

    // Vérifier les champs obligatoires (Retrait du CP)
    const requiredFields = [
      { key: 'email', label: 'E-mail' },
      { key: 'dateInspection', label: "Date d'inspection" },
      { key: 'adresse', label: 'Adresse' },
      { key: 'typeControle', label: 'Type de Contrôle' },
      { key: 'heureRDV', label: 'Heure du RDV' },
      { key: 'inspecteur', label: 'Inspecteur' }
    ];

    data.missingFields = [];
    for (const field of requiredFields) {
      if (!data[field.key] || data[field.key].trim() === '' || data[field.key] === 'Non attribué') {
        data.missingFields.push(field.label);
      }
    }

    data.isValid = data.missingFields.length === 0;

    // Log final pour vérification
    if (data.isValid) {
      logger.info('Données extraites VALIDÉES pour email', data);
    } else {
      logger.warn('Données INCOMPLÈTES - Envoi bloqué', { missing: data.missingFields });
    }

    return data;
  }
}

module.exports = new MondayService();
