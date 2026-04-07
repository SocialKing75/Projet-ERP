/**
 * Templates d'emails HTML responsives
 * Supporte plusieurs types de templates avec variables dynamiques
 */

/**
 * Template de base (wrapper commun)
 */
function getBaseTemplate(content, variables = {}) {
  const companyName = variables.companyName || process.env.EMAIL_FROM_NAME || 'Mon Entreprise';
  const primaryColor = variables.primaryColor || '#ffffff'; // Bleu Monday
  const year = new Date().getFullYear();

  return `
<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta http-equiv="X-UA-Compatible" content="IE=edge">
  <title>${companyName}</title>
  <!--[if mso]>
  <style type="text/css">
    table {border-collapse: collapse;}
    .fallback-font {font-family: Arial, sans-serif;}
  </style>
  <![endif]-->
  <style>
    /* Reset */
    body, table, td, p, a, li, blockquote {
      -webkit-text-size-adjust: 100%;
      -ms-text-size-adjust: 100%;
    }
    table, td {
      mso-table-lspace: 0pt;
      mso-table-rspace: 0pt;
    }
    img {
      -ms-interpolation-mode: bicubic;
      border: 0;
      height: auto;
      line-height: 100%;
      outline: none;
      text-decoration: none;
    }
    body {
      margin: 0 !important;
      padding: 0 !important;
      width: 100% !important;
      background-color: #f4f4f4;
    }
    /* Styles principaux */
    .email-container {
      max-width: 600px;
      margin: 0 auto;
      background-color: #ffffff;
    }
    .header {
      background-color: ${primaryColor};
      padding: 30px 40px;
      text-align: center;
    }
    .header h1 {
      color: #ffffff;
      font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
      font-size: 24px;
      font-weight: 600;
      margin: 0;
    }
    .content {
      padding: 40px;
      font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
      font-size: 16px;
      line-height: 1.6;
      color: #333333;
    }
    .content h2 {
      color: ${primaryColor};
      font-size: 20px;
      margin-top: 0;
    }
    .button {
      display: inline-block;
      background-color: ${primaryColor};
      color: #ffffff !important;
      padding: 14px 30px;
      text-decoration: none;
      border-radius: 6px;
      font-weight: 600;
      margin: 20px 0;
    }
    .button:hover {
      background-color: #005bb5;
    }
    .info-box {
      background-color: #f8f9fa;
      border-left: 4px solid ${primaryColor};
      padding: 20px;
      margin: 20px 0;
    }
    .footer {
      background-color: #f8f9fa;
      padding: 30px 40px;
      text-align: center;
      font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
      font-size: 14px;
      color: #666666;
    }
    .footer a {
      color: ${primaryColor};
      text-decoration: none;
    }
    /* Responsive */
    @media screen and (max-width: 600px) {
      .email-container {
        width: 100% !important;
      }
      .content, .header, .footer {
        padding: 20px !important;
      }
      .header h1 {
        font-size: 20px !important;
      }
    }
  </style>
</head>
<body>
  <center style="width: 100%; background-color: #f4f4f4; padding: 40px 0;">
    <table role="presentation" cellspacing="0" cellpadding="0" border="0" width="600" class="email-container">
      <!-- Header -->
      <tr>
        <td class="header">
          <img src="cid:parasitis-logo" alt="${companyName}" style="max-width: 350px; height: auto; margin-bottom: 10px;" />
        </td>
      </tr>
      <!-- Content -->
      <tr>
        <td class="content">
          ${content}
        </td>
      </tr>
      <!-- Footer -->
      <tr>
        <td class="footer">
          <p>&copy; ${year} ${companyName}. Tous droits réservés.</p>
          <p>
            Cet email a été envoyé automatiquement.<br>
            Si vous avez des questions, contactez-nous.
          </p>
        </td>
      </tr>
    </table>
  </center>
</body>
</html>
  `.trim();
}

/**
 * Template par défaut
 */
