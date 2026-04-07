/**
 * Script de test pour vérifier la configuration email
 * Usage: npm test ou node src/test-email.js
 */

require('dotenv').config();

const emailService = require('./services/emailService');
const logger = require('./services/logger');

async function runTests() {
  console.log('\n========================================');
  console.log('   TEST DE CONFIGURATION EMAIL');
  console.log('========================================\n');

  // Test 1: Vérifier les variables d'environnement
  console.log('1. Vérification des variables d\'environnement...');
  const requiredEnvVars = [
    'SMTP_HOST',
    'SMTP_PORT',
    'SMTP_USER',
    'SMTP_PASS',
    'EMAIL_FROM_ADDRESS'
  ];

  let envOk = true;
  for (const envVar of requiredEnvVars) {
    if (process.env[envVar]) {
      console.log(`   ✓ ${envVar} configuré`);
    } else {
      console.log(`   ✗ ${envVar} MANQUANT`);
      envOk = false;
    }
  }

  if (!envOk) {
    console.log('\n❌ Configuration incomplète. Vérifiez votre fichier .env\n');
    process.exit(1);
  }

  console.log('\n2. Test de connexion SMTP...');
  try {
    const isConnected = await emailService.verifyConnection();
    if (isConnected) {
      console.log('   ✓ Connexion SMTP réussie\n');
    } else {
      console.log('   ✗ Connexion SMTP échouée\n');
      process.exit(1);
    }
  } catch (error) {
    console.log(`   ✗ Erreur: ${error.message}\n`);
    process.exit(1);
  }

  // Test 3: Envoyer un email de test
  const testEmail = process.env.TEST_EMAIL || process.env.SMTP_USER;

  if (!testEmail) {
    console.log('3. ⚠ Aucun email de test configuré (TEST_EMAIL)');
    console.log('   Ajoutez TEST_EMAIL dans .env pour tester l\'envoi\n');
  } else {
    console.log(`3. Envoi d'un email de test à ${testEmail}...`);

    try {
      const result = await emailService.sendEmail({
        to: testEmail,
        subject: 'Test - Monday Email Automation',
        variables: {
          clientName: 'Utilisateur Test',
          message: 'Ceci est un email de test automatique. Si vous recevez cet email, la configuration SMTP est correcte.',
          companyName: process.env.EMAIL_FROM_NAME || 'Mon Entreprise',
          itemName: 'Test de configuration'
        },
        templateType: 'default'
      });

      if (result.success) {
        console.log('   ✓ Email envoyé avec succès!');
        console.log(`   Message ID: ${result.messageId}\n`);
      } else {
        console.log(`   ✗ Échec d'envoi: ${result.error}\n`);
      }
    } catch (error) {
      console.log(`   ✗ Erreur: ${error.message}\n`);
    }
  }

  // Test 4: Tester les templates
  console.log('4. Vérification des templates...');
  const { getEmailTemplate } = require('./templates/emailTemplate');

  const templates = ['default', 'confirmation', 'notification', 'reminder'];
  for (const templateType of templates) {
    try {
      const html = getEmailTemplate(templateType, {
        clientName: 'Test',
        message: 'Test message',
        companyName: 'Test Company'
      });
      if (html && html.length > 0) {
        console.log(`   ✓ Template "${templateType}" OK (${html.length} caractères)`);
      }
    } catch (error) {
      console.log(`   ✗ Template "${templateType}" erreur: ${error.message}`);
    }
  }

  console.log('\n========================================');
  console.log('   TESTS TERMINÉS');
  console.log('========================================\n');
}

// Exécuter les tests
runTests().catch(error => {
  console.error('Erreur lors des tests:', error);
  process.exit(1);
});
