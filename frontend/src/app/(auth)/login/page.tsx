"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { ApiError, apiFetch } from "@/lib/api";

const studentLoginSchema = z.object({
  matricule: z.string().min(1, "Le matricule est requis"),
  password: z.string().min(1, "Le mot de passe est requis"),
});

type StudentLoginValues = z.infer<typeof studentLoginSchema>;

export default function StudentLoginPage() {
  const router = useRouter();
  const [serverError, setServerError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<StudentLoginValues>({
    resolver: zodResolver(studentLoginSchema),
  });

  const onSubmit = async (values: StudentLoginValues) => {
    setServerError(null);
    try {
      const user = await apiFetch<{ must_change_password: boolean }>(
        "/api/auth/student/login",
        {
          method: "POST",
          body: JSON.stringify(values),
        }
      );
      if (user.must_change_password) {
        router.push("/change-password");
      } else {
        router.push("/dashboard");
      }
    } catch (err) {
      setServerError(
        err instanceof ApiError ? err.message : "Impossible de se connecter"
      );
    }
  };

  return (
    <main className="flex min-h-screen items-center justify-center px-4 py-12">
      <div className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-8 shadow-sm">
        <h1 className="text-2xl font-bold text-slate-900">Connexion Étudiant</h1>
        <p className="mt-1 text-sm text-slate-600">
          Connectez-vous avec votre matricule et votre mot de passe.
        </p>

        {serverError && (
          <div className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">
            {serverError}
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-4">
          <div>
            <label className="block text-sm font-medium text-slate-700">
              Matricule
            </label>
            <input
              type="text"
              {...register("matricule")}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
              placeholder="Ex: 232331001234"
            />
            {errors.matricule && (
              <p className="mt-1 text-xs text-red-600">{errors.matricule.message}</p>
            )}
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700">
              Mot de passe
            </label>
            <input
              type="password"
              {...register("password")}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            />
            {errors.password && (
              <p className="mt-1 text-xs text-red-600">{errors.password.message}</p>
            )}
          </div>

          <button
            type="submit"
            disabled={isSubmitting}
            className="w-full rounded-lg bg-slate-900 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-slate-800 disabled:opacity-50"
          >
            {isSubmitting ? "Connexion..." : "Se connecter"}
          </button>
        </form>
      </div>
    </main>
  );
}