function getDefaultTemplate(variables = {}) {
  const clientName = variables.clientName || 'Client';
  const message = variables.message || 'Nous vous remercions pour votre confiance.';
  const itemName = variables.itemName || '';

  const itemSection = itemName ? `
    <div class="info-box">
      <strong>Référence :</strong> ${itemName}
    </div>
  ` : '';

  const content = `
    <h2>Bonjour ${clientName},</h2>
    <p>${message}</p>
    ${itemSection}
    <p>N'hésitez pas à nous contacter si vous avez des questions.</p>
    <p>Cordialement,<br><strong>L'équipe ${variables.companyName || ''}</strong></p>
  `;

  return getBaseTemplate(content, variables);
}

/**
 * Template de confirmation
 */
function getConfirmationTemplate(variables = {}) {
  const clientName = variables.clientName || 'Client';
  const itemName = variables.itemName || 'votre demande';
  const status = variables.status || 'confirmé';

  const content = `
    <h2>Confirmation</h2>
    <p>Bonjour ${clientName},</p>
    <p>Nous vous confirmons que <strong>${itemName}</strong> a bien été ${status}.</p>
    <div class="info-box">
      <strong>Statut :</strong> ${status}<br>
      ${variables.date ? `<strong>Date :</strong> ${variables.date}<br>` : ''}
      ${variables.reference ? `<strong>Référence :</strong> ${variables.reference}` : ''}
    </div>
    <p>Merci pour votre confiance.</p>
    <p>Cordialement,<br><strong>L'équipe ${variables.companyName || ''}</strong></p>
  `;

  return getBaseTemplate(content, variables);
}

/**
 * Template de notification
 */
function getNotificationTemplate(variables = {}) {
  const clientName = variables.clientName || 'Client';
  const message = variables.message || 'Vous avez une nouvelle notification.';
  const actionUrl = variables.actionUrl || '';
  const actionText = variables.actionText || 'Voir les détails';

  const actionButton = actionUrl ? `
    <p style="text-align: center;">
      <a href="${actionUrl}" class="button">${actionText}</a>
    </p>
  ` : '';

  const content = `
    <h2>Notification</h2>
    <p>Bonjour ${clientName},</p>
    <p>${message}</p>
    ${actionButton}
    <p>Si vous avez des questions, n'hésitez pas à nous contacter.</p>
    <p>Cordialement,<br><strong>L'équipe ${variables.companyName || ''}</strong></p>
  `;

  return getBaseTemplate(content, variables);
}

/**
 * Template de rappel
 */
function getReminderTemplate(variables = {}) {
  const clientName = variables.clientName || 'Client';
  const itemName = variables.itemName || 'un élément';
  const dueDate = variables.dueDate || '';

  const dueDateSection = dueDate ? `
    <div class="info-box" style="border-left-color: #ff9800;">
      <strong>Date limite :</strong> ${dueDate}
    </div>
  ` : '';

  const content = `
    <h2 style="color: #ff9800;">Rappel</h2>
    <p>Bonjour ${clientName},</p>
    <p>Nous vous rappelons que <strong>${itemName}</strong> nécessite votre attention.</p>
    ${dueDateSection}
    <p>Merci de traiter cette demande dans les meilleurs délais.</p>
    <p>Cordialement,<br><strong>L'équipe ${variables.companyName || ''}</strong></p>
  `;

  return getBaseTemplate({ ...variables, primaryColor: '#ff9800' }, content);
}

/**
 * Template NRP - Ne Répond Pas
 * Envoyé quand on n'arrive pas à joindre le client
 */
