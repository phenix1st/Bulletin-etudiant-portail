import Link from "next/link";

export default function HomePage() {
  return (
    <main className="mx-auto flex min-h-screen max-w-4xl flex-col items-center justify-center px-6 py-16 text-center">
      <span className="mb-3 rounded-full bg-blue-50 px-3 py-1 text-xs font-medium text-blue-700">
        Portail Académique
      </span>
      <h1 className="text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
        Espace Étudiant & Administration
      </h1>
      <p className="mt-3 max-w-xl text-sm text-slate-600 sm:text-base">
        Consultez vos résultats académiques, téléchargez vos bulletins semestriels
        et gérez les parcours universitaires.
      </p>
      <div className="mt-8 flex flex-wrap items-center justify-center gap-4">
        <Link
          href="/login"
          className="rounded-lg bg-slate-900 px-5 py-2.5 text-sm font-medium text-white transition hover:bg-slate-800"
        >
          Connexion Étudiant
        </Link>
        <Link
          href="/admin/login"
          className="rounded-lg border border-slate-300 bg-white px-5 py-2.5 text-sm font-medium text-slate-700 transition hover:bg-slate-100"
        >
          Espace Administrateur
        </Link>
      </div>
    </main>
  );
}
