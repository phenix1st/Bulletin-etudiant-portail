"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

interface StudentProfile {
  id: string;
  matricule: string;
  matricule_progres?: string | null;
  first_name: string;
  last_name: string;
}

interface SemesterItem {
  semester_attempt_id: string;
  academic_year: string;
  program: string;
  study_year: string;
  class_name: string;
  semester_label: string;
  session_name: string;
  average?: number | null;
  earned_credits?: number | null;
  decision?: string | null;
}

export default function StudentDashboardPage() {
  const router = useRouter();
  const [profile, setProfile] = useState<StudentProfile | null>(null);
  const [semesters, setSemesters] = useState<SemesterItem[]>([]);

  useEffect(() => {
    Promise.all([
      apiFetch<StudentProfile>("/api/student/me"),
      apiFetch<SemesterItem[]>("/api/student/semesters"),
    ])
      .then(([p, s]) => {
        setProfile(p);
        setSemesters(s);
      })
      .catch(() => router.push("/login"));
  }, [router]);

  const handleLogout = async () => {
    await apiFetch("/api/auth/logout", { method: "POST" });
    router.push("/login");
  };

  if (!profile) {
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
            Bonjour, {profile.first_name} {profile.last_name}
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Matricule : <span className="font-mono font-semibold">{profile.matricule}</span>
          </p>
        </div>
        <div className="flex gap-3">
          <Link
            href="/change-password"
            className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
          >
            Changer le mot de passe
          </Link>
          <button
            onClick={handleLogout}
            className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800"
          >
            Déconnexion
          </button>
        </div>
      </div>

      <section className="mt-8">
        <h2 className="text-lg font-semibold text-slate-900">
          Mes Semestres &amp; Bulletins
        </h2>
        {semesters.length === 0 ? (
          <p className="mt-3 rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-600">
            Aucun résultat semestriel disponible pour le moment.
          </p>
        ) : (
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            {semesters.map((sem) => (
              <div
                key={sem.semester_attempt_id}
                className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
              >
                <div className="text-xs font-medium text-slate-500">
                  {sem.academic_year} • {sem.program}
                </div>
                <h3 className="mt-1 text-base font-semibold text-slate-900">
                  {sem.semester_label} — {sem.session_name}
                </h3>
                <p className="mt-1 text-sm text-slate-600">
                  {sem.study_year} ({sem.class_name})
                </p>
                <div className="mt-3 flex flex-wrap gap-4 text-sm">
                  <span>
                    Moyenne : <strong>{sem.average ?? "-"}</strong>
                  </span>
                  <span>
                    Crédits : <strong>{sem.earned_credits ?? "-"}</strong>
                  </span>
                  <span>
                    Décision : <strong>{sem.decision ?? "-"}</strong>
                  </span>
                </div>
                <div className="mt-4">
                  <a
                    href={`${API_BASE_URL}/api/student/semesters/${sem.semester_attempt_id}/bulletin`}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-block rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
                  >
                    Télécharger le bulletin (PDF)
                  </a>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}
