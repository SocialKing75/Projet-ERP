/**
 * Serveur d'automatisation d'emails Monday.com
 *
 * Ce serveur écoute les webhooks de Monday.com et envoie
 * automatiquement des emails via SMTP IONOS.
 */

const fs = require('node:fs');
const path = require('node:path');

// Charger les variables d'environnement
// Si on est dans un exécutable pkg, chercher le .env à côté de l'exe
if (process.pkg) {
  const envPath = path.join(path.dirname(process.execPath), '.env');
  require('dotenv').config({ path: envPath });
} else {
  require('dotenv').config();
}

const express = require('express');
const logger = require('./services/logger');
const emailService = require('./services/emailService');
const mondayService = require('./services/mondayService');
const { validateMondayWebhook, isValidEmail } = require('./middleware/mondayValidator');
const { exec, spawn } = require('node:child_process');

// Initialiser l'application Express
const app = express();
const PORT = process.env.PORT || 3000;

// ============================================
// Middlewares globaux
// ============================================

// Parser JSON pour les webhooks
app.use(express.json({ limit: '10mb' }));

// Parser URL-encoded
app.use(express.urlencoded({ extended: true }));

// Logger les requêtes entrantes
app.use((req, res, next) => {
  logger.debug(`${req.method} ${req.path}`, {
    ip: req.ip,
    userAgent: req.get('User-Agent')
  });
  next();
});

// ============================================
// Routes
// ============================================

/**
 * Route de santé - Vérifie que le serveur fonctionne
 * GET /health
 */
app.get('/health', (req, res) => {
  res.json({
    status: 'ok',
    timestamp: new Date().toISOString(),
    uptime: process.uptime()
  });
});

/**
 * Route API pour la configuration (URL publique, etc.)
 * GET /api/config
 */
app.get('/api/config', (req, res) => {
  res.json({
    publicUrl: app.get('public_url') || `http://localhost:${PORT}`,
    port: PORT
  });
});

/**
 * Route de test SMTP - Vérifie la connexion email
 * GET /test-smtp
 */
app.get('/test-smtp', async (req, res) => {
  try {
    const isConnected = await emailService.verifyConnection();
    res.json({
      status: isConnected ? 'ok' : 'error',
      smtp: {
        host: process.env.SMTP_HOST,
        port: process.env.SMTP_PORT,
        connected: isConnected
      }
    });
  } catch (error) {
    res.status(500).json({
      status: 'error',
      message: error.message
    });
  }
});

/**
 * Route de test email - Envoie un email de test
 * POST /test-email
 * Body: { "to": "email@example.com" } (optionnel)
 */
app.post('/test-email', async (req, res) => {
  try {
    const testEmail = req.body.to || process.env.TEST_EMAIL;

    if (!testEmail) {
      return res.status(400).json({
        status: 'error',
        message: 'Email de test non spécifié. Utilisez le body { "to": "email@example.com" } ou configurez TEST_EMAIL dans .env'
      });
    }

    const result = await emailService.sendEmail({
      to: testEmail,
      subject: 'Test - Monday Email Automation',
      variables: {
        clientName: 'Utilisateur Test',
        message: 'Ceci est un email de test pour vérifier que la configuration fonctionne correctement.',
        companyName: process.env.EMAIL_FROM_NAME
      },
      templateType: 'default'
    });

    res.json({
      status: result.success ? 'ok' : 'error',
      result
    });
  } catch (error) {
    logger.error('Erreur lors du test email', { error: error.message });
    res.status(500).json({
      status: 'error',
      message: error.message
    });
  }
});

/**
 * Route principale - Webhook Monday.com
 * POST /webhook
 *
 * Cette route reçoit les webhooks de Monday.com et déclenche
 * l'envoi d'emails selon les données reçues.
 */
