export function Fidealis() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Fidealis</h1>
        <p className="text-muted-foreground">
          Interface locale de l'API Fidealis
        </p>
      </div>

      <div className="rounded-lg border bg-card overflow-hidden">
        <iframe
          title="Fidealis"
          src="http://localhost:3001/"
          className="w-full h-[70vh]"
        />
      </div>
    </div>
  );
}
