/**
 * Service d'envoi d'emails via SMTP IONOS
 * Utilise nodemailer pour l'envoi et gère les templates
 */

const nodemailer = require('nodemailer');
const path = require('path');
const fs = require('fs');
const logger = require('./logger');
const { getEmailTemplate } = require('../templates/emailTemplate');

// Chemin du logo PARASITIS
const LOGO_PATH = path.join(__dirname, '../../PARASITISLOGO.png');

class EmailService {
  constructor() {
    this.transporter = null;
    this.initialized = false;
  }

  /**
   * Initialise le transporteur SMTP
   */
  init() {
    if (this.initialized) return;

    this.transporter = nodemailer.createTransport({
      host: process.env.SMTP_HOST || 'smtp.ionos.fr',
      port: parseInt(process.env.SMTP_PORT) || 587,
      secure: process.env.SMTP_SECURE === 'true', // false pour STARTTLS
      auth: {
        user: process.env.SMTP_USER,
        pass: process.env.SMTP_PASS
      },
      tls: {
        // Ne pas échouer sur les certificats invalides
        rejectUnauthorized: true
      }
    });

    this.initialized = true;
    logger.info('Service email initialisé', {
      host: process.env.SMTP_HOST,
      port: process.env.SMTP_PORT
    });
  }

  /**
   * Vérifie la connexion SMTP
   */
  async verifyConnection() {
    try {
      this.init();
      await this.transporter.verify();
      logger.info('Connexion SMTP vérifiée avec succès');
      return true;
    } catch (error) {
      logger.error('Erreur de connexion SMTP', { error: error.message });
      return false;
    }
  }

  /**
   * Remplace les variables dans le template
   * @param {string} template - Template avec variables {{variable}}
   * @param {object} variables - Objet avec les valeurs des variables
   */
  replaceVariables(template, variables) {
    let result = template;
    for (const [key, value] of Object.entries(variables)) {
      const regex = new RegExp(`{{${key}}}`, 'g');
      result = result.replace(regex, value || '');
    }
    return result;
  }

  /**
   * Prépare les pièces jointes
   * @param {Array} attachments - Tableau de pièces jointes
   */
  prepareAttachments(attachments) {
    if (!attachments || !Array.isArray(attachments)) return [];

    return attachments.map(attachment => {
      // Si c'est un chemin de fichier
      if (attachment.path) {
        return {
          filename: attachment.filename || path.basename(attachment.path),
          path: attachment.path
        };
      }
      // Si c'est du contenu direct
      if (attachment.content) {
        return {
          filename: attachment.filename,
          content: attachment.content,
          encoding: attachment.encoding || 'base64'
        };
      }
      // Si c'est une URL
      if (attachment.url) {
        return {
          filename: attachment.filename,
          path: attachment.url
        };
      }
      return null;
    }).filter(Boolean);
  }

  /**
   * Envoie un email
   * @param {object} options - Options d'envoi
   * @param {string} options.to - Email du destinataire
   * @param {string} options.subject - Sujet de l'email
   * @param {object} options.variables - Variables pour le template
   * @param {string} options.templateType - Type de template (default, notification, confirmation)
   * @param {Array} options.attachments - Pièces jointes optionnelles
   * @param {string} options.customHtml - HTML personnalisé (optionnel, remplace le template)
   */
  async sendEmail(options) {
    const {
      to,
      subject,
      variables = {},
      templateType = 'default',
      attachments = [],
      customHtml = null
    } = options;

    try {
      this.init();

      // Obtenir le template HTML
      let htmlContent;
      if (customHtml) {
        htmlContent = this.replaceVariables(customHtml, variables);
      } else {
        const template = getEmailTemplate(templateType, variables);
        htmlContent = template;
      }

      // Préparer les pièces jointes avec le logo embarqué
      const allAttachments = this.prepareAttachments(attachments);

      // Ajouter le logo PARASITIS comme pièce jointe embarquée (CID)
      if (fs.existsSync(LOGO_PATH)) {
        allAttachments.push({
          filename: 'PARASITISLOGO.png',
          path: LOGO_PATH,
          cid: 'parasitis-logo' // Content-ID pour référencer dans le HTML
        });
      }

      // Préparer les options d'email
      const mailOptions = {
        from: `"${process.env.EMAIL_FROM_NAME}" <${process.env.EMAIL_FROM_ADDRESS}>`,
        to: to,
        subject: this.replaceVariables(subject, variables),
        html: htmlContent,
        // Version texte alternative
        text: this.stripHtml(htmlContent),
        attachments: allAttachments
      };

      // Envoyer l'email
      const info = await this.transporter.sendMail(mailOptions);

      logger.logEmailSent(to, subject, true);

      return {
        success: true,
        messageId: info.messageId,
        response: info.response
      };

    } catch (error) {
      logger.logEmailSent(to, subject, false, error);

      return {
        success: false,
        error: error.message
      };
    }
  }

