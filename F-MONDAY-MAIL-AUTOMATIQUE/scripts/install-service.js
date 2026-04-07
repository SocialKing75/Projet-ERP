/**
 * Script d'installation du service Windows
 * Exécuter en tant qu'administrateur : npm run install-service
 */

const path = require('path');
const Service = require('node-windows').Service;

// Chemin vers le serveur
const serverPath = path.join(__dirname, '..', 'src', 'server.js');

// Créer le service
const svc = new Service({
  name: 'Monday Email Automation',
  description: 'Service d\'automatisation d\'emails Monday.com - Parasitis',
  script: serverPath,
  nodeOptions: [],
  workingDirectory: path.join(__dirname, '..'),
  allowServiceLogon: true
});

// Événements
svc.on('install', () => {
  console.log('');
  console.log('===========================================');
  console.log('  SERVICE INSTALLE AVEC SUCCES !');
  console.log('===========================================');
  console.log('');
  console.log('Le service "Monday Email Automation" est maintenant installe.');
  console.log('Il demarrera automatiquement au prochain demarrage de Windows.');
  console.log('');
  console.log('Demarrage du service...');
  svc.start();
});

svc.on('start', () => {
  console.log('');
  console.log('Le service est maintenant en cours d\'execution !');
  console.log('');
  console.log('URL du serveur : http://localhost:3000');
  console.log('');
  console.log('Pour desinstaller : npm run uninstall-service');
  console.log('');
});

svc.on('alreadyinstalled', () => {
  console.log('');
  console.log('Le service est deja installe.');
  console.log('Pour le reinstaller, desinstallez-le d\'abord : npm run uninstall-service');
  console.log('');
});

svc.on('error', (err) => {
  console.error('');
  console.error('ERREUR :', err);
  console.error('');
  console.error('Assurez-vous d\'executer cette commande en tant qu\'administrateur.');
  console.error('');
});

// Installer le service
console.log('');
console.log('Installation du service Windows...');
console.log('Chemin du serveur :', serverPath);
console.log('');

svc.install();
