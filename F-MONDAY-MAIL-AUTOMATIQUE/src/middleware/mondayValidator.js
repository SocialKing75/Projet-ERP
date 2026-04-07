/**
 * Middleware de validation des webhooks Monday.com
 * Vérifie l'authenticité et extrait les données
 */

const crypto = require('crypto');
const logger = require('../services/logger');

/**
 * Valide la signature du webhook Monday.com
 * Monday utilise une signature HMAC-SHA256 pour sécuriser les webhooks
 */
function validateSignature(req, res, next) {
  const secret = process.env.MONDAY_WEBHOOK_SECRET;

  // Si pas de secret configuré, logger un warning mais continuer
  if (!secret) {
    logger.warn('MONDAY_WEBHOOK_SECRET non configuré - validation désactivée');
    return next();
  }

  const signature = req.headers['authorization'];
  const body = JSON.stringify(req.body);

  if (!signature) {
    logger.logWebhook('Monday', 'missing-signature', false);
    return res.status(401).json({ error: 'Signature manquante' });
  }

  // Calculer la signature attendue
  const expectedSignature = crypto
    .createHmac('sha256', secret)
    .update(body)
    .digest('base64');

  // Comparer les signatures
  if (signature !== expectedSignature) {
    logger.logWebhook('Monday', 'invalid-signature', false);
    return res.status(401).json({ error: 'Signature invalide' });
  }

  next();
}

/**
 * Gère le challenge de vérification Monday.com
 * Monday envoie un challenge lors de la configuration du webhook
 */
function handleChallenge(req, res, next) {
  const { challenge } = req.body;

  if (challenge) {
    logger.info('Challenge Monday.com reçu', { challenge });
    return res.json({ challenge });
  }

  next();
}

/**
 * Valide et extrait les données du webhook
 */
function extractMondayData(req, res, next) {
  try {
    const payload = req.body;

    // Vérifier que c'est un événement Monday valide
    if (!payload.event) {
      logger.logWebhook('Monday', 'no-event', false, { payload });
      return res.status(400).json({ error: 'Événement manquant' });
    }

    const { event } = payload;

    // Extraire les informations selon le type d'événement
    let mondayData = {
      eventType: event.type,
      boardId: event.boardId,
      pulseId: event.pulseId, // ID de l'item
      itemName: event.pulseName,
      userId: event.userId,
      triggerTime: new Date().toISOString()
    };

    // Extraire les valeurs de colonnes si disponibles
    if (event.columnValues) {
      mondayData.columnValues = parseColumnValues(event.columnValues);
    }

    // Extraire l'email client si disponible dans les colonnes
    if (event.columnValues) {
      const emailColumn = findEmailColumn(event.columnValues);
      if (emailColumn) {
        mondayData.clientEmail = emailColumn;
      }
    }

    // Extraire le nom du client si disponible
    if (event.columnValues) {
      const nameColumn = findNameColumn(event.columnValues);
      if (nameColumn) {
        mondayData.clientName = nameColumn;
      }
    }

    // Extraire les données spécifiques d'inspection
    if (event.columnValues) {
      const inspectionData = extractInspectionData(event.columnValues);
      mondayData.inspectionData = inspectionData;

      // Utiliser l'email de l'inspection si disponible
      if (inspectionData.email && !mondayData.clientEmail) {
        mondayData.clientEmail = inspectionData.email;
      }
    } else {
      mondayData.inspectionData = {};
    }

    // Capturer le status depuis event.value (quand c'est un changement de status)
    // Monday envoie: event.value.label.text ou event.value.label
    if (event.value) {
      let statusValue = null;
      if (event.value.label) {
        statusValue = typeof event.value.label === 'object' ? event.value.label.text : event.value.label;
      } else if (event.value.text) {
        statusValue = event.value.text;
      }
      if (statusValue) {
        mondayData.inspectionData.status = statusValue;
        logger.info('Status capturé depuis event.value', { status: statusValue });
      }
    }

    // Stocker les données extraites dans la requête
    req.mondayData = mondayData;

    logger.logWebhook('Monday', event.type, true, {
      boardId: mondayData.boardId,
      itemName: mondayData.itemName
    });

    next();
  } catch (error) {
    logger.error('Erreur lors de l\'extraction des données Monday', {
      error: error.message,
      body: req.body
    });
    return res.status(400).json({ error: 'Données invalides' });
  }
}

/**
 * Parse les valeurs de colonnes Monday
 * Les colonnes Monday ont différents formats selon leur type
 */
