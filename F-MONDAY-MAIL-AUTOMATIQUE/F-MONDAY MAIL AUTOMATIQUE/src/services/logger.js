/**
 * Service de logging pour l'application
 * Écrit les logs dans la console et dans un fichier
 */

const fs = require('fs');
const path = require('path');

// Niveaux de log
const LOG_LEVELS = {
  error: 0,
  warn: 1,
  info: 2,
  debug: 3
};

class Logger {
  constructor() {
    this.logLevel = LOG_LEVELS[process.env.LOG_LEVEL] || LOG_LEVELS.info;
    const rawLogFile = process.env.LOG_FILE || 'logs/emails.log';

    // Résolution du chemin absolu pour les logs
    const baseDir = process.pkg ? path.dirname(process.execPath) : process.cwd();
    this.logFile = path.isAbsolute(rawLogFile) ? rawLogFile : path.join(baseDir, rawLogFile);

    this.debugMode = process.env.DEBUG_MODE === 'true';

    // Créer le dossier de logs s'il n'existe pas
    const logDir = path.dirname(this.logFile);
    if (!fs.existsSync(logDir)) {
      try {
        fs.mkdirSync(logDir, { recursive: true });
      } catch (err) {
        console.error(`Impossible de créer le dossier de logs: ${logDir}`, err);
      }
    }
  }

  /**
   * Formate un message de log avec timestamp
   */
  formatMessage(level, message, data = null) {
    const timestamp = new Date().toISOString();
    const dataStr = data ? ` | Data: ${JSON.stringify(data)}` : '';
    return `[${timestamp}] [${level.toUpperCase()}] ${message}${dataStr}`;
  }

  /**
   * Écrit dans le fichier de log
   */
  writeToFile(formattedMessage) {
    const logLine = formattedMessage + '\n';
    fs.appendFileSync(this.logFile, logLine, 'utf8');
  }

  /**
   * Log générique
   */
  log(level, message, data = null) {
    if (LOG_LEVELS[level] <= this.logLevel) {
      const formattedMessage = this.formatMessage(level, message, data);

      // Afficher dans la console avec couleurs
      switch (level) {
        case 'error':
          console.error('\x1b[31m%s\x1b[0m', formattedMessage);
          break;
        case 'warn':
          console.warn('\x1b[33m%s\x1b[0m', formattedMessage);
          break;
        case 'info':
          console.info('\x1b[36m%s\x1b[0m', formattedMessage);
          break;
        case 'debug':
          console.log('\x1b[90m%s\x1b[0m', formattedMessage);
          break;
        default:
          console.log(formattedMessage);
      }

      // Écrire dans le fichier
      this.writeToFile(formattedMessage);
    }
  }

  /**
   * Log d'erreur
   */
  error(message, data = null) {
    this.log('error', message, data);
  }

  /**
   * Log d'avertissement
   */
  warn(message, data = null) {
    this.log('warn', message, data);
  }

  /**
   * Log d'information
   */
  info(message, data = null) {
    this.log('info', message, data);
  }

  /**
   * Log de debug
   */
  debug(message, data = null) {
    if (this.debugMode) {
      this.log('debug', message, data);
    }
  }

  /**
   * Log spécifique pour les emails envoyés
   */
  logEmailSent(recipient, subject, success, error = null) {
    const data = {
      recipient,
      subject,
      success,
      error: error ? error.message : null,
      timestamp: new Date().toISOString()
    };

    if (success) {
      this.info(`Email envoyé avec succès à ${recipient}`, data);
    } else {
      this.error(`Échec d'envoi d'email à ${recipient}`, data);
    }
  }

  /**
   * Log spécifique pour les webhooks reçus
   */
  logWebhook(source, event, success, data = null) {
    const logData = {
      source,
      event,
      success,
      ...data
    };

    if (success) {
      this.info(`Webhook reçu de ${source}: ${event}`, logData);
    } else {
      this.warn(`Webhook invalide de ${source}: ${event}`, logData);
    }
  }
}

// Export d'une instance unique (singleton)
module.exports = new Logger();