app.post('/webhook', validateMondayWebhook, async (req, res) => {
  try {
    const mondayData = req.mondayData;

    logger.info('Webhook traité', {
      eventType: mondayData.eventType,
      itemName: mondayData.itemName,
      pulseId: mondayData.pulseId,
      status: mondayData.inspectionData?.status
    });

    // Récupérer les données complètes de l'item via l'API Monday
    if (mondayData.pulseId) {
      logger.info('Récupération des données item via API Monday...', { pulseId: mondayData.pulseId });

      const itemData = await mondayService.getItemData(mondayData.pulseId);

      if (itemData) {
        // Extraire les données d'inspection depuis les colonnes
        const inspectionData = mondayService.extractInspectionData(itemData.columns);

        // Garder le status du webhook (c'est le nouveau status)
        inspectionData.status = mondayData.inspectionData?.status;

        // Mettre à jour mondayData avec les données complètes
        mondayData.inspectionData = inspectionData;
        mondayData.clientEmail = inspectionData.email;
        mondayData.itemName = itemData.name;

        // GARDE FOU : Vérifier si toutes les données sont présentes (uniquement pour PLANIFIE)
        const status = inspectionData.status?.toUpperCase() || '';
        const isPlanifie = status === 'PLANIFIE' || status === 'PLANIFIÉ' || status === 'PLANIFIE !!' || status === 'RDV';

        if (isPlanifie && !inspectionData.isValid) {
          const reason = `Champs manquants: ${inspectionData.missingFields.join(', ')}`;

          logger.warn('GARDE FOU ACTIVÉ : Email non envoyé car des informations sont manquantes', {
            pulseId: mondayData.pulseId,
            missingFields: inspectionData.missingFields
          });

          // Log pour le dashboard
          logger.logEmailSent(
            mondayData.clientEmail || 'Email manquant',
            mondayData.itemName || 'Item inconnu',
            false,
            { message: reason }
          );

          return res.json({
            status: 'error',
            message: reason,
            emailSent: false,
            missingFields: inspectionData.missingFields
          });
        }

        logger.info('Données complètes récupérées et validées', {
          email: inspectionData.email,
          status: inspectionData.status,
          typeControle: inspectionData.typeControle
        });
      }
    }

    // Si toujours pas d'email (cas de secours), renvoyer un succès sans envoyer d'email
    if (!mondayData.clientEmail) {
      logger.warn('Aucun email client trouvé dans les données Monday', {
        inspectionData: mondayData.inspectionData
      });
      return res.json({
        status: 'ok',
        message: 'Webhook reçu mais aucun email client trouvé',
        emailSent: false
      });
    }

    // Envoyer l'email
    const emailResult = await emailService.sendFromMondayData(mondayData);

    res.json({
      status: emailResult.success ? 'ok' : 'error',
      emailSent: emailResult.success,
      messageId: emailResult.messageId,
      error: emailResult.error
    });

  } catch (error) {
    logger.error('Erreur lors du traitement du webhook', {
      error: error.message,
      stack: error.stack
    });
    res.status(500).json({
      status: 'error',
      message: 'Erreur interne du serveur'
    });
  }
});

/**
 * Route pour envoyer un email manuellement
 * POST /send-email
 *
 * Body: {
 *   "to": "email@example.com",
 *   "subject": "Sujet",
 *   "clientName": "Nom du client",
 *   "message": "Message personnalisé",
 *   "templateType": "default|confirmation|notification|reminder"
 * }
 */
app.post('/send-email', async (req, res) => {
  try {
    const { to, subject, clientName, message, templateType, attachments } = req.body;

    // Validation des champs requis
    if (!to || !subject) {
      return res.status(400).json({
        status: 'error',
        message: 'Les champs "to" et "subject" sont requis'
      });
    }

    if (!isValidEmail(to)) {
      return res.status(400).json({
        status: 'error',
        message: 'Adresse email invalide'
      });
    }

    const result = await emailService.sendEmail({
      to,
      subject,
      variables: {
        clientName: clientName || 'Client',
        message: message || '',
        companyName: process.env.EMAIL_FROM_NAME
      },
      templateType: templateType || 'default',
      attachments
    });

    res.json({
      status: result.success ? 'ok' : 'error',
      result
    });

  } catch (error) {
    logger.error('Erreur lors de l\'envoi manuel', { error: error.message });
    res.status(500).json({
      status: 'error',
      message: error.message
    });
  }
});

/**
 * Route pour le dashboard de suivi
 * GET /dashboard
 */
app.get('/dashboard', (req, res) => {
  res.sendFile(path.join(__dirname, 'public', 'dashboard.html'));
});

/**
 * Route API pour les logs d'emails (formaté pour le dashboard)
 * GET /api/email-logs
 */
app.get('/api/email-logs', (req, res) => {
  const rawLogFile = process.env.LOG_FILE || 'logs/emails.log';
  const baseDir = process.pkg ? path.dirname(process.execPath) : process.cwd();
  const logFile = path.isAbsolute(rawLogFile) ? rawLogFile : path.join(baseDir, rawLogFile);

  try {
    if (!fs.existsSync(logFile)) {
      logger.warn(`Fichier de log non trouvé pour l'API: ${logFile}`);
      return res.json({ logs: [] });
    }

    const content = fs.readFileSync(logFile, 'utf8');
    const lines = content.split('\n').filter(Boolean);
    const emailLogs = [];

    // Parser chaque ligne pour trouver les entrées d'email
    for (const line of lines) {
      if (line.includes('Email envoyé avec succès') || line.includes('Échec d\'envoi d\'email')) {
        try {
          const dataPart = line.split('| Data: ')[1];
          if (dataPart) {
            const data = JSON.parse(dataPart);
            emailLogs.push(data);
          }
        } catch (parseError) {
          logger.debug('Ligne de log mal formée ignorée', { error: parseError.message });
        }
      }
    }

    res.json({
      logs: emailLogs,
      total: emailLogs.length
    });
  } catch (error) {
    res.status(500).json({ status: 'error', message: error.message });
  }
});