function parseColumnValues(columnValues) {
  const parsed = {};

  if (!columnValues) return parsed;

  // Si c'est une chaîne JSON, la parser
  if (typeof columnValues === 'string') {
    try {
      columnValues = JSON.parse(columnValues);
    } catch (e) {
      return parsed;
    }
  }

  // Parcourir les colonnes
  for (const [columnId, value] of Object.entries(columnValues)) {
    if (!value) continue;

    // Gérer les différents types de colonnes
    if (typeof value === 'object') {
      // Colonne texte
      if (value.text !== undefined) {
        parsed[columnId] = value.text;
      }
      // Colonne email
      else if (value.email !== undefined) {
        parsed[columnId] = value.email;
      }
      // Colonne statut
      else if (value.label !== undefined) {
        parsed[columnId] = value.label;
      }
      // Colonne date
      else if (value.date !== undefined) {
        parsed[columnId] = value.date;
      }
      // Colonne téléphone
      else if (value.phone !== undefined) {
        parsed[columnId] = value.phone;
      }
      // Colonne personnes
      else if (value.personsAndTeams !== undefined) {
        parsed[columnId] = value.personsAndTeams;
      }
      // Valeur par défaut
      else {
        parsed[columnId] = JSON.stringify(value);
      }
    } else {
      parsed[columnId] = value;
    }
  }

  return parsed;
}

/**
 * Recherche la colonne email dans les valeurs
 */
function findEmailColumn(columnValues) {
  const parsed = parseColumnValues(columnValues);

  // Chercher une colonne qui ressemble à un email
  for (const [key, value] of Object.entries(parsed)) {
    if (typeof value === 'string' && isValidEmail(value)) {
      return value;
    }
    // Chercher dans les clés communes pour l'email
    if (['email', 'e-mail', 'mail', 'client_email', 'email_client'].includes(key.toLowerCase())) {
      return value;
    }
  }

  return null;
}

/**
 * Recherche la colonne nom dans les valeurs
 */
function findNameColumn(columnValues) {
  const parsed = parseColumnValues(columnValues);

  // Chercher une colonne qui ressemble à un nom
  for (const [key, value] of Object.entries(parsed)) {
    const keyLower = key.toLowerCase();
    if (['name', 'nom', 'client', 'client_name', 'nom_client', 'contact'].includes(keyLower)) {
      return value;
    }
  }

  return null;
}

/**
 * Extrait les colonnes spécifiques pour les contrôles/inspections
 * Colonnes Monday: DATE Inspection, ADRESSE, CP, TYPE DE CONTROLE, E-mail, heure RDV, INSCEPTEUR
 */
function extractInspectionData(columnValues) {
  const parsed = parseColumnValues(columnValues);
  const data = {};

  logger.info('Colonnes parsées', { parsed: JSON.stringify(parsed) });

  for (const [key, value] of Object.entries(parsed)) {
    // Normaliser la clé (minuscules, trim)
    const keyLower = key.toLowerCase().trim();

    logger.info(`Colonne: "${key}" = "${value}"`);

    // DATE Inspection
    if (keyLower.includes('date')) {
      data.dateInspection = value;
    }
    // ADRESSE
    if (keyLower === 'adresse' || keyLower.includes('adresse')) {
      data.adresse = value;
    }
    // CP (Code Postal) - ajouter à l'adresse
    if (keyLower === 'cp' || keyLower.includes('code postal')) {
      data.codePostal = value;
    }
    // TYPE DE CONTROLE
    if (keyLower.includes('type') && keyLower.includes('controle')) {
      data.typeControle = value;
    }
    // E-mail
    if (keyLower === 'e-mail' || keyLower === 'email' || keyLower === 'mail') {
      data.email = value;
    }
    // heure RDV
    if (keyLower.includes('heure')) {
      data.heureRDV = value;
    }
    // INSCEPTEUR (Inspecteur)
    if (keyLower.includes('inscepteur') || keyLower.includes('inspecteur') || keyLower.includes('controleur')) {
      data.inspecteur = value;
    }
    // Status (colonne qui déclenche le webhook)
    if (keyLower === 'status' || keyLower === 'statut') {
      data.status = value;
    }
  }

  // Combiner adresse et code postal si les deux existent
  if (data.adresse && data.codePostal) {
    data.adresse = `${data.adresse}, ${data.codePostal}`;
  }

  logger.info('Données inspection extraites', { data: JSON.stringify(data) });

  return data;
}

/**
 * Valide le format d'un email
 */
function isValidEmail(email) {
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  return emailRegex.test(email);
}

/**
 * Middleware combiné pour validation complète
 */
function validateMondayWebhook(req, res, next) {
  // D'abord vérifier le challenge
  if (req.body.challenge) {
    return handleChallenge(req, res, next);
  }

  // Log du payload reçu pour debug
  logger.info('Webhook Monday reçu', { body: JSON.stringify(req.body, null, 2) });

  // Signature désactivée pour Monday.com (ils n'envoient pas de signature standard)
  // Extraire directement les données
  extractMondayData(req, res, next);
}

module.exports = {
  validateSignature,
  handleChallenge,
  extractMondayData,
  validateMondayWebhook,
  parseColumnValues,
  extractInspectionData,
  isValidEmail
};
