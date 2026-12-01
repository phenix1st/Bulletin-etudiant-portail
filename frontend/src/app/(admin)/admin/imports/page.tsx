"use client";

import Link from "next/link";
import { useState } from "react";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

interface CredentialRow {
  matricule: string;
  full_name: string;
  temporary_password: string;
}

interface AutoImportResult {
  worksheets: {
    worksheet: string;
    total_records: number;
    successful_records: number;
    failed_records: number;
  }[];
  new_accounts_created: number;
  credentials: CredentialRow[];
}

export default function AdminImportsPage() {
  const [file, setFile] = useState<File | null>(null);
  const [conflictPolicy, setConflictPolicy] = useState<"skip" | "update">("skip");
  const [result, setResult] = useState<AutoImportResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleAutoImport = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setLoading(true);
    setError(null);
    setResult(null);

    const formData = new FormData();
    formData.append("file", file);
    formData.append("conflict_policy", conflictPolicy);

    try {
      const res = await fetch(`${API_BASE_URL}/api/admin/imports/auto-import`, {
        method: "POST",
        credentials: "include",
        body: formData,
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Erreur lors de l'import");
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur");
    } finally {
      setLoading(false);
    }
  };

  const downloadCredentialsCsv = () => {
    if (!result || result.credentials.length === 0) return;
    const header = "Matricule,Nom complet,Mot de passe temporaire\n";
    const rows = result.credentials
      .map((c) => `"${c.matricule}","${c.full_name}","${c.temporary_password}"`)
      .join("\n");
    const blob = new Blob([header + rows], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "identifiants_etudiants.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <main className="mx-auto max-w-5xl px-6 py-10">
      <Link
        href="/admin/dashboard"
        className="text-sm font-medium text-slate-600 hover:text-slate-900"
      >
        ← Retour au tableau de bord
      </Link>
      <h1 className="mt-3 text-2xl font-bold text-slate-900">
        Import Excel Automatique
      </h1>
      <p className="mt-1 text-sm text-slate-600">
        Téléversez simplement le fichier Excel (.xls ou .xlsx). Le système extrait
        automatiquement les feuilles, matières, étudiants, notes et génère les
        mots de passe uniquement pour les nouveaux étudiants.
      </p>

      {error && (
        <div className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <form
        onSubmit={handleAutoImport}
        className="mt-6 space-y-4 rounded-xl border border-slate-200 bg-white p-6"
      >
        <div>
          <label className="block text-sm font-medium text-slate-700">
            Fichier Excel (.xls / .xlsx)
          </label>
          <input
            type="file"
            accept=".xls,.xlsx"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            className="mt-1 block w-full text-sm text-slate-600"
            required
          />
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <select
            value={conflictPolicy}
            onChange={(e) =>
              setConflictPolicy(e.target.value as "skip" | "update")
            }
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="skip">Ignorer les notes déjà existantes</option>
            <option value="update">Mettre à jour les notes existantes</option>
          </select>

          <button
            type="submit"
            disabled={loading}
            className="rounded-lg bg-slate-900 px-5 py-2.5 text-sm font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
          >
            {loading ? "Importation en cours..." : "Importer automatiquement"}
          </button>
        </div>
      </form>

      {result && (
        <section className="mt-6 space-y-6">
          <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-5">
            <h2 className="text-base font-semibold text-emerald-900">
              Import terminé avec succès
            </h2>
            <ul className="mt-2 space-y-1 text-sm text-emerald-800">
              {result.worksheets.map((w) => (
                <li key={w.worksheet}>
                  Feuille <strong>{w.worksheet}</strong> : {w.successful_records} /{" "}
                  {w.total_records} lignes importées ({w.failed_records} erreurs)
                </li>
              ))}
            </ul>
          </div>

          {result.credentials.length > 0 && (
            <div className="rounded-xl border border-amber-200 bg-amber-50 p-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h3 className="text-sm font-semibold text-amber-900">
                  Nouveaux comptes créés ({result.new_accounts_created})
                </h3>
                <button
                  onClick={downloadCredentialsCsv}
                  className="rounded-lg bg-amber-900 px-4 py-2 text-xs font-semibold text-white hover:bg-amber-800"
                >
                  Télécharger les identifiants (CSV)
                </button>
              </div>
              <div className="mt-3 max-h-72 overflow-y-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-amber-200 text-amber-900">
                      <th className="py-2 pr-4">Matricule</th>
                      <th className="py-2 pr-4">Nom complet</th>
                      <th className="py-2">Mot de passe temporaire</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.credentials.map((c) => (
                      <tr key={c.matricule} className="border-b border-amber-100">
                        <td className="py-2 pr-4 font-mono">{c.matricule}</td>
                        <td className="py-2 pr-4">{c.full_name}</td>
                        <td className="py-2 font-mono font-semibold">
                          {c.temporary_password}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </section>
      )}
    </main>
  );
}