/**
 * Route pour arrêter proprement le serveur
 * POST /api/shutdown
 */
app.post('/api/shutdown', (req, res) => {
  logger.info('Demande d\'arrêt reçue via le dashboard');
  res.json({ status: 'ok', message: 'Arrêt de l\'application en cours...' });

  // Laisser 1 seconde pour que la réponse soit envoyée
  setTimeout(() => {
    logger.info('Arrêt définitif de l\'application.');
    process.exit(0);
  }, 1000);
});

/**
 * Route pour voir les logs récents
 * GET /logs
 */
app.get('/logs', (req, res) => {
  const rawLogFile = process.env.LOG_FILE || 'logs/emails.log';
  const baseDir = process.pkg ? path.dirname(process.execPath) : process.cwd();
  const logFile = path.isAbsolute(rawLogFile) ? rawLogFile : path.join(baseDir, rawLogFile);

  try {
    if (!fs.existsSync(logFile)) {
      return res.json({ logs: [], message: 'Aucun log disponible' });
    }

    const content = fs.readFileSync(logFile, 'utf8');
    const lines = content.split('\n').filter(Boolean).slice(-50); // 50 dernières lignes

    res.json({
      logs: lines,
      total: lines.length
    });
  } catch (error) {
    res.status(500).json({
      status: 'error',
      message: error.message
    });
  }
});

// ============================================
// Gestion des erreurs
// ============================================

// Route 404
app.use((req, res) => {
  res.status(404).json({
    status: 'error',
    message: 'Route non trouvée'
  });
});

// Gestionnaire d'erreurs global
app.use((err, req, res, next) => {
  logger.error('Erreur non gérée', {
    error: err.message,
    stack: err.stack
  });

  res.status(500).json({
    status: 'error',
    message: 'Erreur interne du serveur'
  });
});

// ============================================
// Démarrage du serveur
// ============================================

app.listen(PORT, () => {
  logger.info(`Serveur démarré sur le port ${PORT}`);
  logger.info(`Environnement: ${process.env.NODE_ENV || 'development'}`);
  logger.info(`SMTP configuré: ${process.env.SMTP_HOST}:${process.env.SMTP_PORT}`);

  // Vérifier la connexion SMTP au démarrage
  emailService.verifyConnection()
    .then(connected => {
      if (connected) {
        logger.info('Connexion SMTP établie avec succès');
      } else {
        logger.warn('Impossible de se connecter au serveur SMTP');
      }
    })
    .catch(err => {
      logger.error('Erreur lors de la vérification SMTP', { error: err.message });
    });

  // Gestion de ngrok automatique
  let ngrokUrl = `http://localhost:${PORT}`;
  const ngrokBinary = process.platform === 'win32' ? 'ngrok.exe' : 'ngrok';
  const baseDir = process.pkg ? path.dirname(process.execPath) : process.cwd();
  const ngrokPath = path.join(baseDir, ngrokBinary);

  if (fs.existsSync(ngrokPath) && process.env.NGROK_domaine) {
    logger.info('Lancement automatique de ngrok...', { domaine: process.env.NGROK_domaine });

    const ngrokProcess = spawn(ngrokPath, ['http', `--domain=${process.env.NGROK_domaine}`, PORT.toString()], {
      cwd: baseDir,
      detached: false
    });

    ngrokProcess.on('error', (err) => {
      logger.error('Erreur au lancement de ngrok', { error: err.message });
    });

    ngrokUrl = `https://${process.env.NGROK_domaine}`;
    logger.info('Ngrok configuré', { url: ngrokUrl });
  }

  // Stocker l'URL publique pour le dashboard
  app.set('public_url', ngrokUrl);

  // Ouvrir automatiquement le dashboard dans le navigateur
  const url = `http://localhost:${PORT}/dashboard`;
  let startCommand;
  if (process.platform === 'darwin') {
    startCommand = 'open';
  } else if (process.platform === 'win32') {
    startCommand = 'start';
  } else {
    startCommand = 'xdg-open';
  }

  // Utiliser setTimeout pour laisser le temps au serveur et ngrok de démarrer
  setTimeout(() => {
    logger.info('=====================================================');
    logger.info(`  AUTOMATISATION PRÊTE : ${url}`);
    logger.info(`  ACCÈS À DISTANCE     : ${ngrokUrl}/dashboard`);
    logger.info('=====================================================');

    exec(`${startCommand} ${url}`, (err) => {
      if (err) {
        logger.warn('Impossible d\'ouvrir automatiquement le navigateur');
      }
    });
  }, 2000);
});

// Gestion propre de l'arrêt
process.on('SIGTERM', () => {
  logger.info('Signal SIGTERM reçu, arrêt du serveur...');
  process.exit(0);
});

process.on('SIGINT', () => {
  logger.info('Signal SIGINT reçu, arrêt du serveur...');
  process.exit(0);
});

module.exports = app;
