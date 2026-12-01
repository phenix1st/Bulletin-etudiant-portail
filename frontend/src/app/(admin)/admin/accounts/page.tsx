"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";

interface StudentAccountItem {
  account_id: string;
  student_id: string;
  matricule: string;
  first_name: string;
  last_name: string;
  is_active: boolean;
  must_change_password: boolean;
}

interface GeneratedCredential {
  matricule: string;
  full_name: string;
  temporary_password: string;
}

export default function AdminAccountsPage() {
  const [accounts, setAccounts] = useState<StudentAccountItem[]>([]);
  const [generated, setGenerated] = useState<GeneratedCredential[]>([]);
  const [loading, setLoading] = useState(false);
  const [purging, setPurging] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadAccounts = async () => {
    try {
      const data = await apiFetch<StudentAccountItem[]>("/api/admin/accounts/students");
      setAccounts(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur de chargement");
    }
  };

  useEffect(() => {
    loadAccounts();
  }, []);

  const handleBulkGenerate = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch<{
        created_count: number;
        credentials: GeneratedCredential[];
      }>("/api/admin/accounts/students/bulk-generate", {
        method: "POST",
      });
      setGenerated(res.credentials);
      await loadAccounts();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur lors de la génération");
    } finally {
      setLoading(false);
    }
  };

  const handlePurgeOldData = async () => {
    const confirmed = window.confirm(
      "Êtes-vous sûr de vouloir supprimer toutes les anciennes données académiques (notes, résultats, inscriptions, imports) ? Les PDF ne sont jamais stockés sur le serveur."
    );
    if (!confirmed) return;

    setPurging(true);
    setError(null);
    setMessage(null);
    try {
      const res = await apiFetch<{ message: string }>(
        "/api/admin/accounts/purge-academic-data",
        {
          method: "POST",
          body: JSON.stringify({ confirm: "PURGE_ALL_ACADEMIC_DATA" }),
        }
      );
      setMessage(res.message);
      await loadAccounts();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur lors de la suppression");
    } finally {
      setPurging(false);
    }
  };

  return (
    <main className="mx-auto max-w-6xl px-6 py-10">
      <Link
        href="/admin/dashboard"
        className="mb-3 inline-block text-sm font-medium text-slate-600 hover:text-slate-900"
      >
        ← Retour au tableau de bord
      </Link>
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Gestion des Comptes Étudiants
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Générez des mots de passe uniquement pour les nouveaux étudiants importés
            (les comptes existants ne sont jamais modifiés).
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          <button
            onClick={handleBulkGenerate}
            disabled={loading}
            className="rounded-lg bg-slate-900 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-slate-800 disabled:opacity-50"
          >
            {loading
              ? "Génération..."
              : "Générer les mots de passe des nouveaux étudiants"}
          </button>
          <button
            onClick={handlePurgeOldData}
            disabled={purging}
            className="rounded-lg border border-red-300 bg-red-50 px-4 py-2.5 text-sm font-semibold text-red-700 transition hover:bg-red-100 disabled:opacity-50"
          >
            {purging ? "Suppression..." : "Supprimer les anciennes données"}
          </button>
        </div>
      </div>

      {message && (
        <div className="mt-4 rounded-lg bg-emerald-50 p-3 text-sm text-emerald-800">
          {message}
        </div>
      )}

      {error && (
        <div className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {generated.length > 0 && (
        <section className="mt-6 rounded-xl border border-amber-200 bg-amber-50 p-5">
          <h2 className="text-sm font-semibold text-amber-900">
            Nouveaux identifiants générés ({generated.length}) — À distribuer de manière sécurisée
          </h2>
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-amber-200 text-amber-900">
                  <th className="py-2 pr-4">Matricule</th>
                  <th className="py-2 pr-4">Nom complet</th>
                  <th className="py-2">Mot de passe temporaire</th>
                </tr>
              </thead>
              <tbody>
                {generated.map((c) => (
                  <tr key={c.matricule} className="border-b border-amber-100">
                    <td className="py-2 pr-4 font-mono">{c.matricule}</td>
                    <td className="py-2 pr-4">{c.full_name}</td>
                    <td className="py-2 font-mono font-semibold">{c.temporary_password}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      <section className="mt-8 overflow-hidden rounded-xl border border-slate-200 bg-white">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-50 text-slate-600">
            <tr>
              <th className="px-4 py-3 font-medium">Matricule</th>
              <th className="px-4 py-3 font-medium">Nom</th>
              <th className="px-4 py-3 font-medium">Prénom</th>
              <th className="px-4 py-3 font-medium">Statut</th>
              <th className="px-4 py-3 font-medium">Changement requis</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {accounts.map((acc) => (
              <tr key={acc.account_id}>
                <td className="px-4 py-3 font-mono">{acc.matricule}</td>
                <td className="px-4 py-3">{acc.last_name}</td>
                <td className="px-4 py-3">{acc.first_name}</td>
                <td className="px-4 py-3">
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                      acc.is_active
                        ? "bg-emerald-50 text-emerald-700"
                        : "bg-slate-100 text-slate-600"
                    }`}
                  >
                    {acc.is_active ? "Actif" : "Inactif"}
                  </span>
                </td>
                <td className="px-4 py-3 text-slate-600">
                  {acc.must_change_password ? "Oui" : "Non"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </main>
  );
}