  /**
   * Envoie un email de test
   */
  async sendTestEmail() {
    const testEmail = process.env.TEST_EMAIL || process.env.SMTP_USER;

    return await this.sendEmail({
      to: testEmail,
      subject: 'Test - Monday Email Automation',
      variables: {
        clientName: 'Test User',
        message: 'Ceci est un email de test pour vérifier la configuration.',
        companyName: process.env.EMAIL_FROM_NAME || 'Mon Entreprise'
      },
      templateType: 'default'
    });
  }

  /**
   * Envoie un email depuis les données Monday
   * @param {object} mondayData - Données du webhook Monday
   */
  async sendFromMondayData(mondayData) {
    const {
      clientEmail,
      clientName,
      itemName,
      boardName,
      columnValues,
      customMessage,
      inspectionData
    } = mondayData;

    if (!clientEmail) {
      logger.error('Email client manquant dans les données Monday');
      return { success: false, error: 'Email client manquant' };
    }

    // Construire les variables pour le template
    const variables = {
      clientName: clientName || 'Client',
      itemName: itemName || '',
      boardName: boardName || '',
      message: customMessage || '',
      companyName: process.env.EMAIL_FROM_NAME || 'Mon Entreprise',
      // Ajouter les données d'inspection
      typeControle: inspectionData?.typeControle || '',
      dateInspection: inspectionData?.dateInspection || '',
      heureRDV: inspectionData?.heureRDV || '',
      adresse: inspectionData?.adresse || '',
      inspecteur: inspectionData?.inspecteur || '',
      // Ajouter toutes les valeurs de colonnes comme variables
      ...columnValues
    };

    // Déterminer le type de template selon le statut
    let templateType = 'default';
    let subject = `${process.env.EMAIL_FROM_NAME} - ${itemName || 'Notification'}`;

    const status = inspectionData?.status?.toUpperCase() || '';

    if (status === 'NRP') {
      // Status NRP - Ne Répond Pas
      templateType = 'nrp';
      subject = `${process.env.EMAIL_FROM_NAME} - Tentative de contact`;
      logger.info('Email NRP déclenché', { status, email: clientEmail });
    } else if (status === 'PLANIFIE' || status === 'PLANIFIÉ' || status === 'PLANIFIE !!' || status === 'RDV') {
      // Status Planifié - Confirmation de rendez-vous
      templateType = 'rdv';
      subject = `${process.env.EMAIL_FROM_NAME} - Confirmation de rendez-vous`;
      logger.info('Email Planifié déclenché', { status, email: clientEmail });
    } else {
      // Autres statuts - ne pas envoyer d'email
      logger.info('Status non géré, pas d\'envoi d\'email', { status });
      return { success: false, error: `Status "${status}" non configuré pour l'envoi d'email` };
    }

    return await this.sendEmail({
      to: clientEmail,
      subject,
      variables,
      templateType
    });
  }

  /**
   * Supprime les balises HTML pour créer une version texte
   */
  stripHtml(html) {
    return html
      .replace(/<style[^>]*>[\s\S]*?<\/style>/gi, '')
      .replace(/<script[^>]*>[\s\S]*?<\/script>/gi, '')
      .replace(/<[^>]+>/g, ' ')
      .replace(/\s+/g, ' ')
      .trim();
  }
}

// Export d'une instance unique (singleton)
module.exports = new EmailService();
