import { Save, Loader2 } from "lucide-react";

export function Settings() {
  const isSaving = false; // TODO: implementer la sauvegarde

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Parametres</h1>
        <p className="text-muted-foreground">
          Configuration de l'application
        </p>
      </div>

      <div className="rounded-lg border bg-card p-6">
        <h2 className="font-semibold mb-4">Configuration generale</h2>
        <p className="text-muted-foreground text-sm mb-6">
          La configuration est geree via le fichier .env sur le serveur.
          <br />
          Cette page sera completee dans une prochaine version.
        </p>

        <div className="p-4 rounded-md bg-muted/50">
          <h3 className="font-medium mb-2">Variables configurables:</h3>
          <ul className="text-sm text-muted-foreground space-y-1">
            <li>MONDAY_API_TOKEN - Token API Monday.com</li>
            <li>MONDAY_BOARD_ID - ID du board Monday</li>
            <li>KIZEO_TOKEN - Token API Kizeo</li>
            <li>KIZEO_FORM_ID - ID du formulaire Kizeo</li>
            <li>YOUSIGN_API_KEY - Cle API YouSign</li>
            <li>DROPBOX_REFRESH_TOKEN - Token Dropbox</li>
            <li>SMTP_PASSWORD - Mot de passe SMTP</li>
          </ul>
        </div>

        <div className="mt-6 flex justify-end">
          <button
            disabled={isSaving}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-md bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50"
          >
            {isSaving ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Save className="h-4 w-4" />
            )}
            Sauvegarder
          </button>
        </div>
      </div>
    </div>
  );
}
