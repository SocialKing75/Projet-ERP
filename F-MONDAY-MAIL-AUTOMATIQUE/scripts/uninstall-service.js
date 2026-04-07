/**
 * Script de désinstallation du service Windows
 * Exécuter en tant qu'administrateur : npm run uninstall-service
 */

const path = require('path');
const Service = require('node-windows').Service;

// Chemin vers le serveur
const serverPath = path.join(__dirname, '..', 'src', 'server.js');

// Créer le service
const svc = new Service({
  name: 'Monday Email Automation',
  script: serverPath
});

// Événements
svc.on('uninstall', () => {
  console.log('');
  console.log('===========================================');
  console.log('  SERVICE DESINSTALLE AVEC SUCCES !');
  console.log('===========================================');
  console.log('');
  console.log('Le service "Monday Email Automation" a ete supprime.');
  console.log('Il ne demarrera plus automatiquement.');
  console.log('');
  console.log('Pour reinstaller : npm run install-service');
  console.log('');
});

svc.on('alreadyuninstalled', () => {
  console.log('');
  console.log('Le service n\'est pas installe.');
  console.log('');
});

svc.on('error', (err) => {
  console.error('');
  console.error('ERREUR :', err);
  console.error('');
  console.error('Assurez-vous d\'executer cette commande en tant qu\'administrateur.');
  console.error('');
});

// Désinstaller le service
console.log('');
console.log('Desinstallation du service Windows...');
console.log('');

svc.uninstall();
