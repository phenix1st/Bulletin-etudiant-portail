"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";

interface AuthUser {
  actor_id: string;
  actor_role: string;
  identifier: string;
  admin_role?: string;
}

export default function AdminDashboardPage() {
  const router = useRouter();
  const [user, setUser] = useState<AuthUser | null>(null);

  useEffect(() => {
    apiFetch<AuthUser>("/api/auth/me")
      .then((u) => {
        if (u.actor_role !== "admin") {
          router.push("/admin/login");
        } else {
          setUser(u);
        }
      })
      .catch(() => router.push("/admin/login"));
  }, [router]);

  const handleLogout = async () => {
    await apiFetch("/api/auth/logout", { method: "POST" });
    router.push("/admin/login");
  };

  if (!user) {
    return (
      <main className="mx-auto max-w-5xl px-6 py-12 text-sm text-slate-600">
        Chargement...
      </main>
    );
  }

  return (
    <main className="mx-auto max-w-5xl px-6 py-10">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Tableau de bord Administrateur
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Connecté en tant que <span className="font-semibold">{user.identifier}</span> ({user.admin_role})
          </p>
        </div>
        <button
          onClick={handleLogout}
          className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
        >
          Déconnexion
        </button>
      </div>

      <div className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
        <Link
          href="/admin/accounts"
          className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm transition hover:border-slate-300"
        >
          <h2 className="text-lg font-semibold text-slate-900">
            Comptes &amp; Mots de passe
          </h2>
          <p className="mt-1 text-sm text-slate-600">
            Générer les mots de passe des nouveaux étudiants, gérer les comptes et purger les anciennes données.
          </p>
        </Link>

        <Link
          href="/admin/academics"
          className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm transition hover:border-slate-300"
        >
          <h2 className="text-lg font-semibold text-slate-900">
            Configuration Académique
          </h2>
          <p className="mt-1 text-sm text-slate-600">
            Gérer les années universitaires, filières, classes, semestres et matières.
          </p>
        </Link>

        <Link
          href="/admin/imports"
          className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm transition hover:border-slate-300"
        >
          <h2 className="text-lg font-semibold text-slate-900">
            Imports Excel
          </h2>
          <p className="mt-1 text-sm text-slate-600">
            Importer les fichiers .xls et .xlsx de délibérations et classements annuels.
          </p>
        </Link>
      </div>
    </main>
  );
}