function getNRPTemplate(variables = {}) {
  const typeControle = variables.typeControle || 'travaux';

  const content = `
    <p>Bonjour,</p>

    <p>Nous avons tenté de vous joindre par téléphone afin de convenir d'un rendez-vous pour l'inspection des travaux : <strong>${typeControle}</strong>.</p>

    <p>À ce jour, nous n'avons pas réussi à vous contacter.</p>

    <p>Nous sommes le <strong>Bureau de Contrôle Cofrac PARASITIS</strong>, mandaté pour vérifier la conformité des travaux effectués, conformément au dispositif en vigueur.</p>

    <p>Cette inspection a pour objectif de s'assurer que l'installation est conforme et répond aux exigences techniques et réglementaires.</p>

    <p>Nous vous remercions de bien vouloir nous recontacter dans les meilleurs délais afin de convenir d'un créneau d'intervention à votre convenance.</p>

    <p>Je reste naturellement à votre disposition pour toute information complémentaire.</p>

    <p>Dans l'attente de votre retour,</p>

    <p>Bien cordialement,</p>

    <p>
      PARASITIS – Bureau de contrôle COFRAC<br>
      📞 06 52 73 30 51
    </p>
  `;

  return getBaseTemplate(content, variables);
}

/**
 * Template RDV - Confirmation de rendez-vous
 * Envoyé avec les détails du rendez-vous
 */
function getRDVTemplate(variables = {}) {
  const typeControle = variables.typeControle || 'contrôle';
  const dateInspection = variables.dateInspection || '';
  const heureRDV = variables.heureRDV || '';
  const adresse = variables.adresse || '';
  const inspecteur = variables.inspecteur || '';

  const inspecteurLine = inspecteur ? `👷 <strong>Intervenant :</strong> ${inspecteur}<br>` : '';

  const content = `
    <p>Bonjour,</p>

    <p>Suite à notre conversation téléphonique, je vous confirme le rendez-vous pour intervenir dans le cadre du contrôle des travaux : <strong>${typeControle}</strong>.</p>

    <p><strong>Détails de l'intervention :</strong></p>
    <div class="info-box">
      📅 <strong>Date :</strong> ${dateInspection}<br>
      🕐 <strong>Heure :</strong> ${heureRDV}<br>
      📍 <strong>Lieu du rendez-vous :</strong> ${adresse}<br>
      ${inspecteurLine}
    </div>

    <p>Le contrôleur vous contactera en amont de son arrivée afin de vous communiquer son heure précise d'intervention.</p>

    <p>Je vous serais reconnaissante de bien vouloir me confirmer, par retour d'e-mail, votre présence ou celle d'une personne habilitée à accompagner notre contrôleur, munie des accès nécessaires au bon déroulement de l'inspection.</p>

    <p>Je vous prie également de préparer les documents suivants :</p>
    <ul>
      <li>Facture</li>
      <li>Devis</li>
      <li>Attestation sur l'honneur</li>
      <li>Cadre de contribution</li>
      <li>Note de dimensionnement</li>
    </ul>

    <p>Je vous remercie par avance pour votre collaboration et reste à votre disposition pour tout complément d'information.</p>

    <p>Bien cordialement,</p>

    <p>
      PARASITIS – Bureau de contrôle COFRAC<br>
      📞 06 52 73 30 51
    </p>
  `;

  return getBaseTemplate(content, variables);
}

/**
 * Sélectionne et génère le template approprié
 * @param {string} templateType - Type de template
 * @param {object} variables - Variables pour le template
 */
function getEmailTemplate(templateType, variables = {}) {
  switch (templateType) {
    case 'confirmation':
      return getConfirmationTemplate(variables);
    case 'notification':
      return getNotificationTemplate(variables);
    case 'reminder':
      return getReminderTemplate(variables);
    case 'nrp':
      return getNRPTemplate(variables);
    case 'rdv':
      return getRDVTemplate(variables);
    case 'default':
    default:
      return getDefaultTemplate(variables);
  }
}

module.exports = {
  getEmailTemplate,
  getBaseTemplate,
  getDefaultTemplate,
  getConfirmationTemplate,
  getNotificationTemplate,
  getReminderTemplate,
  getNRPTemplate,
  getRDVTemplate
};
