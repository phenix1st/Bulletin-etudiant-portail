"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";

interface AcademicYear {
  id: string;
  name: string;
  is_active: boolean;
}

interface AcademicProgram {
  id: string;
  name: string;
  is_active: boolean;
}

export default function AdminAcademicsPage() {
  const [years, setYears] = useState<AcademicYear[]>([]);
  const [programs, setPrograms] = useState<AcademicProgram[]>([]);
  const [newYear, setNewYear] = useState("");
  const [newProgram, setNewProgram] = useState("");
  const [error, setError] = useState<string | null>(null);

  const loadData = async () => {
    try {
      const [y, p] = await Promise.all([
        apiFetch<AcademicYear[]>("/api/admin/academic-years"),
        apiFetch<AcademicProgram[]>("/api/admin/programs"),
      ]);
      setYears(y);
      setPrograms(p);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur de chargement");
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleCreateYear = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newYear.trim()) return;
    await apiFetch("/api/admin/academic-years", {
      method: "POST",
      body: JSON.stringify({ name: newYear.trim(), is_active: true }),
    });
    setNewYear("");
    loadData();
  };

  const handleCreateProgram = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newProgram.trim()) return;
    await apiFetch("/api/admin/programs", {
      method: "POST",
      body: JSON.stringify({ name: newProgram.trim(), is_active: true }),
    });
    setNewProgram("");
    loadData();
  };

  return (
    <main className="mx-auto max-w-5xl px-6 py-10">
      <Link
        href="/admin/dashboard"
        className="mb-3 inline-block text-sm font-medium text-slate-600 hover:text-slate-900"
      >
        ← Retour au tableau de bord
      </Link>
      <h1 className="text-2xl font-bold text-slate-900">
        Configuration Académique
      </h1>
      <p className="mt-1 text-sm text-slate-600">
        Gérez les années universitaires, filières, classes, semestres et matières.
      </p>

      {error && (
        <div className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="mt-8 grid gap-6 md:grid-cols-2">
        <section className="rounded-xl border border-slate-200 bg-white p-6">
          <h2 className="text-lg font-semibold text-slate-900">
            Années Universitaires
          </h2>
          <form onSubmit={handleCreateYear} className="mt-4 flex gap-2">
            <input
              type="text"
              value={newYear}
              onChange={(e) => setNewYear(e.target.value)}
              placeholder="Ex: 2026/2027"
              className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <button
              type="submit"
              className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800"
            >
              Ajouter
            </button>
          </form>
          <ul className="mt-4 divide-y divide-slate-100">
            {years.map((y) => (
              <li key={y.id} className="flex items-center justify-between py-2 text-sm">
                <span className="font-medium text-slate-800">{y.name}</span>
                <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs text-emerald-700">
                  {y.is_active ? "Active" : "Inactive"}
                </span>
              </li>
            ))}
          </ul>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-6">
          <h2 className="text-lg font-semibold text-slate-900">Filières / Programmes</h2>
          <form onSubmit={handleCreateProgram} className="mt-4 flex gap-2">
            <input
              type="text"
              value={newProgram}
              onChange={(e) => setNewProgram(e.target.value)}
              placeholder="Ex: Manipulateur en Imagerie"
              className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <button
              type="submit"
              className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800"
            >
              Ajouter
            </button>
          </form>
          <ul className="mt-4 divide-y divide-slate-100">
            {programs.map((p) => (
              <li key={p.id} className="flex items-center justify-between py-2 text-sm">
                <span className="font-medium text-slate-800">{p.name}</span>
                <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs text-emerald-700">
                  {p.is_active ? "Active" : "Inactive"}
                </span>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </main>
  );
}
