export function Logo({ className = "h-8 w-8" }: { className?: string }) {
  return (
    <div className="flex items-center gap-2.5">
      <svg
        viewBox="0 0 40 40"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className={className}
        aria-hidden="true"
      >
        <rect width="40" height="40" rx="10" fill="#0F172A" />
        <path
          d="M20 9L8 15L20 21L32 15L20 9Z"
          stroke="#38BDF8"
          strokeWidth="2.2"
          strokeLinejoin="round"
        />
        <path
          d="M12 18V26C12 28.5 15.5 30.5 20 30.5C24.5 30.5 28 28.5 28 26V18"
          stroke="#F8FAFC"
          strokeWidth="2.2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
      <div className="flex flex-col leading-none">
        <span className="text-sm font-bold tracking-tight text-slate-900">
          Portail Académique
        </span>
        <span className="text-[11px] font-medium text-slate-500">
          Relevés &amp; Parcours
        </span>
      </div>
    </div>
  );
}
